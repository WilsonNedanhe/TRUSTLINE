import { displayError, languageOptions, useLocale } from '../i18n'
import { useState, useRef, useCallback } from 'react'
import {
  Receipt,
  ClipboardPaste,
  Keyboard,
  Loader2,
  Clock,
  WifiOff,
  ChevronDown,
  RotateCcw,
  AlertCircle,
  Wand2,
} from 'lucide-react'
import { explainCharge } from '../api/chargeExplainer'
import { ChargeResultCard } from './ChargeResultCard'
import { SAMPLE_CHARGES } from '../data/sampleCharges'
import {
  CHARGE_OPERATORS,
  CHARGE_SERVICES,
  CHARGE_CURRENCIES,
  type ChargeExplainResponse,
  type Language,
  type ManualChargeInput,
} from '../types/api'

const MAX_LENGTH = 2000


type Mode = 'message' | 'manual'

interface ManualForm {
  operator: string
  service_type: string
  currency: string
  charged_amount: string
  usage_quantity: string
  usage_unit: string
  transaction_amount: string
  transaction_type: string
  transaction_date: string
}

const EMPTY_FORM: ManualForm = {
  operator: 'EcoCash',
  service_type: 'send_money',
  currency: 'USD',
  charged_amount: '',
  usage_quantity: '',
  usage_unit: '',
  transaction_amount: '',
  transaction_type: '',
  transaction_date: '',
}

export function ChargeExplainer() {
  const { t, language, setLanguage } = useLocale()
  const [mode, setMode] = useState<Mode>('message')
  const [message, setMessage] = useState('')
  const [form, setForm] = useState<ManualForm>(EMPTY_FORM)
  const [loading, setLoading] = useState(false)
  const [result, setResult] = useState<ChargeExplainResponse | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [showSamples, setShowSamples] = useState(false)
  const abortRef = useRef<AbortController | null>(null)
  const resultRef = useRef<HTMLDivElement>(null)

  const setField = (key: keyof ManualForm, value: string) =>
    setForm((f) => ({ ...f, [key]: value }))

  const switchMode = (next: Mode) => {
    setMode(next)
    setResult(null)
    setError(null)
  }

  const prefillManualFrom = (extracted: Partial<ManualChargeInput> | null) => {
    setForm((f) => ({
      ...f,
      operator: extracted?.operator ?? f.operator,
      service_type: extracted?.service_type ?? f.service_type,
      currency: extracted?.currency ?? f.currency,
      charged_amount: extracted?.charged_amount ?? '',
      usage_quantity: extracted?.usage_quantity ?? '',
      usage_unit: extracted?.usage_unit ?? '',
      transaction_amount: extracted?.transaction_amount ?? '',
      transaction_type: extracted?.transaction_type ?? '',
      transaction_date: extracted?.transaction_date ?? '',
    }))
    setMode('manual')
    setResult(null)
    setError(null)
  }

  const handleExplain = useCallback(async () => {
    if (loading) return

    const request =
      mode === 'message'
        ? message.trim().length > 0
          ? { message: message.trim(), language }
          : null
        : form.charged_amount || form.usage_quantity || form.transaction_amount
          ? {
              manual_input: {
                operator: form.operator,
                service_type: form.service_type,
                currency: form.currency,
                charged_amount: form.charged_amount || null,
                usage_quantity: form.usage_quantity || null,
                usage_unit: form.usage_unit || null,
                transaction_amount: form.transaction_amount || null,
                transaction_type: form.transaction_type || null,
                transaction_date: form.transaction_date || null,
              },
              language,
            }
          : null

    if (!request) {
      setError(
        mode === 'message'
          ? 'Paste a deduction notification first, or switch to manual input.'
          : 'Enter at least the deducted amount, usage, or transaction value.',
      )
      return
    }

    abortRef.current?.abort()
    const controller = new AbortController()
    abortRef.current = controller

    setLoading(true)
    setResult(null)
    setError(null)

    try {
      const response = await explainCharge(request, controller.signal)
      setResult(response)
      setTimeout(
        () => resultRef.current?.scrollIntoView({ behavior: 'smooth', block: 'start' }),
        100,
      )
    } catch (err) {
      if (err instanceof Error && err.name !== 'AbortError') {
        setError(err.message)
      }
    } finally {
      setLoading(false)
    }
  }, [mode, message, form, language, loading])

  const handleClear = useCallback(() => {
    abortRef.current?.abort()
    setMessage('')
    setForm(EMPTY_FORM)
    setResult(null)
    setError(null)
    setLoading(false)
  }, [])

  const isRateLimit = (error ?? '').includes('too many requests')

  return (
    <div className="min-h-screen pt-24 pb-16 px-4">
      <div className="max-w-2xl mx-auto space-y-6">
        {/* Page header */}
        <div className="text-center space-y-4">
          <div className="inline-flex items-center gap-2 bg-teal/10 border border-teal/20 rounded-full px-4 py-2">
            <Receipt className="w-4 h-4 text-teal" aria-hidden="true" />
            <span className="text-teal text-sm font-medium">{t("Charge Explainer")}</span>
          </div>
          <h1 className="text-3xl sm:text-4xl font-bold">{t("Understand a deduction")} </h1>
          <p className="text-white/60 text-sm sm:text-base leading-relaxed max-w-lg mx-auto">{t("Paste a charge notification or enter the details yourself. TrustLine compares the deduction against published tariff data with exact decimal arithmetic. Numbers are redacted before any AI processing; nothing is stored.")} </p>
        </div>

        {/* Input card */}
        <div className="bg-white/4 border border-white/12 rounded-2xl p-5 space-y-5">
          {/* Mode toggle + language */}
          <div className="flex flex-col sm:flex-row gap-3 sm:items-end">
            <div
              className="flex bg-white/8 rounded-xl p-1 gap-1 flex-1"
              role="tablist"
              aria-label={t("Input mode")}
            >
              <ModeTab
                active={mode === 'message'}
                onClick={() => switchMode('message')}
                icon={<ClipboardPaste className="w-4 h-4" aria-hidden="true" />}
                label={t("Paste notification")}
              />
              <ModeTab
                active={mode === 'manual'}
                onClick={() => switchMode('manual')}
                icon={<Keyboard className="w-4 h-4" aria-hidden="true" />}
                label={t("Manual input")}
              />
            </div>
            <div className="flex-1">
              <label htmlFor="charge-language" className="text-xs text-white/50 font-medium mb-1 block">{t("Explanation language")} </label>
              <select
                id="charge-language"
                value={language}
                onChange={(e) => setLanguage(e.target.value as Language)}
                disabled={loading}
                className="w-full bg-white/8 border border-white/15 rounded-lg px-3 py-2.5 text-sm text-white focus:outline-none focus:border-teal/50 disabled:opacity-50 appearance-none cursor-pointer"
                aria-label={t("Select explanation language")}
              >
                {languageOptions.map((l) => (
                  <option key={l.value} value={l.value} className="bg-navy">
                    {t(l.label)}
                  </option>
                ))}
              </select>
            </div>
          </div>

          {/* Message mode */}
          {mode === 'message' ? (
            <div className="space-y-3">
              <div>
                <label className="text-xs text-white/50 font-medium mb-1 block">{t("Try a demonstration example (synthetic data)")} </label>
                <div className="relative">
                  <button
                    onClick={() => setShowSamples(!showSamples)}
                    disabled={loading}
                    className="w-full flex items-center justify-between bg-white/8 border border-white/15 rounded-lg px-3 py-2.5 text-sm text-white/70 hover:text-white hover:border-white/25 transition-colors disabled:opacity-50"
                    aria-expanded={showSamples}
                    aria-haspopup="listbox"
                  >
                    <span>{t("Load a demonstration example…")}</span>
                    <ChevronDown
                      className={`w-4 h-4 transition-transform ${showSamples ? 'rotate-180' : ''}`}
                      aria-hidden="true"
                    />
                  </button>
                  {showSamples && (
                    <div
                      className="absolute top-full left-0 right-0 mt-1 bg-[#0d2538] border border-white/15 rounded-xl overflow-hidden z-20 shadow-xl"
                      role="listbox"
                      aria-label={t("Demonstration examples")}
                    >
                      {SAMPLE_CHARGES.map((s) => (
                        <button
                          key={s.id}
                          role="option"
                          aria-selected={false}
                          onClick={() => {
                            setMessage(s.message)
                            setShowSamples(false)
                            setResult(null)
                            setError(null)
                          }}
                          className="w-full text-left px-4 py-3 text-sm hover:bg-white/8 transition-colors border-b border-white/5 last:border-0"
                        >
                          <span className="text-white font-medium block">{t(s.label)}</span>
                          <span className="text-white/40 text-xs">{t(s.note)}</span>
                        </button>
                      ))}
                    </div>
                  )}
                </div>
              </div>

              <div>
                <label htmlFor="charge-message" className="text-xs text-white/50 font-medium mb-1 block">{t("Deduction notification")} </label>
                <textarea
                  id="charge-message"
                  value={message}
                  onChange={(e) => setMessage(e.target.value)}
                  disabled={loading}
                  maxLength={MAX_LENGTH}
                  rows={5}
                  placeholder={t("Paste the charge or deduction SMS here…")}
                  className="w-full bg-white/5 border border-white/15 rounded-xl px-4 py-3 text-sm text-white placeholder-white/30 resize-none focus:outline-none focus:border-teal/50 disabled:opacity-50 leading-relaxed"
                  aria-describedby="charge-privacy-note"
                  spellCheck={false}
                />
                <div className="flex justify-between items-center mt-1.5">
                  <span id="charge-privacy-note" className="text-xs text-white/35">{t("Not stored · Best-effort redaction before AI processing")} </span>
                  <span className="text-xs font-mono text-white/35">
                    {message.length}/{MAX_LENGTH}
                  </span>
                </div>
              </div>
            </div>
          ) : (
            /* Manual mode */
            <div className="space-y-4">
              <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
                <SelectField
                  id="charge-operator"
                  label={t("Operator")}
                  value={form.operator}
                  onChange={(v) => setField('operator', v)}
                  options={CHARGE_OPERATORS.map((o) => ({ value: o, label: o }))}
                  disabled={loading}
                />
                <SelectField
                  id="charge-service"
                  label={t("Service")}
                  value={form.service_type}
                  onChange={(v) => setField('service_type', v)}
                  options={CHARGE_SERVICES.map((s) => ({
                    value: s,
                    label: t(s.replace(/_/g, ' ')),
                  }))}
                  disabled={loading}
                />
                <SelectField
                  id="charge-currency"
                  label={t("Currency")}
                  value={form.currency}
                  onChange={(v) => setField('currency', v)}
                  options={CHARGE_CURRENCIES.map((c) => ({ value: c, label: c }))}
                  disabled={loading}
                />
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
                <InputField
                  id="charge-amount"
                  label={t("Amount deducted")}
                  value={form.charged_amount}
                  onChange={(v) => setField('charged_amount', v)}
                  placeholder={t("e.g. 0.50")}
                  disabled={loading}
                  inputMode="decimal"
                />
                <InputField
                  id="charge-usage-qty"
                  label={t("Usage quantity")}
                  value={form.usage_quantity}
                  onChange={(v) => setField('usage_quantity', v)}
                  placeholder={t("e.g. 20")}
                  disabled={loading}
                  inputMode="decimal"
                />
                <InputField
                  id="charge-usage-unit"
                  label={t("Usage unit")}
                  value={form.usage_unit}
                  onChange={(v) => setField('usage_unit', v)}
                  placeholder={t("e.g. MB, minute")}
                  disabled={loading}
                />
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
                <InputField
                  id="charge-transaction"
                  label={t("Transaction value")}
                  value={form.transaction_amount}
                  onChange={(v) => setField('transaction_amount', v)}
                  placeholder={t("e.g. 25.00")}
                  disabled={loading}
                  inputMode="decimal"
                />
                <InputField
                  id="charge-transaction-type"
                  label={t("Transaction type")}
                  value={form.transaction_type}
                  onChange={(v) => setField('transaction_type', v)}
                  placeholder={t("e.g. wallet_to_wallet")}
                  disabled={loading}
                />
                <InputField
                  id="charge-transaction-date"
                  label={t("Date")}
                  value={form.transaction_date}
                  onChange={(v) => setField('transaction_date', v)}
                  placeholder={t("YYYY-MM-DD")}
                  disabled={loading}
                />
              </div>
            </div>
          )}

          {/* Actions */}
          <div className="flex gap-3">
            <button
              onClick={handleExplain}
              disabled={loading}
              className="flex-1 flex items-center justify-center gap-2 bg-teal text-navy font-bold px-5 py-3 rounded-xl text-sm hover:bg-teal/90 transition-colors disabled:opacity-40 disabled:cursor-not-allowed focus-visible:outline-2 focus-visible:outline-teal"
              aria-busy={loading}
            >
              {loading ? (
                <>
                  <Loader2 className="w-4 h-4 animate-spin" aria-hidden="true" />
                  <span>{t("Explaining…")}</span>
                </>
              ) : (
                <>
                  <Wand2 className="w-4 h-4" aria-hidden="true" />
                  <span>{t("Explain this charge")}</span>
                </>
              )}
            </button>
            {(message || result) && (
              <button
                onClick={handleClear}
                className="flex items-center gap-1.5 px-4 py-3 rounded-xl border border-white/15 text-white/60 hover:text-white hover:border-white/30 transition-colors text-sm"
                aria-label={t("Clear and start over")}
              >
                <RotateCcw className="w-4 h-4" aria-hidden="true" />
                <span className="hidden sm:inline">{t("Clear")}</span>
              </button>
            )}
          </div>
        </div>

        {/* Loading */}
        {loading && (
          <div role="status" aria-live="polite" className="flex flex-col items-center gap-4 py-10 text-white/50">
            <div className="relative">
              <Receipt className="w-10 h-10 text-teal/30" aria-hidden="true" />
              <Loader2 className="w-5 h-5 text-teal animate-spin absolute -right-1 -bottom-1" aria-hidden="true" />
            </div>
            <div className="text-center space-y-1">
              <p className="text-white/80 font-semibold">{t("Working out the charge…")}</p>
              <p className="text-sm">{t("Extraction and exact-decimal calculation")}</p>
            </div>
            <div className="flex items-center gap-2 text-xs bg-white/5 border border-white/10 rounded-full px-4 py-2">
              <Clock className="w-3.5 h-3.5" aria-hidden="true" />
              <span>
                {t(mode === 'message' ? 'Reading the notification' : 'Applying the tariff')}
              </span>
            </div>
          </div>
        )}

        {/* Error */}
        {error && !loading && (
          <div
            role="alert"
            className={`flex gap-3 rounded-xl p-4 ${
              isRateLimit
                ? 'bg-amber/8 border border-amber/30'
                : 'bg-danger/8 border border-danger/30'
            }`}
          >
            {isRateLimit ? (
              <Clock className="w-5 h-5 text-amber flex-shrink-0 mt-0.5" aria-hidden="true" />
            ) : (
              <WifiOff className="w-5 h-5 text-danger flex-shrink-0 mt-0.5" aria-hidden="true" />
            )}
            <div>
              <p className={`font-semibold text-sm ${t(isRateLimit ? 'text-amber' : 'text-danger')}`}>
                {t(isRateLimit ? 'Rate limit reached' : 'Could not explain the charge')}
              </p>
              <p className={`text-sm mt-0.5 ${t(isRateLimit ? 'text-amber/70' : 'text-danger/70')}`}>
                {displayError(language, error)}
              </p>
              {!isRateLimit && (
                <button
                  onClick={handleExplain}
                  className="mt-2 text-danger text-xs underline underline-offset-2 hover:no-underline"
                >{t("Try again")} </button>
              )}
            </div>
          </div>
        )}

        {/* Result */}
        {result && !loading && (
          <div ref={resultRef} className="space-y-4">
            <h2 className="text-sm font-semibold text-white/50 uppercase tracking-wide flex items-center gap-2">
              <AlertCircle className="w-4 h-4" aria-hidden="true" />{t("Explanation Result")} </h2>
            <ChargeResultCard result={result} />
            {result.extracted_input && (
              <div className="bg-white/3 border border-white/10 rounded-xl p-4">
                <p className="text-sm font-semibold text-white/70 mb-2">{t("Review the extracted details")} </p>
                <p className="text-xs text-white/50 mb-3">{t("The AI read these from your message. Something looks wrong? Correct it in manual input mode and explain again.")} </p>
                <button
                  onClick={() => prefillManualFrom(result.extracted_input)}
                  className="text-teal text-xs font-semibold underline underline-offset-2 hover:no-underline"
                >{t("Review and correct in manual input mode →")} </button>
              </div>
            )}
          </div>
        )}

        {/* Financial safety disclaimer */}
        <div className="bg-white/3 border border-white/10 rounded-xl p-4 space-y-2">
          <h3 className="text-xs font-semibold text-white/60 uppercase tracking-wide">{t("Important")} </h3>
          <p className="text-xs text-white/45 leading-relaxed">{t("Explanations are a consumer aid, not financial or legal advice. VERIFIED_CHARGE means the deduction matches the applicable tariff under the details you supplied — it does not prove the operator's entire billing transaction was correct. Tariffs marked SYNTHETIC_DEMO are demonstration values, not official operator rates. TrustLine never converts between currencies and never estimates a charge when information is missing.")} </p>
        </div>
      </div>
    </div>
  )
}

function ModeTab({
  active,
  onClick,
  icon,
  label,
}: {
  active: boolean
  onClick: () => void
  icon: React.ReactNode
  label: string
}) {
  return (
    <button
      role="tab"
      aria-selected={active}
      onClick={onClick}
      className={`flex-1 flex items-center justify-center gap-2 px-3 py-2 rounded-lg text-xs font-semibold transition-colors ${
        active
          ? 'bg-teal text-navy'
          : 'text-white/60 hover:text-white hover:bg-white/8'
      }`}
    >
      {icon}
      {label}
    </button>
  )
}

function SelectField({
  id,
  label,
  value,
  onChange,
  options,
  disabled,
}: {
  id: string
  label: string
  value: string
  onChange: (v: string) => void
  options: { value: string; label: string }[]
  disabled?: boolean
}) {
  return (
    <div>
      <label htmlFor={id} className="text-xs text-white/50 font-medium mb-1 block">
        {label}
      </label>
      <select
        id={id}
        value={value}
        onChange={(e) => onChange(e.target.value)}
        disabled={disabled}
        className="w-full bg-white/8 border border-white/15 rounded-lg px-3 py-2.5 text-sm text-white focus:outline-none focus:border-teal/50 disabled:opacity-50 appearance-none cursor-pointer"
      >
        {options.map((o) => (
          <option key={o.value} value={o.value} className="bg-navy">
            {o.label}
          </option>
        ))}
      </select>
    </div>
  )
}

function InputField({
  id,
  label,
  value,
  onChange,
  placeholder,
  disabled,
  inputMode,
}: {
  id: string
  label: string
  value: string
  onChange: (v: string) => void
  placeholder: string
  disabled?: boolean
  inputMode?: 'decimal' | 'text'
}) {
  return (
    <div>
      <label htmlFor={id} className="text-xs text-white/50 font-medium mb-1 block">
        {label}
      </label>
      <input
        id={id}
        type="text"
        inputMode={inputMode}
        value={value}
        onChange={(e) => onChange(e.target.value)}
        placeholder={placeholder}
        disabled={disabled}
        className="w-full bg-white/5 border border-white/15 rounded-lg px-3 py-2.5 text-sm text-white placeholder-white/30 focus:outline-none focus:border-teal/50 disabled:opacity-50"
        autoComplete="off"
      />
    </div>
  )
}
