import { displayError, useLocale } from '../i18n'
import { useEffect, useRef, useState } from 'react'
import { ImagePlus, Loader2 } from 'lucide-react'
import { extractImage, screenshotAvailable } from '../api/screenshot'
import { MAX_SCREENSHOT_BYTES, validateScreenshot } from '../api/screenshotFile'

const margins = { top: 0, bottom: 0, left: 0, right: 0 }
type Side = keyof typeof margins
const opposite = { top: 'bottom', bottom: 'top', left: 'right', right: 'left' } as const

export function ScreenshotUpload({ onText }: { onText: (text: string) => void }) {
  const { t, language } = useLocale()
  const [image, setImage] = useState<HTMLImageElement | null>(null)
  const [crop, setCrop] = useState(margins)
  const [available, setAvailable] = useState<boolean | null>(null)
  const [notice, setNotice] = useState('')
  const [busy, setBusy] = useState(false)
  const [reading, setReading] = useState(false)
  const canvas = useRef<HTMLCanvasElement>(null)
  const generation = useRef(0)
  const active = useRef<AbortController | null>(null)
  const fileInput = useRef<HTMLInputElement>(null)

  useEffect(() => {
    const controller = new AbortController()
    const timeout = setTimeout(() => { controller.abort(); setAvailable(false) }, 8000)
    screenshotAvailable(controller.signal)
      .then(value => { if (!controller.signal.aborted) setAvailable(value) })
      .catch(() => { if (!controller.signal.aborted) setAvailable(false) })
      .finally(() => clearTimeout(timeout))
    return () => {
      controller.abort()
      clearTimeout(timeout)
      active.current?.abort()
      generation.current = -1
    }
  }, [])

  useEffect(() => {
    const preview = canvas.current
    if (!preview || !image) return
    const width = image.naturalWidth, height = image.naturalHeight
    const left = Math.floor(width * crop.left / 100), top = Math.floor(height * crop.top / 100)
    const w = Math.max(1, width - left - Math.ceil(width * crop.right / 100))
    const h = Math.max(1, height - top - Math.ceil(height * crop.bottom / 100))
    const scale = Math.min(1, 2048 / Math.max(w, h))
    preview.width = Math.max(1, Math.round(w * scale))
    preview.height = Math.max(1, Math.round(h * scale))
    const ctx = preview.getContext('2d')
    if (!ctx) { setNotice('This browser cannot prepare a screenshot. Use Paste Text.'); return }
    ctx.fillStyle = 'white'
    ctx.fillRect(0, 0, preview.width, preview.height)
    ctx.drawImage(image, left, top, w, h, 0, 0, preview.width, preview.height)
  }, [image, crop])

  function remove() {
    generation.current++
    active.current?.abort()
    setReading(false)
    setBusy(false)
    setImage(null)
    setCrop(margins)
    setNotice('')
    onText('')
    if (fileInput.current) fileInput.current.value = ''
  }

  async function select(file?: File) {
    remove()
    if (!file) return
    const current = generation.current
    setReading(true)
    let url: string | undefined
    try {
      await validateScreenshot(file)
      if (generation.current !== current) return
      url = URL.createObjectURL(file)
      const img = new Image()
      img.src = url
      await img.decode()
      if (img.naturalWidth * img.naturalHeight > 12_000_000 || Math.max(img.naturalWidth, img.naturalHeight) > 8192)
        throw new Error('Choose a smaller image.')
      if (generation.current === current) setImage(img)
    } catch (err) {
      if (generation.current === current) setNotice(err instanceof Error && err.message.startsWith('Choose ')
        ? err.message : 'This image could not be opened. Choose a readable PNG, JPEG or WebP.')
    } finally {
      if (url) URL.revokeObjectURL(url)
      if (generation.current === current) setReading(false)
    }
  }

  async function extract() {
    const preview = canvas.current
    if (!preview || !available || busy || !preview.getContext('2d')) return
    const current = generation.current
    const controller = new AbortController()
    active.current = controller
    const timeout = setTimeout(() => controller.abort(), 65_000)
    setBusy(true)
    onText('')
    setNotice('')
    try {
      const blob = await new Promise<Blob | null>(resolve => preview.toBlob(resolve, 'image/jpeg', 0.88))
      if (controller.signal.aborted) throw new Error()
      if (!blob || blob.size > MAX_SCREENSHOT_BYTES) throw new Error('Crop the image further and try again.')
      const result = await extractImage(blob, controller.signal)
      if (generation.current !== current || controller.signal.aborted) return
      if (result.extraction_status === 'SUCCESS' || result.extraction_status === 'PARTIAL')
        onText(result.extracted_text)
      setNotice(result.warnings.join(' ') || 'Review the text below and correct any mistakes before analysis.')
    } catch (err) {
      if (generation.current === current)
        setNotice(controller.signal.aborted ? 'Extraction timed out. Try again or use Paste Text.'
          : err instanceof Error ? err.message : 'Could not extract the message. Use Paste Text.')
    } finally {
      clearTimeout(timeout)
      if (generation.current === current) setBusy(false)
    }
  }

  return <section aria-label={t("Upload screenshot")} className="space-y-4">
    <p className="text-sm text-white/75">{t("Crop out phone numbers, account details, PINs, OTPs and other personal information. Selecting a file previews it on this device. Extract Message sends the visible crop to TrustLine and CAIMEx.")}</p>
    {available === false && <p role="status" className="text-sm text-amber">{t("Screenshot extraction is currently unavailable. You can still use Paste Text.")}</p>}
    <label onDragOver={e => e.preventDefault()} onDrop={e => {
      e.preventDefault()
      if (!fileInput.current?.matches(':disabled')) void select(e.dataTransfer.files[0])
    }} className="block rounded-xl border border-dashed border-teal/50 p-4 space-y-2">
      <span className="flex items-center gap-2 text-teal"><ImagePlus size={18} /> {t("Choose or drop a screenshot")}</span>
      <span className="block text-xs text-white/60">{t("PNG, JPEG or WebP · up to 5 MB")}</span>
      <input type="file" aria-label={t("Choose screenshot")} accept="image/png,image/jpeg,image/webp" ref={fileInput}
        onChange={e => void select(e.target.files?.[0])} className="block w-full text-sm" />
    </label>
    {reading && <p role="status">{t("Preparing local preview…")}</p>}
    {image && <>
      <canvas ref={canvas} role="img" aria-label={t("Screenshot crop to send")} className="block max-w-full max-h-96 mx-auto rounded" />
      <fieldset disabled={busy} className="grid grid-cols-2 gap-3">
        <legend className="mb-2 text-sm">{t("Crop edges")}</legend>
        {(Object.keys(margins) as Side[]).map(side => <label key={side} className="text-xs text-white/70 capitalize">
          {t(side)} · {crop[side]}%
          <input type="range" aria-label={t("Crop {side}", { side: t(side) })} min={0} max={99 - crop[opposite[side]]} value={crop[side]}
            onChange={e => { setCrop({ ...crop, [side]: Number(e.target.value) }); onText(''); setNotice('') }}
            className="block w-full accent-teal" />
        </label>)}
      </fieldset>
      <div className="flex gap-4 items-center">
        <button onClick={extract} disabled={!available || busy} aria-busy={busy}
          className="flex items-center gap-2 rounded-lg bg-teal text-navy px-4 py-2 font-semibold disabled:opacity-40">
          {busy && <Loader2 className="animate-spin" size={16} />}{t(busy ? 'Extracting…' : 'Extract Message')}
        </button>
        <button onClick={remove} className="text-sm underline">{t("Remove Image")}</button>
      </div>
    </>}
    {notice && <p role="status" className="text-sm text-white/80">{displayError(language, notice)}</p>}
  </section>
}
