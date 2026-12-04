import { describe, it, expect } from 'vitest'
import { render, screen } from '@testing-library/react'
import { MessageHighlights } from '../components/MessageHighlights'

describe('MessageHighlights', () => {
  it('renders nothing when the message has no suspicious phrases', () => {
    const { container } = render(
      <MessageHighlights message="Hi, lunch at 1pm tomorrow?" />,
    )
    expect(container).toBeEmptyDOMElement()
  })

  it('highlights PIN requests', () => {
    render(<MessageHighlights message="Please send your PIN to the agent." />)
    const marks = screen.getAllByRole('mark')
    expect(marks.length).toBeGreaterThan(0)
    expect(marks.some((m) => m.textContent?.toLowerCase() === 'pin')).toBe(true)
  })

  it('highlights urgency words', () => {
    render(<MessageHighlights message="Act urgently, account expires today." />)
    const marks = screen.getAllByRole('mark')
    const texts = marks.map((m) => m.textContent?.toLowerCase())
    expect(texts).toContain('urgently')
    expect(texts).toContain('expires')
  })

  it('highlights phishing link language', () => {
    render(<MessageHighlights message="Click the link to verify your account." />)
    const texts = screen.getAllByRole('mark').map((m) => m.textContent?.toLowerCase())
    expect(texts).toContain('click the link')
    expect(texts).toContain('verify your account')
  })

  it('renders text as plain nodes, never as HTML', () => {
    // Scammer-supplied markup must never execute — only text content renders
    render(
      <MessageHighlights message="Urgent: <img src=x onerror=alert(1)> send PIN" />,
    )
    expect(screen.queryByRole('img')).not.toBeInTheDocument()
    expect(document.querySelector('img')).toBeNull()
  })

  it('shows the caveat that absence of highlights is not a safety guarantee', () => {
    render(<MessageHighlights message="Your PIN is required urgently." />)
    expect(
      screen.getByText(/absence of highlights does not mean a message is safe/i),
    ).toBeInTheDocument()
  })
})
