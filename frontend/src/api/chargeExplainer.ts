/**
 * API client for the TrustLine Charge Explainer endpoint.
 *
 * Security constraints (mirrors scamAnalyzer.ts):
 * - Never stores submitted messages or billing data.
 * - Never logs raw message content.
 * - No credentials are sent from the frontend.
 * - Financial amounts travel as strings (exact decimals, never floats).
 */

import type {
  ChargeExplainRequest,
  ChargeExplainResponse,
  ApiError,
} from '../types/api'

const API_BASE = '/api/v1'
const EXPLAIN_TIMEOUT_MS = 45_000

export async function explainCharge(
  request: ChargeExplainRequest,
  signal?: AbortSignal,
): Promise<ChargeExplainResponse> {
  const controller = new AbortController()
  const timeoutId = setTimeout(() => controller.abort(), EXPLAIN_TIMEOUT_MS)

  const combinedSignal = signal
    ? anySignal([signal, controller.signal])
    : controller.signal

  try {
    const response = await fetch(`${API_BASE}/charges/explain`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(request),
      signal: combinedSignal,
    })

    if (!response.ok) {
      if (response.status === 429) {
        const retryAfter = response.headers.get('Retry-After')
        const seconds = retryAfter ? parseInt(retryAfter, 10) : null
        const retryMsg = seconds
          ? `Please wait ${seconds} second${seconds !== 1 ? 's' : ''} before trying again.`
          : 'Please wait a moment before trying again.'
        throw makeError(
          `You've sent too many requests. ${retryMsg}`,
          false,
        )
      }

      const errorBody = await response.json().catch(() => ({}))

      // FastAPI validation errors: surface the first field message
      let detail = errorBody?.detail
      if (Array.isArray(detail) && detail.length > 0) {
        detail = detail[0]?.msg ?? 'Invalid input.'
      }
      throw makeError(
        typeof detail === 'string' && detail
          ? detail
          : `The request could not be processed (HTTP ${response.status}).`,
        false,
      )
    }

    return (await response.json()) as ChargeExplainResponse
  } catch (err) {
    if (err instanceof Error && err.name === 'AbortError') {
      throw makeError('The request timed out. Please try again.', true)
    }
    if (err instanceof TypeError && err.message.includes('fetch')) {
      throw makeError(
        'Cannot connect to the TrustLine server. Check your connection.',
        true,
      )
    }
    throw err
  } finally {
    clearTimeout(timeoutId)
  }
}

function makeError(message: string, isNetwork: boolean): ApiError & Error {
  const e = new Error(message) as ApiError & Error
  e.isNetwork = isNetwork
  return e
}

/** Returns an AbortSignal that fires when any of the given signals fire. */
function anySignal(signals: AbortSignal[]): AbortSignal {
  const controller = new AbortController()
  for (const signal of signals) {
    if (signal.aborted) {
      controller.abort()
      break
    }
    signal.addEventListener('abort', () => controller.abort(), { once: true })
  }
  return controller.signal
}
