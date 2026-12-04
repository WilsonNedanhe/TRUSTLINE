import { useLocale } from '../i18n'
import { useState } from 'react'
import {
  CheckCircle2,
  AlertTriangle,
  HelpCircle,
  XCircle,
  Copy,
  Check,
  Calculator,
  ExternalLink,
  ListChecks,
} from 'lucide-react'
import type { ChargeExplainResponse, ChargeStatus } from '../types/api'

interface ChargeResultCardProps {
  result: ChargeExplainResponse
}

const STATUS_META: Record<
  ChargeStatus,
  { label: string; icon: React.ReactNode; classes: string; badge: string }
> = {
  VERIFIED_CHARGE: {
    label: 'Charge matches tariff',
    icon: <CheckCircle2 className="w-6 h-6 text-teal" aria-hidden="true" />,
    classes: 'bg-teal/8 border-teal/40',
    badge: 'bg-teal text-navy',
  },
  POTENTIAL_DISCREPANCY: {
    label: 'Potential discrepancy',
    icon: <AlertTriangle className="w-6 h-6 text-amber" aria-hidden="true" />,
    classes: 'bg-amber/8 border-amber/40',
    badge: 'bg-amber text-navy',
  },
  INSUFFICIENT_INFORMATION: {
    label: 'Insufficient information',
    icon: <HelpCircle className="w-6 h-6 text-white/60" aria-hidden="true" />,
    classes: 'bg-white/5 border-white/20',
    badge: 'bg-white/20 text-white',
  },
  UNSUPPORTED_TARIFF: {
    label: 'Unsupported tariff',
    icon: <XCircle className="w-6 h-6 text-danger" aria-hidden="true" />,
    classes: 'bg-danger/8 border-danger/40',
    badge: 'bg-danger text-white',
  },
}

function MoneyCard({
  title,
  value,
  currency,
  tone,
}: {
  title: string
  value: string | null
  currency: string | null
  tone: 'neutral' | 'teal' | 'amber' | 'danger'
}) {
  const { t } = useLocale()
  const toneClasses = {
    neutral: 'bg-white/5 border-white/15',
    teal: 'bg-teal/10 border-teal/30',
    amber: 'bg-amber/10 border-amber/30',
    danger: 'bg-danger/10 border-danger/30',
  }[tone]
  return (
    <div className={`rounded-xl border p-4 ${toneClasses}`}>
      <p className="text-xs uppercase tracking-wide text-white/50 font-semibold">{title}</p>
      <p className="text-2xl font-bold mt-1 break-words" aria-label={`${title}: ${value ?? t('unknown')}`}>
        {value !== null ? (
          <>
            <span className="text-white/50 text-lg">{currency ?? ''} </span>
            {value}
          </>
        ) : (
          <span className="text-white/40 text-lg font-normal">{t("Not available")}</span>
        )}
      </p>
    </div>
  )
}

export function ChargeResultCard({ result: calculation }: ChargeResultCardProps) {
  const { t, language } = useLocale()
  const guidance = calculation.localized_guidance?.[language]
  const result = guidance ? {
    ...calculation, ...guidance,
    calculation_breakdown: calculation.calculation_breakdown.map((line, i) => ({
      ...line, label: guidance.breakdown_labels[i] ?? line.label,
    })),
  } : calculation
  const meta = STATUS_META[result.status]
  const [copied, setCopied] = useState(false)

  const copyComplaint = async () => {
    if (!result.complaint_draft) return
    try {
      await navigator.clipboard.writeText(result.complaint_draft)
      setCopied(true)
      setTimeout(() => setCopied(false), 2500)
    } catch {
      // Clipboard unavailable (e.g. insecure context) — user selects manually
    }
  }

  return (
    <div
      role="region"
      aria-label={t("Charge explanation result")}
      className={`rounded-2xl border p-6 space-y-6 ${meta.classes}`}
    >
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div className="flex items-center gap-4">
          {meta.icon}
          <div>
            <span
              className={`inline-block px-3 py-1 rounded-full text-sm font-bold tracking-wide ${meta.badge}`}
            >
              {t(result.status.replace(/_/g, ' '))}
            </span>
            <p className="text-sm text-white/60 mt-1">{t(meta.label)}</p>
          </div>
        </div>
        <div className="flex flex-col items-start sm:items-end gap-1 text-xs text-white/40">
          {result.analysis_source === 'LIVE_AI' && (
            <span className="inline-flex items-center gap-1.5 text-teal">
              <span className="w-1.5 h-1.5 rounded-full bg-teal animate-pulse" aria-hidden="true" />{t("Extracted by CAIMEx AI")} </span>
          )}
          {result.analysis_source === 'MANUAL_INPUT' && (
            <span>{t("From your manual input")}</span>
          )}
          {result.analysis_source === 'FALLBACK' && (
            <span className="text-amber">{t("Extraction unavailable — fallback")}</span>
          )}
          {result.model && <span>{t("Model:")} {result.model}</span>}
          {result.latency_ms !== null && <span>{t("Latency:")} {result.latency_ms}ms</span>}
        </div>
      </div>

      {/* Money cards */}
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
        <MoneyCard
          title={t("Actually deducted")}
          value={result.actual_charge}
          currency={result.currency}
          tone="neutral"
        />
        <MoneyCard
          title={t("Expected per tariff")}
          value={result.expected_charge}
          currency={result.currency}
          tone={result.status === 'POTENTIAL_DISCREPANCY' ? 'teal' : 'neutral'}
        />
        <MoneyCard
          title={t("Difference")}
          value={result.difference}
          currency={result.currency}
          tone={
            result.status === 'POTENTIAL_DISCREPANCY'
              ? 'amber'
              : result.status === 'VERIFIED_CHARGE'
                ? 'teal'
                : 'neutral'
          }
        />
      </div>

      {/* UNSUPPORTED_TARIFF: never dressed as a verified result */}
      {result.status === 'UNSUPPORTED_TARIFF' && (
        <div className="flex gap-3 bg-danger/10 border border-danger/25 rounded-xl p-4">
          <XCircle className="w-5 h-5 text-danger flex-shrink-0 mt-0.5" aria-hidden="true" />
          <p className="text-danger/90 text-sm leading-relaxed">{t("No verified tariff exists for this operator, service, and currency combination. TrustLine never converts between currencies or guesses rates, so no expected charge was calculated.")} </p>
        </div>
      )}

      {/* Explanation */}
      <div>
        <h3 className="text-sm font-semibold text-white/50 uppercase tracking-wide mb-2">{t("Explanation")} </h3>
        <p className="text-white/90 leading-relaxed">{result.explanation}</p>
      </div>

      {/* Calculation breakdown */}
      {result.calculation_breakdown.length > 0 && (
        <div>
          <h3 className="text-sm font-semibold text-white/50 uppercase tracking-wide mb-3 flex items-center gap-2">
            <Calculator className="w-4 h-4" aria-hidden="true" />{t("Calculation breakdown")} </h3>
          <ul className="space-y-1.5" aria-label={t("Calculation breakdown")}>
            {result.calculation_breakdown.map((line, i) => (
              <li
                key={i}
                className="flex justify-between gap-4 text-sm bg-white/3 border border-white/8 rounded-lg px-3 py-2"
              >
                <span className="text-white/75">{line.label}</span>
                <span className="font-mono text-white/90">{line.amount}</span>
              </li>
            ))}
          </ul>
        </div>
      )}

      {/* Tariff provenance */}
      {(result.tariff_source || result.tariff_effective_date) && (
        <div className="flex flex-col sm:flex-row sm:items-center gap-2 sm:gap-6 text-xs text-white/50">
          {result.tariff_source && (
            <span className="flex items-center gap-1.5">
              <ExternalLink className="w-3.5 h-3.5" aria-hidden="true" />{t("Tariff source:")} <span className="text-white/70 break-all">{result.tariff_source}</span>
            </span>
          )}
          {result.tariff_effective_date && (
            <span>{t("Effective:")} {result.tariff_effective_date}</span>
          )}
          {result.tariff_verification === 'SYNTHETIC_DEMO' && (
            <span className="text-amber/90 font-medium">{t("⚠ Synthetic demonstration tariff — not an official operator rate")} </span>
          )}
        </div>
      )}

      {/* Missing information */}
      {result.missing_information.length > 0 && (
        <div>
          <h3 className="text-sm font-semibold text-white/50 uppercase tracking-wide mb-3 flex items-center gap-2">
            <ListChecks className="w-4 h-4" aria-hidden="true" />{t("Information needed")} </h3>
          <ul className="space-y-1.5" aria-label={t("Missing information")}>
            {result.missing_information.map((item, i) => (
              <li key={i} className="flex items-start gap-2 text-sm text-white/75">
                <span
                  className="w-1.5 h-1.5 rounded-full bg-amber mt-2 flex-shrink-0"
                  aria-hidden="true"
                />
                {item}
              </li>
            ))}
          </ul>
        </div>
      )}

      {/* Recommended actions */}
      {result.recommended_actions.length > 0 && (
        <div>
          <h3 className="text-sm font-semibold text-white/50 uppercase tracking-wide mb-3">{t("What to do next")} </h3>
          <ol className="space-y-2" aria-label={t("Recommended actions")}>
            {result.recommended_actions.map((action, i) => (
              <li key={i} className="flex items-start gap-3">
                <span
                  className="w-6 h-6 rounded-full bg-teal/20 text-teal text-xs font-bold flex items-center justify-center flex-shrink-0 mt-0.5"
                  aria-hidden="true"
                >
                  {i + 1}
                </span>
                <span className="text-white/85 text-sm leading-relaxed">{action}</span>
              </li>
            ))}
          </ol>
        </div>
      )}

      {/* Complaint draft */}
      {result.complaint_draft && (
        <div className="bg-white/3 border border-white/12 rounded-xl p-4 space-y-3">
          <div className="flex items-center justify-between gap-3">
            <h3 className="text-sm font-semibold text-white/70">{t("Draft enquiry to your operator")} </h3>
            <button
              onClick={copyComplaint}
              className="inline-flex items-center gap-1.5 bg-teal text-navy text-xs font-bold px-3 py-1.5 rounded-lg hover:bg-teal/90 transition-colors focus-visible:outline-2 focus-visible:outline-teal"
              aria-label={t("Copy the support enquiry draft to the clipboard")}
            >
              {copied ? (
                <>
                  <Check className="w-3.5 h-3.5" aria-hidden="true" />{t("Copied")} </>
              ) : (
                <>
                  <Copy className="w-3.5 h-3.5" aria-hidden="true" />{t("Copy draft")} </>
              )}
            </button>
          </div>
          <pre className="text-xs text-white/80 whitespace-pre-wrap font-sans leading-relaxed max-h-72 overflow-y-auto bg-navy/60 border border-white/8 rounded-lg p-3">
            {result.complaint_draft}
          </pre>
          <p className="text-xs text-white/40">{t("Nothing is sent automatically. Copy the draft and send it through your operator's official support channel. Do not include your PIN, OTP, or passwords in any enquiry.")} </p>
        </div>
      )}

      {/* Disclaimer */}
      <p className="text-xs text-white/35 leading-relaxed border-t border-white/10 pt-4">
        {result.disclaimer}
      </p>
    </div>
  )
}
