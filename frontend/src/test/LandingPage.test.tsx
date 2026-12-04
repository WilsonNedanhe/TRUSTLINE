import { describe, it, expect, vi } from 'vitest'
import { render, screen } from '@testing-library/react'
import { LandingPage } from '../components/LandingPage'

describe('LandingPage', () => {
  it('renders the main headline', () => {
    render(<LandingPage onGetStarted={() => {}} onChargeExplainer={() => {}} />)
    expect(screen.getByText('Think before you trust.')).toBeInTheDocument()
    expect(screen.getByText('Protect what matters.')).toBeInTheDocument()
  })

  it('displays the CAIMEx attribution', () => {
    render(<LandingPage onGetStarted={() => {}} onChargeExplainer={() => {}} />)
    expect(screen.getByText(/Powered by CAIMEx/i)).toBeInTheDocument()
    expect(screen.getByText(/Built for Zimbabwe/i)).toBeInTheDocument()
  })

  it('presents Scam Checker and Charge Explainer as the two product modules', () => {
    render(<LandingPage onGetStarted={() => {}} onChargeExplainer={() => {}} />)
    expect(screen.getByText('Scam Checker')).toBeInTheDocument()
    expect(screen.getByText('Charge Explainer')).toBeInTheDocument()
  })

  it('marks Charge Explainer as available now', () => {
    render(
      <LandingPage onGetStarted={() => {}} onChargeExplainer={() => {}} />,
    )
    expect(screen.getAllByText('Available Now').length).toBe(2)
  })

  it('marks Scam Checker as available now', () => {
    render(
      <LandingPage onGetStarted={() => {}} onChargeExplainer={() => {}} />,
    )
    expect(screen.getAllByText('Available Now').length).toBeGreaterThan(0)
  })

  it('calls onChargeExplainer from the Charge Explainer card', async () => {
    const { userEvent } = await import('@testing-library/user-event')
    const user = userEvent.setup()
    const onChargeExplainer = vi.fn()
    render(
      <LandingPage onGetStarted={() => {}} onChargeExplainer={onChargeExplainer} />,
    )
    await user.click(screen.getByRole('button', { name: /explain a charge/i }))
    expect(onChargeExplainer).toHaveBeenCalledTimes(1)
  })

  it('does not use the old "Injection Protected" claim', () => {
    render(<LandingPage onGetStarted={() => {}} onChargeExplainer={() => {}} />)
    expect(screen.queryByText(/injection protected/i)).not.toBeInTheDocument()
    expect(screen.getByText('Prompt-Injection Protection')).toBeInTheDocument()
  })

  it('does not claim messages are never stored with absolute language', () => {
    render(<LandingPage onGetStarted={() => {}} onChargeExplainer={() => {}} />)
    // The privacy claim should be qualified (best-effort redaction)
    expect(screen.getByText(/best-effort redaction/i)).toBeInTheDocument()
  })

  it('does not publish phone numbers', () => {
    render(<LandingPage onGetStarted={() => {}} onChargeExplainer={() => {}} />)
    // No unverified customer-support numbers should appear anywhere on the page
    const phonePattern = /\+263\d|07[178]\d{7}/
    expect(screen.queryByText(phonePattern)).not.toBeInTheDocument()
  })

  it('renders all four verdict examples', () => {
    render(<LandingPage onGetStarted={() => {}} onChargeExplainer={() => {}} />)
    expect(screen.getByText('SCAM')).toBeInTheDocument()
    expect(screen.getByText('LIKELY SCAM')).toBeInTheDocument()
    expect(screen.getByText('UNCERTAIN')).toBeInTheDocument()
    expect(screen.getByText('LIKELY GENUINE')).toBeInTheDocument()
  })

  it('calls onGetStarted when the primary CTA is clicked', async () => {
    const { userEvent } = await import('@testing-library/user-event')
    const user = userEvent.setup()
    const onGetStarted = vi.fn()
    render(<LandingPage onGetStarted={onGetStarted} onChargeExplainer={() => {}} />)
    await user.click(screen.getByRole('button', { name: /check a message now/i }))
    expect(onGetStarted).toHaveBeenCalledTimes(1)
  })
})
