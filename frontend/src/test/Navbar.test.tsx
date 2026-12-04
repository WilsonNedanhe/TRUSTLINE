import { describe, it, expect, vi } from 'vitest'
import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { Navbar } from '../components/Navbar'

describe('Navbar', () => {
  it('renders TrustLine brand name', () => {
    render(<Navbar currentPage="home" onNavigate={vi.fn()} />)
    expect(screen.getByText('TrustLine')).toBeInTheDocument()
  })

  it('marks Home as current page', () => {
    render(<Navbar currentPage="home" onNavigate={vi.fn()} />)
    // Use exact text to avoid matching the logo button ("TrustLine home")
    const homeBtn = screen.getAllByRole('button').find(
      (b) => b.textContent === 'Home',
    )
    expect(homeBtn).toHaveAttribute('aria-current', 'page')
  })

  it('marks Scam Checker as current page', () => {
    render(<Navbar currentPage="checker" onNavigate={vi.fn()} />)
    expect(screen.getByRole('button', { name: /scam checker/i })).toHaveAttribute('aria-current', 'page')
  })

  it('calls onNavigate with checker when Scam Checker is clicked', async () => {
    const user = userEvent.setup()
    const onNavigate = vi.fn()
    render(<Navbar currentPage="home" onNavigate={onNavigate} />)
    await user.click(screen.getByRole('button', { name: /scam checker/i }))
    expect(onNavigate).toHaveBeenCalledWith('checker')
  })

  it('calls onNavigate with home when logo is clicked', async () => {
    const user = userEvent.setup()
    const onNavigate = vi.fn()
    render(<Navbar currentPage="checker" onNavigate={onNavigate} />)
    await user.click(screen.getByRole('button', { name: /trustline home/i }))
    expect(onNavigate).toHaveBeenCalledWith('home')
  })
})
