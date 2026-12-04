export const MAX_SCREENSHOT_BYTES = 5 * 1024 * 1024
const invalid = 'Choose a readable PNG, JPEG or WebP image.'

// Inspect dimensions before asking the mobile browser to allocate decoded pixels.
export async function validateScreenshot(file: File): Promise<void> {
  if (!file.size || file.size > MAX_SCREENSHOT_BYTES) throw new Error('Choose a non-empty image up to 5 MB.')
  const bytes = new Uint8Array(await file.arrayBuffer())
  const view = new DataView(bytes.buffer)
  const tag = (offset: number, length: number) => String.fromCharCode(...bytes.subarray(offset, offset + length))
  let width = 0, height = 0, mime = ''
  if (bytes.length >= 33 && tag(0, 8) === '\x89PNG\r\n\x1a\n' && tag(12, 4) === 'IHDR') {
    mime = 'image/png'
    width = view.getUint32(16)
    height = view.getUint32(20)
  } else if (bytes.length >= 25 && tag(0, 4) === 'RIFF' && tag(8, 4) === 'WEBP') {
    mime = 'image/webp'
    switch (tag(12, 4)) {
      case 'VP8X':
        if (bytes.length < 30) break
        width = 1 + (view.getUint32(24, true) & 0xffffff)
        height = 1 + bytes[27] + (bytes[28] << 8) + (bytes[29] << 16)
        break
      case 'VP8 ':
        if (bytes.length < 30) break
        width = view.getUint16(26, true) & 0x3fff
        height = view.getUint16(28, true) & 0x3fff
        break
      case 'VP8L': {
        const bits = view.getUint32(21, true)
        width = 1 + (bits & 0x3fff)
        height = 1 + ((bits >>> 14) & 0x3fff)
        break
      }
    }
  } else if (bytes[0] === 255 && bytes[1] === 216) {
    mime = 'image/jpeg'
    let i = 2
    while (i < bytes.length && bytes[i] === 255) {
      while (bytes[i] === 255) i++
      const marker = bytes[i++]
      if (i + 2 > bytes.length || marker === 0xda || marker === 0xd9) break
      const length = view.getUint16(i)
      if (length < 2 || i + length > bytes.length) break
      if ([0xc0,0xc1,0xc2,0xc3,0xc5,0xc6,0xc7,0xc9,0xca,0xcb,0xcd,0xce,0xcf].includes(marker) && length >= 8) {
        height = view.getUint16(i + 3)
        width = view.getUint16(i + 5)
        break
      }
      i += length
    }
  }
  if (!width || !height || (file.type && file.type !== mime)) throw new Error(invalid)
  if (Math.max(width, height) > 8192 || width * height > 12_000_000)
    throw new Error('Choose an image within 8192 pixels per side and 12 megapixels.')
}
