import { beforeEach, afterEach, describe, it, expect, vi } from 'vitest'
import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { ScamChecker } from '../components/ScamChecker'
import { extractImage, screenshotAvailable } from '../api/screenshot'
import { analyzeMessage } from '../api/scamAnalyzer'
import { SCAM_RESPONSE } from './fixtures'

vi.mock('../api/screenshot')
vi.mock('../api/scamAnalyzer')

const jpeg = new Blob(['canvas export'], { type: 'image/jpeg' })
const drawImage = vi.fn()

function pngFile(width = 400, height = 200, type = 'image/png') {
  // The synthetic PNG header exercises the real validation path.
  // Image decoding and canvas rendering are browser APIs mocked in jsdom.
  const header = new Uint8Array(33)
  header.set([137,80,78,71,13,10,26,10,0,0,0,13,73,72,68,82])
  new DataView(header.buffer).setUint32(16, width)
  new DataView(header.buffer).setUint32(20, height)
  const file = new File([header], 'demo.png', { type })
  Object.defineProperty(file, 'arrayBuffer', { value: async () => header.buffer })
  return file
}

async function openUpload() {
  const user = userEvent.setup()
  render(<ScamChecker />)
  await user.click(screen.getByRole('tab', { name: /upload screenshot/i }))
  return user
}

describe('Screenshot review', () => {
  beforeEach(() => {
    vi.resetAllMocks()
    vi.mocked(screenshotAvailable).mockResolvedValue(true)
    vi.stubGlobal('Image', class {
      naturalWidth = 400
      naturalHeight = 200
      decode = async () => {}
    })
    URL.createObjectURL = vi.fn(() => 'blob:fixture')
    URL.revokeObjectURL = vi.fn()
    vi.spyOn(HTMLCanvasElement.prototype, 'getContext').mockImplementation(
      () => ({ fillRect: vi.fn(), drawImage }) as unknown as CanvasRenderingContext2D,
    )
    vi.spyOn(HTMLCanvasElement.prototype, 'toBlob').mockImplementation(cb => cb(jpeg))
  })
  afterEach(() => { vi.restoreAllMocks(); vi.unstubAllGlobals() })

  it.each([
    [pngFile(8193, 1), /8192/], [pngFile(4000, 4000), /megapixels/],
    [pngFile(400, 200, 'image/jpeg'), /PNG, JPEG or WebP/],
    [new File([new Uint8Array(5 * 1024 * 1024 + 1)], 'big.png', { type: 'image/png' }), /5 MB/],
    [new File([], 'empty.png', { type: 'image/png' }), /non-empty/],
  ])('rejects invalid files before preview or upload (%#)', async (file, warning) => {
    await openUpload()
    fireEvent.change(screen.getByLabelText('Choose screenshot'), { target: { files: [file] } })
    expect(await screen.findByText(warning, { selector: '[role="status"]' })).toBeInTheDocument()
    expect(URL.createObjectURL).not.toHaveBeenCalled()
    expect(extractImage).not.toHaveBeenCalled()
  })

  it('sends the visible crop, then analyzes only the corrected text and selected language', async () => {
    const user = await openUpload()
    fireEvent.drop(screen.getByText(/Choose or drop/), { dataTransfer: { files: [pngFile()] } })
    await screen.findByRole('img', { name: /crop to send/ })
    fireEvent.change(screen.getByRole('slider', { name: 'Crop top' }), { target: { value: '25' } })
    expect(drawImage.mock.lastCall?.slice(1)).toEqual([0, 50, 400, 150, 0, 0, 400, 150])
    expect(extractImage).not.toHaveBeenCalled()
    vi.mocked(extractImage).mockResolvedValue({ extraction_status: 'PARTIAL', extracted_text: 'Demo [unreadable]', warnings: ['Check the amount.'] })
    await user.click(screen.getByRole('button', { name: 'Extract Message' }))
    expect(extractImage).toHaveBeenCalledWith(jpeg, expect.any(AbortSignal))
    const box = await screen.findByRole('textbox', { name: /review and correct/i })
    expect(box).toHaveValue('Demo [unreadable]')
    expect(analyzeMessage).not.toHaveBeenCalled()
    await user.clear(box)
    await user.type(box, 'Demo amount: $3.')
    await user.selectOptions(screen.getByRole('combobox'), 'sn')
    vi.mocked(analyzeMessage).mockResolvedValue({ ...SCAM_RESPONSE, language: 'sn' })
    await user.click(screen.getByRole('button', { name: 'Ongorora mashoko' }))
    expect(analyzeMessage).toHaveBeenCalledWith({ message: 'Demo amount: $3.', language: 'sn' }, expect.any(AbortSignal))
    await screen.findByText('HUTSOTSI')
    await user.click(screen.getByRole('button', { name: 'Bvisa mufananidzo' }))
    expect(screen.queryByRole('textbox')).toBeNull()
    expect(screen.queryByText('HUTSOTSI')).toBeNull()
    expect(URL.revokeObjectURL).toHaveBeenCalled()
  })

  it.each(['UNREADABLE', 'SERVICE_UNAVAILABLE'] as const)('keeps %s out of classification', async status => {
    const user = await openUpload()
    await user.upload(screen.getByLabelText('Choose screenshot'), pngFile())
    vi.mocked(extractImage).mockResolvedValue({ extraction_status: status, extracted_text: '', warnings: ['Use Paste Text.'] })
    await user.click(await screen.findByRole('button', { name: 'Extract Message' }))
    await screen.findByText('Use Paste Text.')
    expect(screen.queryByRole('button', { name: 'Analyse Message' })).toBeNull()
    await user.click(screen.getByRole('tab', { name: 'Paste Text' }))
    expect(screen.getByRole('textbox')).toBeEnabled()
    expect(analyzeMessage).not.toHaveBeenCalled()
  })

  it('rejects stale extraction after removal', async () => {
    const user = await openUpload()
    await user.upload(screen.getByLabelText('Choose screenshot'), pngFile())
    let complete!: (result: Awaited<ReturnType<typeof extractImage>>) => void
    vi.mocked(extractImage).mockReturnValue(new Promise(resolve => { complete = resolve }))
    await user.click(await screen.findByRole('button', { name: 'Extract Message' }))
    await screen.findByRole('button', { name: 'Extracting…' })
    await user.click(screen.getByRole('button', { name: 'Remove Image' }))
    complete({ extraction_status: 'SUCCESS', extracted_text: 'Old result', warnings: [] })
    await waitFor(() => expect(screen.queryByRole('textbox')).toBeNull())
    expect(vi.mocked(extractImage).mock.calls[0][1].aborted).toBe(true)
  })

  it('allows local preview and preserves the manual draft when vision is disabled', async () => {
    vi.mocked(screenshotAvailable).mockResolvedValue(false)
    const user = userEvent.setup()
    render(<ScamChecker />)
    await user.type(screen.getByRole('textbox'), 'My draft')
    await user.click(screen.getByRole('tab', { name: 'Upload Screenshot' }))
    await user.upload(screen.getByLabelText('Choose screenshot'), pngFile())
    expect(await screen.findByRole('button', { name: 'Extract Message' })).toBeDisabled()
    await user.click(screen.getByRole('tab', { name: 'Paste Text' }))
    expect(screen.getByRole('textbox')).toHaveValue('My draft')
    expect(extractImage).not.toHaveBeenCalled()
  })
})
