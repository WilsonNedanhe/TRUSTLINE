import { useLocale } from '../i18n'
import {
  AlertOctagon,
  AlertTriangle,
  HelpCircle,
  CheckCircle2,
  ShieldAlert,
  ShieldCheck,
} from 'lucide-react'
import type { ScamAnalyzeResponse, Verdict } from '../types/api'

interface VerdictCardProps {
  result: ScamAnalyzeResponse
}

interface VerdictStyle {
  bg: string
  border: string
  badge: string
  badgeText: string
  icon: React.ReactNode
  label: string
}

function getVerdictStyle(verdict: Verdict): VerdictStyle {
  switch (verdict) {
    case 'SCAM':
      return {
        bg: 'bg-danger/8',
        border: 'border-danger/40',
        badge: 'bg-danger',
        badgeText: 'text-white',
        icon: <AlertOctagon className="w-7 h-7 text-danger" aria-hidden="true" />,
        label: 'SCAM',
      }
    case 'LIKELY_SCAM':
      return {
        bg: 'bg-amber/8',
        border: 'border-amber/40',
        badge: 'bg-amber',
        badgeText: 'text-navy',
        icon: <AlertTriangle className="w-7 h-7 text-amber" aria-hidden="true" />,
        label: 'LIKELY SCAM',
      }
    case 'UNCERTAIN':
      return {
        bg: 'bg-white/5',
        border: 'border-white/20',
        badge: 'bg-white/20',
        badgeText: 'text-white',
        icon: <HelpCircle className="w-7 h-7 text-white/60" aria-hidden="true" />,
        label: 'UNCERTAIN',
      }
    case 'LIKELY_GENUINE':
      return {
        bg: 'bg-teal/8',
        border: 'border-teal/40',
        badge: 'bg-teal',
        badgeText: 'text-navy',
        icon: <CheckCircle2 className="w-7 h-7 text-teal" aria-hidden="true" />,
        label: 'LIKELY GENUINE',
      }
  }
}

function getRiskColor(risk: string) {
  switch (risk) {
    case 'HIGH':
      return 'text-danger'
    case 'MEDIUM':
      return 'text-amber'
    case 'LOW':
      return 'text-teal'
    default:
      return 'text-white/50'
  }
}

export function VerdictCard({ result }: VerdictCardProps) {
  const { t } = useLocale()
  const style = getVerdictStyle(result.verdict)

  return (
    <div
      role="region"
      aria-label={t("Analysis result")}
      className={`rounded-2xl border p-6 space-y-6 ${style.bg} ${style.border}`}
    >
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div className="flex items-center gap-4">
          {style.icon}
          <div>
            <span
              className={`inline-block px-3 py-1 rounded-full text-sm font-bold tracking-wide ${style.badge} ${style.badgeText}`}
            >
              {t(style.label)}
            </span>
            <div className="flex items-center gap-3 mt-1 text-sm text-white/50">
              <span>{t("Risk:")}{' '}
                <span className={`font-semibold ${getRiskColor(result.risk_level)}`}>
                  {t(result.risk_level)}
                </span>
              </span>
              <span aria-hidden="true">·</span>
              <span>{t("Confidence:")}{' '}
                <span className="font-semibold text-white/70">{t(result.confidence)}</span>
              </span>
            </div>
          </div>
        </div>

        <div className="flex flex-col items-end gap-1">
          <SourceBadge source={result.analysis_source} />
          {result.latency_ms && (
            <span className="text-xs text-white/30">{result.latency_ms}ms</span>
          )}
        </div>
      </div>

      {/* LIKELY_GENUINE disclaimer */}
      {result.verdict === 'LIKELY_GENUINE' && (
        <div className="flex gap-3 bg-teal/10 border border-teal/20 rounded-xl p-4">
          <ShieldCheck className="w-5 h-5 text-teal flex-shrink-0 mt-0.5" aria-hidden="true" />
          <div className="space-y-1">
            <p className="text-teal text-sm font-semibold">{t("This message appears legitimate")} </p>
            <p className="text-teal/80 text-sm leading-relaxed">{t("AI analysis examines text patterns but cannot verify sender identity or guarantee authenticity. Always verify directly with your mobile-money provider before acting on any financial request.")} </p>
          </div>
        </div>
      )}

      {/* FALLBACK warning */}
      {result.analysis_source === 'FALLBACK' && (
        <div className="flex gap-3 bg-amber/10 border border-amber/20 rounded-xl p-4">
          <ShieldAlert className="w-5 h-5 text-amber flex-shrink-0 mt-0.5" aria-hidden="true" />
          <div className="space-y-1">
            <p className="text-amber text-sm font-semibold">{t("Live AI analysis unavailable")}</p>
            <p className="text-amber/80 text-sm leading-relaxed">{t("The CAIMEx AI service could not be reached. This is a precautionary rule-based fallback verdict, not a live AI analysis of your specific message.")} {result.fallback_reason && (
                <span className="block mt-1">{t("Reason:")} {result.fallback_reason}</span>
              )}
            </p>
          </div>
        </div>
      )}

      {/* Explanation */}
      <div>
        <h3 className="text-sm font-semibold text-white/50 uppercase tracking-wide mb-2">{t("Explanation")} </h3>
        <p className="text-white/90 leading-relaxed">{result.explanation}</p>
      </div>

      {/* Red flags */}
      {result.red_flags.length > 0 && (
        <div>
          <h3 className="text-sm font-semibold text-white/50 uppercase tracking-wide mb-3">{t("Scam Indicators Detected")} </h3>
          <ul className="space-y-3" aria-label={t("Scam indicators")}>
            {result.red_flags.map((flag, i) => (
              <li key={i} className="flex items-start gap-3 bg-white/3 border border-white/8 rounded-lg p-3">
                <span
                  className="w-2 h-2 rounded-full bg-danger flex-shrink-0 mt-2"
                  aria-hidden="true"
                />
                <div className="flex-1 min-w-0">
                  <span className="text-white/90 text-sm font-medium block">{flag}</span>
                  <span className="text-white/50 text-xs block mt-1">
                    {t(getFlagExplanation(flag))}
                  </span>
                </div>
              </li>
            ))}
          </ul>
        </div>
      )}

      {/* Recommended actions */}
      {result.recommended_actions.length > 0 && (
        <div>
          <h3 className="text-sm font-semibold text-white/50 uppercase tracking-wide mb-3">{t("What To Do Next")} </h3>
          <ol className="space-y-3" aria-label={t("Recommended actions")}>
            {result.recommended_actions.map((action, i) => (
              <li key={i} className="flex items-start gap-3 group">
                <span
                  className="w-6 h-6 rounded-full bg-teal/20 text-teal text-xs font-bold flex items-center justify-center flex-shrink-0 mt-0.5 group-hover:bg-teal/30 transition-colors"
                  aria-hidden="true"
                >
                  {i + 1}
                </span>
                {/* Never render as a link — may contain scammer-supplied text */}
                <span className="text-white/85 text-sm leading-relaxed">{action}</span>
              </li>
            ))}
          </ol>
          {(result.verdict === 'SCAM' || result.verdict === 'LIKELY_SCAM') && (
            <div className="mt-4 flex items-start gap-2 bg-amber/5 border border-amber/20 rounded-lg p-3">
              <AlertTriangle className="w-4 h-4 text-amber flex-shrink-0 mt-0.5" aria-hidden="true" />
              <p className="text-amber/90 text-xs leading-relaxed">
                <strong className="font-semibold">{t("Preserve evidence:")}</strong> {t("Take a screenshot or save this message before deleting it. Evidence helps authorities track scammers.")} </p>
            </div>
          )}
        </div>
      )}

      {/* Security indicators */}
      <div className="flex flex-wrap gap-2 pt-2 border-t border-white/10">
        {result.redaction_applied && (
          <Chip label={t("Best-effort redaction applied")} color="teal" />
        )}
        {result.injection_attempt_detected && (
          <Chip label={t("Prompt-injection attempt detected")} color="amber" />
        )}
        {result.model && (
          <Chip label={`${t("Model:")} ${result.model}`} color="neutral" />
        )}
        {result.latency_ms && (
          <Chip label={`${t("Latency:")} ${result.latency_ms}ms`} color="neutral" />
        )}
        {result.prompt_tokens && result.completion_tokens && (
          <Chip
            label={t("{count} tokens", { count: result.prompt_tokens + result.completion_tokens })}
            color="neutral"
          />
        )}
      </div>

      {/* Disclaimer */}
      <p className="text-xs text-white/35 leading-relaxed border-t border-white/10 pt-4">
        {result.disclaimer}
      </p>
    </div>
  )
}

function SourceBadge({ source }: { source: string }) {
  const { t } = useLocale()
  if (source === 'LIVE_AI') {
    return (
      <span className="inline-flex items-center gap-1.5 text-xs font-medium text-teal bg-teal/10 border border-teal/20 px-2.5 py-1 rounded-full">
        <span className="w-1.5 h-1.5 rounded-full bg-teal animate-pulse" aria-hidden="true" />{t("LIVE AI")} </span>
    )
  }
  return (
    <span className="inline-flex items-center gap-1.5 text-xs font-medium text-amber bg-amber/10 border border-amber/20 px-2.5 py-1 rounded-full">
      <span className="w-1.5 h-1.5 rounded-full bg-amber" aria-hidden="true" />{t("FALLBACK")} </span>
  )
}

function Chip({
  label,
  color,
}: {
  label: string
  color: 'teal' | 'amber' | 'neutral'
}) {
  const styles = {
    teal: 'bg-teal/10 text-teal border-teal/20',
    amber: 'bg-amber/10 text-amber border-amber/20',
    neutral: 'bg-white/5 text-white/40 border-white/10',
  }
  return (
    <span className={`text-xs px-2.5 py-1 rounded-full border ${styles[color]}`}>
      {label}
    </span>
  )
}

/**
 * Provides educational context for common scam indicators.
 * Matches common red-flag patterns returned by the backend.
 */
function getFlagExplanation(flag: string): string {
  const lower = flag.toLowerCase()
  
  // PIN/OTP/Password requests
  if (lower.includes('pin') || lower.includes('otp') || lower.includes('password')) {
    return 'Legitimate providers never ask for PINs, OTPs, or passwords via SMS.'
  }
  
  // Urgency/pressure
  if (lower.includes('urgent') || lower.includes('immediately') || lower.includes('expire')) {
    return 'Scammers create artificial urgency to pressure you into acting without thinking.'
  }
  
  // Account suspension threats
  if (lower.includes('suspend') || lower.includes('block') || lower.includes('deactivat')) {
    return 'Real providers do not threaten account suspension via unsolicited SMS.'
  }
  
  // Link/URL requests
  if (lower.includes('link') || lower.includes('url') || lower.includes('click')) {
    return 'Phishing links can steal your credentials. Verify independently before clicking.'
  }
  
  // Prize/reward claims
  if (lower.includes('won') || lower.includes('prize') || lower.includes('reward')) {
    return 'Unexpected prize notifications are a common fraud tactic.'
  }
  
  // Financial requests
  if (lower.includes('send money') || lower.includes('transfer') || lower.includes('pay')) {
    return 'Legitimate services initiate payments through official channels, not SMS requests.'
  }
  
  // Generic fallback
  return 'This pattern is associated with known fraud tactics.'
}
