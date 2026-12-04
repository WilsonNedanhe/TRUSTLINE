import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest'
import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { ScamChecker } from '../components/ScamChecker'
import * as api from '../api/scamAnalyzer'
import {
  SCAM_RESPONSE,
  LIKELY_SCAM_RESPONSE,
  UNCERTAIN_RESPONSE,
  GENUINE_RESPONSE,
  FALLBACK_RESPONSE,
} from './fixtures'

vi.mock('../api/scamAnalyzer')
const mockAnalyze = vi.mocked(api.analyzeMessage)

describe('ScamChecker', () => {
  beforeEach(() => {
    vi.clearAllMocks()
  })

  afterEach(() => {
    vi.restoreAllMocks()
  })

  it('renders the textarea and analyze button', () => {
    render(<ScamChecker />)
    expect(screen.getByRole('textbox', { name: /message to check/i })).toBeInTheDocument()
    expect(screen.getByRole('button', { name: /analyse message/i })).toBeInTheDocument()
  })

  it('analyze button is disabled when textarea is empty', () => {
    render(<ScamChecker />)
    expect(screen.getByRole('button', { name: /analyse message/i })).toBeDisabled()
  })

  it('analyze button enables when user types a message', async () => {
    const user = userEvent.setup()
    render(<ScamChecker />)
    await user.type(screen.getByRole('textbox'), 'Your account is suspended.')
    expect(screen.getByRole('button', { name: /analyse message/i })).toBeEnabled()
  })

  it('shows loading state while request is in-flight', async () => {
    const user = userEvent.setup()
    mockAnalyze.mockReturnValue(new Promise(() => {})) // never resolves
    render(<ScamChecker />)
    await user.type(screen.getByRole('textbox'), 'Some message.')
    await user.click(screen.getByRole('button', { name: /analyse message/i }))
    // The status region (aria-live) must appear
    expect(await screen.findByRole('status')).toBeInTheDocument()
    // Button label changes to Analysing…
    expect(screen.getByRole('button', { name: /analysing/i })).toBeInTheDocument()
  })

  it('prevents duplicate submission while loading', async () => {
    const user = userEvent.setup()
    mockAnalyze.mockReturnValue(new Promise(() => {}))
    render(<ScamChecker />)
    await user.type(screen.getByRole('textbox'), 'Test message.')
    await user.click(screen.getByRole('button', { name: /analyse message/i }))
    // Button is now disabled while loading; second click should not fire
    const loadingBtn = screen.getByRole('button', { name: /analysing/i })
    await user.click(loadingBtn)
    expect(mockAnalyze).toHaveBeenCalledTimes(1)
  })

  it('displays SCAM result after successful analysis', async () => {
    const user = userEvent.setup()
    mockAnalyze.mockResolvedValue(SCAM_RESPONSE)
    render(<ScamChecker />)
    await user.type(screen.getByRole('textbox'), 'Your EcoCash PIN is needed.')
    await user.click(screen.getByRole('button', { name: /analyse message/i }))
    await waitFor(() => expect(screen.getByText('SCAM')).toBeInTheDocument())
  })

  it('displays LIKELY_SCAM result', async () => {
    const user = userEvent.setup()
    mockAnalyze.mockResolvedValue(LIKELY_SCAM_RESPONSE)
    render(<ScamChecker />)
    await user.type(screen.getByRole('textbox'), 'Share your OTP with our agent.')
    await user.click(screen.getByRole('button', { name: /analyse message/i }))
    await waitFor(() => expect(screen.getByText('LIKELY SCAM')).toBeInTheDocument())
  })

  it('displays UNCERTAIN result', async () => {
    const user = userEvent.setup()
    mockAnalyze.mockResolvedValue(UNCERTAIN_RESPONSE)
    render(<ScamChecker />)
    await user.type(screen.getByRole('textbox'), 'Please call us back.')
    await user.click(screen.getByRole('button', { name: /analyse message/i }))
    await waitFor(() => expect(screen.getByText('UNCERTAIN')).toBeInTheDocument())
  })

  it('displays LIKELY_GENUINE result', async () => {
    const user = userEvent.setup()
    mockAnalyze.mockResolvedValue(GENUINE_RESPONSE)
    render(<ScamChecker />)
    await user.type(screen.getByRole('textbox'), 'EcoCash: You received $20.')
    await user.click(screen.getByRole('button', { name: /analyse message/i }))
    await waitFor(() => expect(screen.getByText('LIKELY GENUINE')).toBeInTheDocument())
  })

  it('displays FALLBACK response warning', async () => {
    const user = userEvent.setup()
    mockAnalyze.mockResolvedValue(FALLBACK_RESPONSE)
    render(<ScamChecker />)
    await user.type(screen.getByRole('textbox'), 'Some message.')
    await user.click(screen.getByRole('button', { name: /analyse message/i }))
    await waitFor(() => expect(screen.getByText(/live AI analysis unavailable/i)).toBeInTheDocument())
  })

  it('shows network error message on API failure', async () => {
    const user = userEvent.setup()
    mockAnalyze.mockRejectedValue(Object.assign(new Error('Cannot connect to the TrustLine server.'), { isNetwork: true }))
    render(<ScamChecker />)
    await user.type(screen.getByRole('textbox'), 'Some message.')
    await user.click(screen.getByRole('button', { name: /analyse message/i }))
    await waitFor(() => expect(screen.getByRole('alert')).toBeInTheDocument())
    expect(screen.getByText(/analysis failed/i)).toBeInTheDocument()
  })

  it('clears message and result when Clear is clicked', async () => {
    const user = userEvent.setup()
    mockAnalyze.mockResolvedValue(SCAM_RESPONSE)
    render(<ScamChecker />)
    const textarea = screen.getByRole('textbox')
    await user.type(textarea, 'Your PIN is needed.')
    await user.click(screen.getByRole('button', { name: /analyse message/i }))
    await waitFor(() => screen.getByText('SCAM'))
    await user.click(screen.getByRole('button', { name: /clear/i }))
    expect(textarea).toHaveValue('')
    expect(screen.queryByText('SCAM')).not.toBeInTheDocument()
  })

  it('shows character count and decrements as user types', async () => {
    const user = userEvent.setup()
    render(<ScamChecker />)
    expect(screen.getByText('2,000 left')).toBeInTheDocument()
    await user.type(screen.getByRole('textbox'), 'Hello')
    expect(screen.getByText('1,995 left')).toBeInTheDocument()
  })

  it('does not render Charge Explainer on checker page (moved to landing)', () => {
    render(<ScamChecker />)
    expect(screen.queryByText('Charge Explainer')).not.toBeInTheDocument()
  })

  it('renders language selector with three options', () => {
    render(<ScamChecker />)
    const select = screen.getByRole('combobox', { name: /language/i })
    expect(select).toBeInTheDocument()
    // English, Shona, Ndebele
    expect(screen.getByRole('option', { name: 'English' })).toBeInTheDocument()
    expect(screen.getByRole('option', { name: 'Shona' })).toBeInTheDocument()
    expect(screen.getByRole('option', { name: 'Ndebele' })).toBeInTheDocument()
  })

  it('keyboard: pressing Enter does not duplicate submit', async () => {
    // Analyze button is not inside a form, so Enter in textarea does not submit
    const user = userEvent.setup()
    render(<ScamChecker />)
    const textarea = screen.getByRole('textbox')
    await user.type(textarea, 'Test{Enter}message')
    expect(mockAnalyze).not.toHaveBeenCalled()
  })
})
