import { displayError, languageOptions, useLocale } from '../i18n'
import { useState, useRef } from 'react'
import {
  Shield,
  Search,
  RotateCcw,
  ChevronDown,
  Loader2,
  WifiOff,
  AlertCircle,
  Clock,
} from 'lucide-react'
import { analyzeMessage } from '../api/scamAnalyzer'
import { VerdictCard } from './VerdictCard'
import { MessageHighlights } from './MessageHighlights'
import { ScreenshotUpload } from './ScreenshotUpload'
import { SAMPLE_MESSAGES } from '../data/sampleMessages'
import type { ScamAnalyzeResponse, Language } from '../types/api'

const MAX_LENGTH = 2000


export function ScamChecker() {
  const { t, language, setLanguage } = useLocale()
  const [message, setMessage] = useState('')
  const [mode, setMode] = useState<'text' | 'image'>('text')
  const [hasTranscript, setHasTranscript] = useState(false)
  const textDraft = useRef('')
  const [loading, setLoading] = useState(false)
  const [resultLanguage, setResultLanguage] = useState<Language>(language)
  const [result, setResult] = useState<ScamAnalyzeResponse | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [showSamples, setShowSamples] = useState(false)
  const abortRef = useRef<AbortController | null>(null)
  const resultRef = useRef<HTMLDivElement>(null)

  async function handleAnalyze() {
    if (!message.trim() || message.length > MAX_LENGTH || loading || (mode === 'image' && !hasTranscript)) return

    // Abort any in-flight request
    abortRef.current?.abort()
    const controller = new AbortController()
    abortRef.current = controller

    setLoading(true)
    setResult(null)
    setError(null)

    try {
      const response = await analyzeMessage(
        { message: message.trim(), language },
        controller.signal,
      )
      if (controller.signal.aborted) return
      setResultLanguage(language)
      setResult(response)
      // Scroll to result
      setTimeout(() => resultRef.current?.scrollIntoView({ behavior: 'smooth', block: 'start' }), 100)
    } catch (err) {
      if (!controller.signal.aborted && err instanceof Error && err.name !== 'AbortError') {
        setError(err.message)
      }
    } finally {
      if (!controller.signal.aborted) setLoading(false)
    }
  }

  function handleClear() {
    abortRef.current?.abort()
    setMessage('')
    setResult(null)
    setError(null)
    setLoading(false)
  }

  function handleSampleSelect(msg: string) {
    setMessage(msg)
    setResult(null)
    setError(null)
    setShowSamples(false)
  }

  const remaining = MAX_LENGTH - message.length
  const reviewVisible = mode === 'text' || hasTranscript
  const canSubmit = reviewVisible && message.trim().length > 0 && message.length <= MAX_LENGTH && !loading

  function changeMode(next: typeof mode) {
    if (next === mode) return
    if (mode === 'text') textDraft.current = message
    handleClear()
    setHasTranscript(false)
    setShowSamples(false)
    setMode(next)
    if (next === 'text') setMessage(textDraft.current)
  }

  function reviewText(text: string) {
    setMessage(text)
    setHasTranscript(Boolean(text))
    setResult(null)
    setError(null)
  }

  return (
    <div className="min-h-screen pt-24 pb-16 px-4">
      <div className="max-w-2xl mx-auto space-y-6">
        {/* Page header */}
        <div className="text-center space-y-4">
          <div className="inline-flex items-center gap-2 bg-teal/10 border border-teal/20 rounded-full px-4 py-2">
            <Shield className="w-4 h-4 text-teal" aria-hidden="true" />
            <span className="text-teal text-sm font-medium">{t("Scam Checker")}</span>
          </div>
          <h1 className="text-3xl sm:text-4xl font-bold">{t("Check a suspicious message")} </h1>
          <p className="text-white/60 text-sm sm:text-base leading-relaxed max-w-lg mx-auto">{t("Paste a message or extract its text from a screenshot. Review the wording before checking it for scam indicators.")} </p>
        </div>

        {/* Input card */}
        <div className="bg-white/4 border border-white/12 rounded-2xl p-5 space-y-4">
          <div role="tablist" aria-label={t("Message input method")} className="flex gap-1 rounded-xl bg-navy p-1">
            {(['text', 'image'] as const).map(tab => <button key={tab} role="tab"
              id={`tab-${tab}`} aria-selected={mode === tab} aria-controls="message-panel"
              tabIndex={mode === tab ? 0 : -1} onClick={() => changeMode(tab)}
              onKeyDown={e => {
                if (['ArrowLeft', 'ArrowRight', 'Home', 'End'].includes(e.key)) {
                  e.preventDefault()
                  const next = e.key === 'Home' ? 'text' : e.key === 'End' ? 'image' : tab === 'text' ? 'image' : 'text'
                  changeMode(next)
                  document.getElementById(`tab-${next}`)?.focus()
                }
              }}
              className={`flex-1 rounded-lg px-2 py-2 text-sm font-semibold ${mode === tab ? 'bg-teal/15 text-teal' : 'text-white/60'}`}>
              {t(tab === 'text' ? 'Paste Text' : 'Upload Screenshot')}
            </button>)}
          </div>
          <div role="tabpanel" id="message-panel" aria-labelledby={`tab-${mode}`} className="space-y-4">
          {mode === 'image' && <fieldset disabled={loading}><ScreenshotUpload onText={reviewText} /></fieldset>}
          {reviewVisible && <>
          {/* Language + sample selector row */}
          <div className="flex flex-col sm:flex-row gap-3">
            {/* Language selector */}
            <div className="flex-1">
              <label htmlFor="language-select" className="text-xs text-white/50 font-medium mb-1 block">{t("Response language")} </label>
              <select
                id="language-select"
                value={language}
                onChange={(e) => setLanguage(e.target.value as Language)}
                disabled={loading}
                className="w-full bg-white/8 border border-white/15 rounded-lg px-3 py-2.5 text-sm text-white focus:outline-none focus:border-teal/50 disabled:opacity-50 appearance-none cursor-pointer"
                aria-label={t("Select response language")}
              >
                {languageOptions.map((l) => (
                  <option key={l.value} value={l.value} className="bg-navy">
                    {t(l.label)}
                  </option>
                ))}
              </select>
            </div>

            {/* Sample messages */}
            {mode === 'text' && <div className="flex-1">
              <label className="text-xs text-white/50 font-medium mb-1 block">{t("Try a sample")} </label>
              <div className="relative">
                <button
                  onClick={() => setShowSamples(!showSamples)}
                  disabled={loading}
                  className="w-full flex items-center justify-between bg-white/8 border border-white/15 rounded-lg px-3 py-2.5 text-sm text-white/70 hover:text-white hover:border-white/25 transition-colors disabled:opacity-50"
                  aria-expanded={showSamples}
                  aria-haspopup="listbox"
                >
                  <span>{t("Load a sample…")}</span>
                  <ChevronDown className={`w-4 h-4 transition-transform ${showSamples ? 'rotate-180' : ''}`} aria-hidden="true" />
                </button>
                {showSamples && (
                  <div
                    className="absolute top-full left-0 right-0 mt-1 bg-[#0d2538] border border-white/15 rounded-xl overflow-hidden z-20 shadow-xl"
                    role="listbox"
                    aria-label={t("Sample messages")}
                  >
                    {SAMPLE_MESSAGES.map((s) => (
                      <button
                        key={s.id}
                        role="option"
                        aria-selected={false}
                        onClick={() => handleSampleSelect(s.message)}
                        className="w-full text-left px-4 py-3 text-sm hover:bg-white/8 transition-colors border-b border-white/5 last:border-0"
                      >
                        <span className="text-white font-medium block">{t(s.label)}</span>
                        <span className="text-white/40 text-xs">{s.language.toUpperCase()} {t("· Expected:")} {t(s.expectedVerdict.replaceAll('_', ' '))}</span>
                      </button>
                    ))}
                  </div>
                )}
              </div>
            </div>}
          </div>

          {/* Textarea */}
          <div>
            <label htmlFor="message-input" className="text-xs text-white/50 font-medium mb-1 block">
              {t(mode === 'image' ? 'Review and correct extracted message' : 'Message to check')}
            </label>
            <textarea
              id="message-input"
              value={message}
              onChange={(e) => { setMessage(e.target.value); setResult(null); setError(null) }}
              disabled={loading}
              maxLength={MAX_LENGTH}
              rows={6}
              placeholder={t("Paste the suspicious SMS or mobile-money message here…")}
              className="w-full bg-white/5 border border-white/15 rounded-xl px-4 py-3 text-sm text-white placeholder-white/30 resize-none focus:outline-none focus:border-teal/50 disabled:opacity-50 leading-relaxed"
              aria-describedby="char-count privacy-note"
              spellCheck={false}
            />
            <div className="flex justify-between items-center mt-1.5">
              <span id="privacy-note" className="text-xs text-white/35">{t("Remove sensitive details. Text redaction can miss personal information.")} </span>
              <span
                id="char-count"
                className={`text-xs font-mono ${remaining < 100 ? 'text-amber' : 'text-white/35'}`}
                aria-live="polite"
                aria-label={t("{count} characters remaining", { count: remaining })}
              >
                {remaining < 0 ? t("Shorten by {count} characters", { count: -remaining }) : t("{count} left", { count: remaining.toLocaleString() })}
              </span>
            </div>
          </div>

          {/* Action buttons */}
          <div className="flex gap-3">
            <button
              onClick={handleAnalyze}
              disabled={!canSubmit}
              className="flex-1 flex items-center justify-center gap-2 bg-teal text-navy font-bold px-5 py-3 rounded-xl text-sm hover:bg-teal/90 transition-colors disabled:opacity-40 disabled:cursor-not-allowed focus-visible:outline-2 focus-visible:outline-teal"
              aria-busy={loading}
            >
              {loading ? (
                <>
                  <Loader2 className="w-4 h-4 animate-spin" aria-hidden="true" />
                  <span>{t("Analysing…")}</span>
                </>
              ) : (
                <>
                  <Search className="w-4 h-4" aria-hidden="true" />
                  <span>{t("Analyse Message")}</span>
                </>
              )}
            </button>

            {(message || result) && (
              <button
                onClick={handleClear}
                className="flex items-center gap-1.5 px-4 py-3 rounded-xl border border-white/15 text-white/60 hover:text-white hover:border-white/30 transition-colors text-sm"
                aria-label={t("Clear and start a new analysis")}
              >
                <RotateCcw className="w-4 h-4" aria-hidden="true" />
                <span className="hidden sm:inline">{t("Clear")}</span>
              </button>
            )}
          </div>
          </>}
          </div>
        </div>

        {/* Loading state */}
        {loading && (
          <div
            role="status"
            aria-live="polite"
            className="flex flex-col items-center gap-4 py-12 text-white/50"
          >
            <div className="relative">
              <Shield className="w-12 h-12 text-teal/30" aria-hidden="true" />
              <Loader2 className="w-5 h-5 text-teal animate-spin absolute -right-1 -bottom-1" aria-hidden="true" />
            </div>
            <div className="text-center space-y-1">
              <p className="text-white/80 font-semibold">{t("Analysing message…")}</p>
              <p className="text-sm text-white/50">{t("Usually takes 5–15 seconds")}</p>
            </div>
            <div className="flex items-center gap-2 text-xs bg-white/5 border border-white/10 rounded-full px-4 py-2">
              <Clock className="w-3.5 h-3.5" aria-hidden="true" />
              <span>{t("Connecting to CAIMEx AI engine")}</span>
            </div>
          </div>
        )}

        {/* Error state */}
        {error && !loading && (
          <div
            role="alert"
            className={`flex gap-3 rounded-xl p-4 ${
              error.includes('too many requests')
                ? 'bg-amber/8 border border-amber/30'
                : 'bg-danger/8 border border-danger/30'
            }`}
          >
            {error.includes('too many requests') ? (
              <Clock className="w-5 h-5 text-amber flex-shrink-0 mt-0.5" aria-hidden="true" />
            ) : (
              <WifiOff className="w-5 h-5 text-danger flex-shrink-0 mt-0.5" aria-hidden="true" />
            )}
            <div>
              <p
                className={`font-semibold text-sm ${
                  error.includes('too many requests') ? 'text-amber' : 'text-danger'
                }`}
              >
                {t(error.includes('too many requests') ? 'Rate limit reached' : 'Analysis failed')}
              </p>
              <p
                className={`text-sm mt-0.5 ${
                  error.includes('too many requests') ? 'text-amber/70' : 'text-danger/70'
                }`}
              >
                {displayError(language, error)}
              </p>
              {!error.includes('too many requests') && (
                <button
                  onClick={handleAnalyze}
                  className="mt-2 text-danger text-xs underline underline-offset-2 hover:no-underline"
                >{t("Try again")} </button>
              )}
            </div>
          </div>
        )}

        {/* Result */}
        {result && resultLanguage === language && !loading && (
          <div ref={resultRef} className="space-y-4">
            <div className="flex items-center justify-between">
              <h2 className="text-sm font-semibold text-white/50 uppercase tracking-wide flex items-center gap-2">
                <AlertCircle className="w-4 h-4" aria-hidden="true" />{t("Analysis Result")} </h2>
            </div>
            {(result.verdict === 'SCAM' || result.verdict === 'LIKELY_SCAM') && (
              <MessageHighlights message={message.trim()} />
            )}
            <VerdictCard result={result} />
          </div>
        )}
      </div>
    </div>
  )
}
