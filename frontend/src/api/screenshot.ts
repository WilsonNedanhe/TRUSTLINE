type Extraction = {
  extracted_text: string
  extraction_status: 'SUCCESS' | 'PARTIAL' | 'UNREADABLE' | 'SERVICE_UNAVAILABLE'
  warnings: string[]
}

export async function screenshotAvailable(signal: AbortSignal): Promise<boolean> {
  const response = await fetch('/api/v1/scam/screenshot-availability', { signal, cache: 'no-store' })
  return response.ok && (await response.json()).enabled === true
}

export async function extractImage(image: Blob, signal: AbortSignal): Promise<Extraction> {
  const response = await fetch('/api/v1/scam/extract-image', {
    method: 'POST', headers: { 'Content-Type': image.type }, body: image, signal, cache: 'no-store',
  })
  if (response.status === 429) throw new Error('Too many requests. Wait a minute before trying again.')
  if (!response.ok) throw new Error('Extraction failed. Try a clearer image or use Paste Text.')
  return response.json()
}
