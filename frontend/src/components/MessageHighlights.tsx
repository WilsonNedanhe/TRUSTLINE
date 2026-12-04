import { useLocale } from '../i18n'
import { Fragment } from 'react'
import { AlertTriangle } from 'lucide-react'

/**
 * Curated suspicious-phrase patterns for message highlighting.
 *
 * These are matched against the user's own pasted text, client-side only.
 * Matching is whole-word and case-insensitive. Only phrases that actually
 * appear are highlighted — nothing is fabricated.
 */
const SUSPICIOUS_PATTERNS: RegExp[] = [
  /\b(?:tumira (?:mari|pin)|thumela (?:imali|i-?pin)|izvozvi|khathesi|mubayiro|umvuzo)\b/gi,
  /\bpin\b/gi,
  /\botp\b/gi,
  /\bone[-\s]?time\s+(password|code|pin)\b/gi,
  /\bpasscode\b/gi,
  /\bpassword\b/gi,
  /\burgent(ly)?\b/gi,
  /\bimmediately\b/gi,
  /\bexpire[sd]?\b/gi,
  /\bsuspend(ed|ing)?\b/gi,
  /\bdeactivat(e|ed|ion)\b/gi,
  /\bclick\s+(the\s+)?link\b/gi,
  /\bfollow(ing)?\s+link\b/gi,
  /\bverify\s+your\s+account\b/gi,
  /\bconfirm\s+your\s+(account|details|identity)\b/gi,
  /\bsend\s+(money|\$)\b/gi,
  /\byou(r)?\s+(have\s+)?won\b/gi,
  /\bprize\b/gi,
  /\bclaim\s+your\b/gi,
  /\bagent\s+will\s+call\b/gi,
  /\bdo\s+not\s+(ignore|share\s+with\s+anyone)\b/gi,
  /\baccount\s+(will\s+be\s+)?(blocked|closed)\b/gi,
  /\bfinal\s+warning\b/gi,
]

/**
 * Combines all suspicious patterns into a single regex with a capture group.
 */
const COMBINED = new RegExp(
  `(${SUSPICIOUS_PATTERNS.map((p) => p.source).join('|')})`,
  'gi',
)

interface Segment {
  text: string
  suspicious: boolean
}

function segmentMessage(message: string): Segment[] {
  const segments: Segment[] = []
  let lastIndex = 0
  // Reset lastIndex state across calls
  COMBINED.lastIndex = 0
  let match: RegExpExecArray | null
  while ((match = COMBINED.exec(message)) !== null) {
    if (match.index > lastIndex) {
      segments.push({ text: message.slice(lastIndex, match.index), suspicious: false })
    }
    segments.push({ text: match[0], suspicious: true })
    lastIndex = match.index + match[0].length
    // Guard against zero-length matches
    if (match[0].length === 0) COMBINED.lastIndex++
  }
  if (lastIndex < message.length) {
    segments.push({ text: message.slice(lastIndex), suspicious: false })
  }
  return segments
}

interface MessageHighlightsProps {
  message: string
}

/**
 * Renders the user's message with matched suspicious phrases highlighted.
 * The text is rendered as plain React text nodes — never as HTML — so
 * scammer-supplied markup can never execute.
 */
export function MessageHighlights({ message }: MessageHighlightsProps) {
  const { t } = useLocale()
  const segments = segmentMessage(message)
  const hasSuspicious = segments.some((s) => s.suspicious)

  if (!hasSuspicious) return null

  return (
    <div className="bg-white/3 border border-white/10 rounded-xl p-4 space-y-3">
      <div className="flex items-center gap-2 text-sm font-semibold text-white/70">
        <AlertTriangle className="w-4 h-4 text-amber" aria-hidden="true" />{t("Suspicious phrases found in your message")} </div>
      <p
        className="text-sm leading-relaxed break-words whitespace-pre-wrap"
        aria-label={t("Your message with suspicious phrases highlighted")}
      >
        {segments.map((seg, i) =>
          seg.suspicious ? (
            <mark
              key={i}
              className="bg-amber/25 text-amber border-b border-amber/40 rounded-sm px-0.5"
            >
              {seg.text}
            </mark>
          ) : (
            <Fragment key={i}>{seg.text}</Fragment>
          ),
        )}
      </p>
      <p className="text-xs text-white/40">{t("Highlighting is a visual aid based on known fraud language patterns. Absence of highlights does not mean a message is safe.")} </p>
    </div>
  )
}
