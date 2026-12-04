import { describe, it, expect } from 'vitest'
import { render, screen } from '@testing-library/react'
import { VerdictCard } from '../components/VerdictCard'
import {
  SCAM_RESPONSE,
  LIKELY_SCAM_RESPONSE,
  UNCERTAIN_RESPONSE,
  GENUINE_RESPONSE,
  FALLBACK_RESPONSE,
  INJECTION_RESPONSE,
} from './fixtures'

describe('VerdictCard', () => {
  it('renders SCAM verdict with red styling cue in label', () => {
    render(<VerdictCard result={SCAM_RESPONSE} />)
    expect(screen.getByText('SCAM')).toBeInTheDocument()
  })

  it('renders LIKELY_SCAM verdict label', () => {
    render(<VerdictCard result={LIKELY_SCAM_RESPONSE} />)
    expect(screen.getByText('LIKELY SCAM')).toBeInTheDocument()
  })

  it('renders UNCERTAIN verdict label', () => {
    render(<VerdictCard result={UNCERTAIN_RESPONSE} />)
    expect(screen.getByText('UNCERTAIN')).toBeInTheDocument()
  })

  it('renders LIKELY_GENUINE verdict with extra safety disclaimer', () => {
    render(<VerdictCard result={GENUINE_RESPONSE} />)
    expect(screen.getByText('LIKELY GENUINE')).toBeInTheDocument()
    expect(
      screen.getByText(/cannot verify sender identity/i),
    ).toBeInTheDocument()
  })

  it('displays explanation text', () => {
    render(<VerdictCard result={SCAM_RESPONSE} />)
    expect(screen.getByText(SCAM_RESPONSE.explanation)).toBeInTheDocument()
  })

  it('renders all red flags', () => {
    render(<VerdictCard result={SCAM_RESPONSE} />)
    for (const flag of SCAM_RESPONSE.red_flags) {
      expect(screen.getByText(flag)).toBeInTheDocument()
    }
  })

  it('renders recommended actions', () => {
    render(<VerdictCard result={SCAM_RESPONSE} />)
    for (const action of SCAM_RESPONSE.recommended_actions) {
      expect(screen.getByText(action)).toBeInTheDocument()
    }
  })

  it('shows LIVE AI badge for live responses', () => {
    render(<VerdictCard result={SCAM_RESPONSE} />)
    expect(screen.getByText('LIVE AI')).toBeInTheDocument()
  })

  it('shows FALLBACK badge and warning for fallback responses', () => {
    render(<VerdictCard result={FALLBACK_RESPONSE} />)
    expect(screen.getByText('FALLBACK')).toBeInTheDocument()
    expect(screen.getByText(/live AI analysis unavailable/i)).toBeInTheDocument()
  })

  it('shows fallback reason when present', () => {
    render(<VerdictCard result={FALLBACK_RESPONSE} />)
    expect(screen.getByText(/API key not configured/i)).toBeInTheDocument()
  })

  it('shows redaction chip when redaction was applied', () => {
    render(<VerdictCard result={INJECTION_RESPONSE} />)
    expect(screen.getByText(/best-effort redaction applied/i)).toBeInTheDocument()
  })

  it('shows injection chip when injection was detected', () => {
    render(<VerdictCard result={INJECTION_RESPONSE} />)
    expect(screen.getByText(/prompt-injection attempt detected/i)).toBeInTheDocument()
  })

  it('renders disclaimer text', () => {
    render(<VerdictCard result={SCAM_RESPONSE} />)
    expect(screen.getByText(SCAM_RESPONSE.disclaimer)).toBeInTheDocument()
  })

  it('renders latency when present', () => {
    render(<VerdictCard result={SCAM_RESPONSE} />)
    expect(screen.getByText('6032ms')).toBeInTheDocument()
  })

  it('shows risk level', () => {
    render(<VerdictCard result={SCAM_RESPONSE} />)
    // The "Risk: HIGH" label is rendered as "Risk: " + a styled span for the value
    // getAllByText returns all matches; we confirm at least one span with HIGH exists
    const riskSpans = screen.getAllByText(/^HIGH$/)
    expect(riskSpans.length).toBeGreaterThan(0)
  })

  it('renders result region with accessible label', () => {
    render(<VerdictCard result={SCAM_RESPONSE} />)
    expect(screen.getByRole('region', { name: /analysis result/i })).toBeInTheDocument()
  })

  it('does not render red flags section when list is empty', () => {
    render(<VerdictCard result={UNCERTAIN_RESPONSE} />)
    expect(screen.queryByText('Red Flags Identified')).not.toBeInTheDocument()
  })
})
