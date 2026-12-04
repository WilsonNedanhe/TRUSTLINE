/**
 * API client for the TrustLine scam analysis endpoint.
 *
 * Security constraints:
 * - Never stores submitted messages in localStorage or sessionStorage.
 * - Never logs raw message content to the console.
 * - Credentials are never sent from the frontend (backend holds them).
 */

import type { ScamAnalyzeRequest, ScamAnalyzeResponse, ApiError } from '../types/api'

const API_BASE = '/api/v1'
const ANALYZE_TIMEOUT_MS = 45_000

export async function analyzeMessage(
  request: ScamAnalyzeRequest,
  signal?: AbortSignal,
): Promise<ScamAnalyzeResponse> {
  const controller = new AbortController()
  const timeoutId = setTimeout(() => controller.abort(), ANALYZE_TIMEOUT_MS)

  // Merge caller's signal with the timeout signal
  const combinedSignal = signal
    ? anySignal([signal, controller.signal])
    : controller.signal

  try {
    const response = await fetch(`${API_BASE}/scam/analyze`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(request),
      signal: combinedSignal,
    })

    if (!response.ok) {
      // Handle rate limit (429)
      if (response.status === 429) {
        const retryAfter = response.headers.get('Retry-After')
        const seconds = retryAfter ? parseInt(retryAfter, 10) : null
        const retryMsg = seconds
          ? `Please wait ${seconds} second${seconds !== 1 ? 's' : ''} before trying again.`
          : 'Please wait a moment before trying again.'
        throw makeError(
          `You've sent too many requests. ${retryMsg}`,
          false,
          429,
          seconds ?? undefined,
        )
      }

      const errorBody = await response.json().catch(() => ({}))
      const detail = errorBody?.detail ?? `HTTP ${response.status}`
      throw makeError(detail, false, response.status)
    }

    return (await response.json()) as ScamAnalyzeResponse
  } catch (err) {
    if (err instanceof Error && err.name === 'AbortError') {
      throw makeError('The request timed out. Please try again.', true)
    }
    if (err instanceof TypeError && err.message.includes('fetch')) {
      throw makeError('Cannot connect to the TrustLine server. Check your connection.', true)
    }
    throw err
  } finally {
    clearTimeout(timeoutId)
  }
}

function makeError(
  message: string,
  isNetwork: boolean,
  statusCode?: number,
  retryAfter?: number,
): ApiError & Error {
  const e = new Error(message) as ApiError & Error
  e.isNetwork = isNetwork
  if (statusCode !== undefined) (e as any).statusCode = statusCode
  if (retryAfter !== undefined) (e as any).retryAfter = retryAfter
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
