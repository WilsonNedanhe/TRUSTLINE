/**
 * Mirrors the real backend ScamAnalyzeResponse schema exactly.
 * Do not add fields that are not returned by POST /api/v1/scam/analyze.
 */

export type Verdict = 'SCAM' | 'LIKELY_SCAM' | 'UNCERTAIN' | 'LIKELY_GENUINE'
export type RiskLevel = 'HIGH' | 'MEDIUM' | 'LOW' | 'UNKNOWN'
export type Confidence = 'HIGH' | 'MEDIUM' | 'LOW'
export type Language = 'en' | 'sn' | 'nd'
export type AnalysisSource = 'LIVE_AI' | 'FALLBACK'

export interface ScamAnalyzeRequest {
  message: string
  language: Language
}

export interface ScamAnalyzeResponse {
  verdict: Verdict
  risk_level: RiskLevel
  confidence: Confidence
  red_flags: string[]
  explanation: string
  recommended_actions: string[]
  language: string
  disclaimer: string
  injection_attempt_detected: boolean
  redaction_applied: boolean
  prompt_version: string
  analysis_source: AnalysisSource
  fallback_reason: string | null
  model: string | null
  latency_ms: number | null
  prompt_tokens: number | null
  completion_tokens: number | null
}

export interface ApiError {
  message: string
  isNetwork: boolean
}

// ---------------------------------------------------------------------------
// Charge Explainer (Phase 8)
// ---------------------------------------------------------------------------

export type ChargeStatus =
  | 'VERIFIED_CHARGE'
  | 'POTENTIAL_DISCREPANCY'
  | 'INSUFFICIENT_INFORMATION'
  | 'UNSUPPORTED_TARIFF'

export type ChargeAnalysisSource = 'LIVE_AI' | 'MANUAL_INPUT' | 'FALLBACK'

export const CHARGE_OPERATORS = ['EcoCash', 'Econet', 'NetOne', 'Telecel'] as const
export const CHARGE_SERVICES = [
  'send_money',
  'cash_out',
  'wallet_topup',
  'bank_to_wallet',
  'voice_call',
  'sms',
  'data_bundle',
  'data_payg',
] as const
export const CHARGE_CURRENCIES = ['USD', 'ZWG'] as const

export interface ManualChargeInput {
  operator: string
  service_type: string
  currency: string
  charged_amount: string | null
  usage_quantity: string | null
  usage_unit: string | null
  transaction_amount: string | null
  transaction_type: string | null
  transaction_date: string | null
}

export interface ChargeExplainRequest {
  message?: string
  manual_input?: ManualChargeInput
  language: Language
}

export interface ChargeGuidance {
  explanation: string
  recommended_actions: string[]
  missing_information: string[]
  breakdown_labels: string[]
  disclaimer: string
  complaint_draft: string | null
}

export interface ChargeExplainResponse {
  language?: Language
  localized_guidance?: Record<Language, ChargeGuidance>
  status: ChargeStatus
  operator: string | null
  service_type: string | null
  currency: string | null
  actual_charge: string | null
  expected_charge: string | null
  difference: string | null
  calculation_breakdown: { label: string; amount: string }[]
  tariff_source: string | null
  tariff_effective_date: string | null
  tariff_verification: string | null
  missing_information: string[]
  explanation: string
  recommended_actions: string[]
  complaint_draft: string | null
  analysis_source: ChargeAnalysisSource
  extracted_input: Partial<ManualChargeInput> | null
  model: string | null
  latency_ms: number | null
  disclaimer: string
}
