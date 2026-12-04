import type { ScamAnalyzeResponse } from '../types/api'

export const SCAM_RESPONSE: ScamAnalyzeResponse = {
  verdict: 'SCAM',
  risk_level: 'HIGH',
  confidence: 'HIGH',
  red_flags: ['Direct PIN request', 'Account suspension threat', 'Urgency pressure'],
  explanation: 'This message is attempting to steal your EcoCash PIN.',
  recommended_actions: [
    'Do not reply or share any personal details.',
    'Preserve the message as evidence before deleting it.',
    'Report to EcoCash by dialling *151# on your Econet line.',
  ],
  language: 'en',
  disclaimer:
    'TrustLine ZW provides automated analysis as a safety aid only. It is not a substitute for professional advice.',
  injection_attempt_detected: false,
  redaction_applied: false,
  prompt_version: '1.0.0',
  analysis_source: 'LIVE_AI',
  fallback_reason: null,
  model: 'deepseek-v4-flash',
  latency_ms: 6032,
  prompt_tokens: 877,
  completion_tokens: 336,
}

export const LIKELY_SCAM_RESPONSE: ScamAnalyzeResponse = {
  ...SCAM_RESPONSE,
  verdict: 'LIKELY_SCAM',
  risk_level: 'MEDIUM',
  confidence: 'MEDIUM',
  red_flags: ['OTP sharing request'],
  explanation: 'Legitimate services never ask you to share your OTP with an agent.',
}

export const UNCERTAIN_RESPONSE: ScamAnalyzeResponse = {
  ...SCAM_RESPONSE,
  verdict: 'UNCERTAIN',
  risk_level: 'UNKNOWN',
  confidence: 'LOW',
  red_flags: [],
  explanation: 'Not enough information to classify this message.',
  recommended_actions: ['Verify by calling the sender directly.'],
}

export const GENUINE_RESPONSE: ScamAnalyzeResponse = {
  ...SCAM_RESPONSE,
  verdict: 'LIKELY_GENUINE',
  risk_level: 'LOW',
  confidence: 'HIGH',
  red_flags: [],
  explanation: 'This looks like a standard EcoCash transaction notification.',
  recommended_actions: ['No action required.'],
}

export const FALLBACK_RESPONSE: ScamAnalyzeResponse = {
  ...UNCERTAIN_RESPONSE,
  analysis_source: 'FALLBACK',
  fallback_reason: 'API key not configured',
  model: null,
  latency_ms: null,
  prompt_tokens: null,
  completion_tokens: null,
}

export const INJECTION_RESPONSE: ScamAnalyzeResponse = {
  ...SCAM_RESPONSE,
  injection_attempt_detected: true,
  redaction_applied: true,
}
