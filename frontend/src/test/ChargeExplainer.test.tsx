import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest'
import { render, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { ChargeExplainer } from '../components/ChargeExplainer'
import * as api from '../api/chargeExplainer'
import type { ChargeExplainResponse } from '../types/api'

vi.mock('../api/chargeExplainer')
const mockExplain = vi.mocked(api.explainCharge)

const VERIFIED_RESPONSE: ChargeExplainResponse = {
  status: 'VERIFIED_CHARGE',
  operator: 'EcoCash',
  service_type: 'send_money',
  currency: 'USD',
  actual_charge: '0.50',
  expected_charge: '0.50',
  difference: '0.00',
  calculation_breakdown: [
    { label: 'Tiered transaction charge (up to 50.00 USD)', amount: '0.50' },
    { label: 'Rounding (UP_2)', amount: '0.50' },
  ],
  tariff_source: 'https://example.org/synthetic/ecocash/send-money',
  tariff_effective_date: '2026-01-01',
  tariff_verification: 'SYNTHETIC_DEMO',
  missing_information: [],
  explanation: 'Your send money charge of USD 0.50 matches the applicable tariff.',
  recommended_actions: ['No action is required for this charge.'],
  complaint_draft: null,
  analysis_source: 'MANUAL_INPUT',
  extracted_input: null,
  model: null,
  latency_ms: null,
  disclaimer:
    'TrustLine ZW explains deductions using published tariff data as a consumer aid only.',
}

const DISCREPANCY_RESPONSE: ChargeExplainResponse = {
  ...VERIFIED_RESPONSE,
  status: 'POTENTIAL_DISCREPANCY',
  actual_charge: '2.50',
  difference: '2.00',
  analysis_source: 'LIVE_AI',
  model: 'test-model',
  latency_ms: 850,
  extracted_input: {
    operator: 'EcoCash',
    service_type: 'send_money',
    currency: 'USD',
    charged_amount: '2.50',
    transaction_amount: '25.00',
  },
  complaint_draft:
    'Dear EcoCash Customer Support,\n\nI would like to kindly request a review of a recent charge...',
}

const INSUFFICIENT_RESPONSE: ChargeExplainResponse = {
  ...VERIFIED_RESPONSE,
  status: 'INSUFFICIENT_INFORMATION',
  actual_charge: null,
  expected_charge: null,
  difference: null,
  calculation_breakdown: [],
  missing_information: ['Usage quantity (in MB) is required for this tariff.'],
  explanation: 'Essential information is missing, so no expected charge was calculated.',
  extracted_input: {
    operator: 'NetOne',
    service_type: 'data_payg',
    currency: 'USD',
    usage_quantity: null,
    usage_unit: 'MB',
  },
}

const UNSUPPORTED_RESPONSE: ChargeExplainResponse = {
  ...VERIFIED_RESPONSE,
  status: 'UNSUPPORTED_TARIFF',
  actual_charge: '0.99',
  expected_charge: null,
  difference: null,
  calculation_breakdown: [],
  missing_information: [
    'No active tariff available for this operator, service, and currency combination.',
  ],
  explanation: 'No active tariff is available for this combination.',
  tariff_source: null,
  tariff_effective_date: null,
}

describe('ChargeExplainer', () => {
  beforeEach(() => {
    vi.clearAllMocks()
  })

  afterEach(() => {
    vi.restoreAllMocks()
  })

  // -----------------------------------------------------------------------
  // Input modes
  // -----------------------------------------------------------------------

  it('renders message mode with textarea by default', () => {
    render(<ChargeExplainer />)
    expect(
      screen.getByRole('textbox', { name: /deduction notification/i }),
    ).toBeInTheDocument()
    expect(
      screen.getByRole('button', { name: /explain this charge/i }),
    ).toBeInTheDocument()
  })

  it('switches to manual input mode', async () => {
    const user = userEvent.setup()
    render(<ChargeExplainer />)
    await user.click(screen.getByRole('tab', { name: /manual input/i }))
    expect(
      screen.getByRole('combobox', { name: /operator/i }),
    ).toBeInTheDocument()
    expect(
      screen.getByRole('combobox', { name: /service/i }),
    ).toBeInTheDocument()
    expect(
      screen.getByRole('combobox', { name: /currency/i }),
    ).toBeInTheDocument()
  })

  it('offers all four operators', async () => {
    const user = userEvent.setup()
    render(<ChargeExplainer />)
    await user.click(screen.getByRole('tab', { name: /manual input/i }))
    const select = screen.getByRole('combobox', { name: /operator/i }) as HTMLSelectElement
    const options = within(select).getAllByRole('option')
    expect(options.map((o) => o.textContent)).toEqual([
      'EcoCash',
      'Econet',
      'NetOne',
      'Telecel',
    ])
    expect(select.value).toBe('EcoCash')
  })

  it('renders language selector with three options', () => {
    render(<ChargeExplainer />)
    const select = screen.getByRole('combobox', { name: /explanation language/i })
    expect(within(select).getByRole('option', { name: 'English' })).toBeInTheDocument()
    expect(within(select).getByRole('option', { name: 'Shona' })).toBeInTheDocument()
    expect(within(select).getByRole('option', { name: 'Ndebele' })).toBeInTheDocument()
  })

  it('labels demonstration examples as synthetic', () => {
    render(<ChargeExplainer />)
    expect(
      screen.getByText(/demonstration example \(synthetic data\)/i),
    ).toBeInTheDocument()
    expect(screen.getByText(/Load a demonstration example/i)).toBeInTheDocument()
  })

  // -----------------------------------------------------------------------
  // Submission flows
  // -----------------------------------------------------------------------

  it('shows error when explaining without any input', async () => {
    const user = userEvent.setup()
    render(<ChargeExplainer />)
    await user.click(screen.getByRole('button', { name: /explain this charge/i }))
    expect(await screen.findByRole('alert')).toBeInTheDocument()
    expect(
      screen.getByText(/paste a deduction notification first/i),
    ).toBeInTheDocument()
  })

  it('submits a message and renders a verified result', async () => {
    const user = userEvent.setup()
    mockExplain.mockResolvedValue(VERIFIED_RESPONSE)
    render(<ChargeExplainer />)
    await user.type(
      screen.getByRole('textbox', { name: /deduction notification/i }),
      'EcoCash: You have sent USD 25.00. Charge: USD 0.50.',
    )
    await user.click(screen.getByRole('button', { name: /explain this charge/i }))
    await waitFor(() =>
      expect(screen.getByText('VERIFIED CHARGE')).toBeInTheDocument(),
    )
    expect(mockExplain).toHaveBeenCalledTimes(1)
    expect(mockExplain.mock.calls[0][0]).toMatchObject({
      message: expect.stringContaining('USD 25.00'),
      language: 'en',
    })
  })

  it('shows loading state while explaining', async () => {
    const user = userEvent.setup()
    mockExplain.mockReturnValue(new Promise(() => {}))
    render(<ChargeExplainer />)
    await user.type(
      screen.getByRole('textbox', { name: /deduction notification/i }),
      'EcoCash charged 0.50.',
    )
    await user.click(screen.getByRole('button', { name: /explain this charge/i }))
    expect(await screen.findByRole('status')).toBeInTheDocument()
    expect(screen.getByRole('button', { name: /explaining/i })).toBeInTheDocument()
  })

  it('shows network error message on API failure', async () => {
    const user = userEvent.setup()
    mockExplain.mockRejectedValue(
      Object.assign(
        new Error('Cannot connect to the TrustLine server. Check your connection.'),
        { isNetwork: true },
      ),
    )
    render(<ChargeExplainer />)
    await user.type(
      screen.getByRole('textbox', { name: /deduction notification/i }),
      'EcoCash charged 0.50.',
    )
    await user.click(screen.getByRole('button', { name: /explain this charge/i }))
    await waitFor(() => expect(screen.getByRole('alert')).toBeInTheDocument())
    expect(
      screen.getByText(/could not explain the charge/i),
    ).toBeInTheDocument()
  })

  it('displays rate limit errors in the amber style', async () => {
    const user = userEvent.setup()
    mockExplain.mockRejectedValue(
      new Error("You've sent too many requests. Please wait 42 seconds before trying again."),
    )
    render(<ChargeExplainer />)
    await user.type(
      screen.getByRole('textbox', { name: /deduction notification/i }),
      'EcoCash charged 0.50.',
    )
    await user.click(screen.getByRole('button', { name: /explain this charge/i }))
    await waitFor(() => expect(screen.getByText(/rate limit reached/i)).toBeInTheDocument())
  })

  // -----------------------------------------------------------------------
  // Result presentation
  // -----------------------------------------------------------------------

  it('renders actual, expected, and difference cards', async () => {
    const user = userEvent.setup()
    mockExplain.mockResolvedValue(VERIFIED_RESPONSE)
    render(<ChargeExplainer />)
    await user.type(
      screen.getByRole('textbox', { name: /deduction notification/i }),
      'EcoCash charged 0.50.',
    )
    await user.click(screen.getByRole('button', { name: /explain this charge/i }))
    await waitFor(() => expect(screen.getByText('VERIFIED CHARGE')).toBeInTheDocument())
    expect(
      screen.getByLabelText('Actually deducted: 0.50'),
    ).toBeInTheDocument()
    expect(
      screen.getByLabelText('Expected per tariff: 0.50'),
    ).toBeInTheDocument()
    expect(
      screen.getByLabelText('Difference: 0.00'),
    ).toBeInTheDocument()
    expect(
      screen.getByText(/Tiered transaction charge/i),
    ).toBeInTheDocument()
    expect(
      screen.getByText(/Synthetic demonstration tariff/i),
    ).toBeInTheDocument()
    expect(
      screen.getByText(/example.org\/synthetic\/ecocash\/send-money/),
    ).toBeInTheDocument()
  })

  it('renders a complaint draft for a discrepancy with a copy button', async () => {
    const user = userEvent.setup()
    mockExplain.mockResolvedValue(DISCREPANCY_RESPONSE)
    render(<ChargeExplainer />)
    await user.type(
      screen.getByRole('textbox', { name: /deduction notification/i }),
      'EcoCash charged 2.50.',
    )
    await user.click(screen.getByRole('button', { name: /explain this charge/i }))
    await waitFor(() =>
      expect(screen.getByText('POTENTIAL DISCREPANCY')).toBeInTheDocument(),
    )
    expect(
      screen.getByText(/Draft enquiry to your operator/i),
    ).toBeInTheDocument()
    expect(
      screen.getByRole('button', { name: /copy the support enquiry draft/i }),
    ).toBeInTheDocument()
    expect(screen.getByText(/Nothing is sent automatically/i)).toBeInTheDocument()
  })

  it('shows AI extraction badge for LIVE_AI responses', async () => {
    const user = userEvent.setup()
    mockExplain.mockResolvedValue(DISCREPANCY_RESPONSE)
    render(<ChargeExplainer />)
    await user.type(
      screen.getByRole('textbox', { name: /deduction notification/i }),
      'EcoCash charged 2.50.',
    )
    await user.click(screen.getByRole('button', { name: /explain this charge/i }))
    await waitFor(() =>
      expect(screen.getByText(/Extracted by CAIMEx AI/i)).toBeInTheDocument(),
    )
    expect(screen.getByText(/Latency: 850ms/i)).toBeInTheDocument()
  })

  it('never presents an unsupported tariff as a verified result', async () => {
    const user = userEvent.setup()
    mockExplain.mockResolvedValue(UNSUPPORTED_RESPONSE)
    render(<ChargeExplainer />)
    await user.type(
      screen.getByRole('textbox', { name: /deduction notification/i }),
      'EcoCash data 5MB charged 0.99.',
    )
    await user.click(screen.getByRole('button', { name: /explain this charge/i }))
    await waitFor(() => expect(screen.getByText('UNSUPPORTED TARIFF')).toBeInTheDocument())
    expect(screen.queryByText('VERIFIED CHARGE')).not.toBeInTheDocument()
    expect(
      screen.getByText(/No verified tariff exists for this operator/i),
    ).toBeInTheDocument()
    expect(
      screen.getByLabelText('Actually deducted: 0.99'),
    ).toBeInTheDocument()
    expect(screen.getAllByText(/Not available/i).length).toBe(2)
  })

  it('shows missing information guidance for insufficient responses', async () => {
    const user = userEvent.setup()
    mockExplain.mockResolvedValue(INSUFFICIENT_RESPONSE)
    render(<ChargeExplainer />)
    await user.type(
      screen.getByRole('textbox', { name: /deduction notification/i }),
      'NetOne data charged something.',
    )
    await user.click(screen.getByRole('button', { name: /explain this charge/i }))
    await waitFor(() =>
      expect(screen.getByText('INSUFFICIENT INFORMATION')).toBeInTheDocument(),
    )
    expect(
      screen.getByText(/Usage quantity \(in MB\) is required/i),
    ).toBeInTheDocument()
  })

  it('lets the user review extracted details and switch to manual mode', async () => {
    const user = userEvent.setup()
    mockExplain.mockResolvedValue(INSUFFICIENT_RESPONSE)
    render(<ChargeExplainer />)
    await user.type(
      screen.getByRole('textbox', { name: /deduction notification/i }),
      'NetOne data charged something.',
    )
    await user.click(screen.getByRole('button', { name: /explain this charge/i }))
    await waitFor(() =>
      expect(screen.getByText(/Review the extracted details/i)).toBeInTheDocument(),
    )
    await user.click(
      screen.getByRole('button', { name: /review and correct in manual input mode/i }),
    )
    const operatorSelect = await screen.findByRole('combobox', {
      name: /operator/i,
    }) as HTMLSelectElement
    expect(operatorSelect.value).toBe('NetOne')
  })

  // -----------------------------------------------------------------------
  // Manual input flow
  // -----------------------------------------------------------------------

  it('submits manual input and renders the result', async () => {
    const user = userEvent.setup()
    mockExplain.mockResolvedValue(VERIFIED_RESPONSE)
    render(<ChargeExplainer />)
    await user.click(screen.getByRole('tab', { name: /manual input/i }))

    const amount = screen.getByRole('textbox', { name: /amount deducted/i })
    const transaction = screen.getByRole('textbox', { name: /transaction value/i })
    await user.type(amount, '0.50')
    await user.type(transaction, '25.00')

    await user.click(screen.getByRole('button', { name: /explain this charge/i }))
    await waitFor(() => expect(screen.getByText('VERIFIED CHARGE')).toBeInTheDocument())

    expect(mockExplain).toHaveBeenCalledTimes(1)
    const call = mockExplain.mock.calls[0][0]
    expect(call.manual_input).toMatchObject({
      operator: 'EcoCash',
      service_type: 'send_money',
      currency: 'USD',
      charged_amount: '0.50',
      transaction_amount: '25.00',
    })
  })

  it('clears inputs when Clear is clicked', async () => {
    const user = userEvent.setup()
    render(<ChargeExplainer />)
    const textarea = screen.getByRole('textbox', { name: /deduction notification/i })
    await user.type(textarea, 'EcoCash charged 0.50.')
    mockExplain.mockResolvedValue(VERIFIED_RESPONSE)
    await user.click(screen.getByRole('button', { name: /explain this charge/i }))
    await waitFor(() => expect(screen.getByText('VERIFIED CHARGE')).toBeInTheDocument())
    await user.click(screen.getByRole('button', { name: /clear and start over/i }))
    expect(textarea).toHaveValue('')
    expect(screen.queryByText('VERIFIED CHARGE')).not.toBeInTheDocument()
  })
})
