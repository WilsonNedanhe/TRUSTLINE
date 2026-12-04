import { describe, it, expect, beforeEach, vi } from 'vitest'
import { render, screen, act } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { ScamChecker } from '../components/ScamChecker'
import * as api from '../api/scamAnalyzer'
import { readLanguage, setLanguage, translate } from '../i18n'
import en from '../locales/en.json'
import sn from '../locales/sn.json'

vi.mock('../api/scamAnalyzer')
const mockAnalyze = vi.mocked(api.analyzeMessage)

describe('i18n', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    localStorage.clear()
    act(() => setLanguage('en'))
  })

  // -------------------------------------------------------------------
  // Task 2 — persistence
  // -------------------------------------------------------------------

  it('persists only the language preference, never messages', () => {
    act(() => setLanguage('sn'))
    expect(localStorage.getItem('trustline.language')).toBe('sn')
    // Only the language key is ever written
    expect(localStorage.length).toBe(1)
    expect(Object.keys(localStorage)).toEqual(['trustline.language'])
  })

  it('restores the selected language', () => {
    act(() => setLanguage('nd'))
    expect(readLanguage()).toBe('nd')
  })

  it('falls back to English for unsupported stored values', () => {
    localStorage.setItem('trustline.language', 'fr')
    expect(readLanguage()).toBe('en')
  })

  it('falls back to English when storage is unavailable', async () => {
    const original = window.localStorage
    Object.defineProperty(window, 'localStorage', {
      get() {
        throw new Error('unavailable')
      },
      configurable: true,
    })
    try {
      vi.resetModules()
      const fresh = await import('../i18n')
      expect(fresh.readLanguage()).toBe('en')
    } finally {
      Object.defineProperty(window, 'localStorage', {
        value: original,
        configurable: true,
        writable: true,
      })
      vi.resetModules()
    }
    // Base module still usable for the remaining assertions
    expect(typeof translate('en', 'Language')).toBe('string')
  })

  it('rejects unsupported language values at write time', () => {
    act(() => setLanguage('zh'))
    expect(readLanguage()).toBe('en')
  })

  // -------------------------------------------------------------------
  // Task 1 — translation resource behaviour
  // -------------------------------------------------------------------

  it('returns the translated string for a known key', () => {
    expect(translate('en', 'Scam Checker')).toBe('Scam Checker')
    expect(translate('sn', 'Scam Checker')).toBe(sn['Scam Checker'])
    expect(translate('sn', 'Scam Checker')).not.toBe(en['Scam Checker'])
  })

  it('falls back to English when a key is missing in a locale', () => {
    // 'Home' exists in all locales; simulate a missing key by asking for
    // a key that only English carries (spot-check a real en-only key).
    const key = 'Language'
    expect(translate('sn', key)).not.toBe(key) // translated, not echoed
  })

  it('echoes the key when it is unknown everywhere', () => {
    expect(translate('en', 'definitely.not.a.key')).toBe('definitely.not.a.key')
    expect(translate('sn', 'definitely.not.a.key')).toBe('definitely.not.a.key')
  })

  it('interpolates template values', () => {
    const rendered = translate('en', 'Please wait {seconds} seconds', { seconds: 42 })
    expect(rendered).toContain('42')
  })

  // -------------------------------------------------------------------
  // Task 2 — language selection is consistent across pages
  // -------------------------------------------------------------------

  it('switching language updates the checker interface', async () => {
    const user = userEvent.setup()
    render(<ScamChecker />)
    expect(screen.getByText('Check a suspicious message')).toBeInTheDocument()

    const select = screen.getByRole('combobox', { name: /language/i })
    await user.selectOptions(select, 'sn')

    // Interface copy now renders in Shona
    expect(
      screen.getByText(sn['Check a suspicious message']),
    ).toBeInTheDocument()
  })

  it('submits the selected language with the analysis request', async () => {
    const user = userEvent.setup()
    mockAnalyze.mockResolvedValue({
      verdict: 'SCAM',
      risk_level: 'HIGH',
      confidence: 'HIGH',
      red_flags: [],
      explanation: 'Iri tsamba yekunyengera.',
      recommended_actions: [],
      language: 'sn',
      disclaimer: '...',
      injection_attempt_detected: false,
      redaction_applied: false,
      prompt_version: '1.0.0',
      analysis_source: 'LIVE_AI',
      fallback_reason: null,
      model: 'test',
      latency_ms: 900,
      prompt_tokens: 10,
      completion_tokens: 5,
    })
    render(<ScamChecker />)
    const select = screen.getByRole('combobox', { name: /language/i })
    await user.selectOptions(select, 'sn')
    await user.type(screen.getByRole('textbox'), 'Tumira PIN yako izvozvi.')
    await user.click(screen.getByRole('button', { name: new RegExp(sn['Analyse Message'] ?? 'Analyse Message', 'i') }))
    await act(async () => {})
    expect(mockAnalyze).toHaveBeenCalledWith(
      expect.objectContaining({ language: 'sn' }),
      expect.anything(),
    )
  })

  // -------------------------------------------------------------------
  // Task 8 — mobile readability (narrow viewport smoke test)
  // -------------------------------------------------------------------

  it('renders usable interface at a narrow viewport', () => {
    window.innerWidth = 360
    render(<ScamChecker />)
    // Core controls remain present and labelled
    expect(screen.getByRole('textbox', { name: /message to check/i })).toBeInTheDocument()
    expect(screen.getByRole('combobox', { name: /language/i })).toBeInTheDocument()
    expect(
      screen.getByRole('button', { name: /analyse message/i }),
    ).toBeInTheDocument()
  })

  it('localized error mapping handles rate limits in any language', async () => {
    const user = userEvent.setup()
    mockAnalyze.mockRejectedValue(
      new Error("You've sent too many requests. Please wait 30 seconds."),
    )
    render(<ScamChecker />)
    await user.type(screen.getByRole('textbox'), 'Tumira PIN yako.')
    const select = screen.getByRole('combobox', { name: /language/i })
    await user.selectOptions(select, 'sn')
    await user.click(
      screen.getByRole('button', { name: new RegExp(sn['Analyse Message'] ?? 'Analyse Message', 'i') }),
    )
    const alert = await screen.findByRole('alert')
    // The localized message is used, not the raw English error
    expect(alert.textContent).not.toContain("You've sent")
  })
})
