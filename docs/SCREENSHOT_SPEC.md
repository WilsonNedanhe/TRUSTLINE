# Phase 9 · Screenshot analysis

**Release decision, 4 December 2026.** Local preview, cropping and manual analysis
are available. Remote customer screenshot processing is disabled. The current
workspace has no verified model meeting the retention requirements below.

## User flow

In Scam Checker, Upload Screenshot accepts a device file or a dropped file.
The browser checks the file signature, declared dimensions and size before
decoding. Four crop controls change the pixels shown in the local preview.
The user must crop out phone numbers, account details, PINs, OTPs and other
private information before choosing Extract Message. Only the rendered JPEG
crop is uploaded. Remove Image clears the preview and its transcript.

A successful or partial transcription opens an editable text field. The user
can correct it or select a single message if it exceeds the 2,000-character
analysis limit. Analyse Message submits the reviewed text and selected language
to the existing Scam Checker. English, Shona and Ndebele use the same validation,
redaction, injection checks, CAIMEx classification, response validation and
safety recommendations as pasted text. Text redaction occurs after the image
step. Unreadable images produce an empty transcript and no analysis action.

## API

`GET /api/v1/scam/screenshot-availability` returns the local deployment flag
and configuration readiness as `{"enabled": true|false}`. The server checks
the authenticated model catalog separately before each customer inference.

`POST /api/v1/scam/extract-image` accepts one raw binary request body with
`Content-Type: image/png`, `image/jpeg` or `image/webp`. The API never fetches
URLs. Multipart envelopes, JSON, SVG and executable files are rejected.

| Response field | Meaning |
|---|---|
| `extracted_text` | Visible message text. Empty for unreadable or unavailable results. |
| `extraction_status` | `SUCCESS`, `PARTIAL`, `UNREADABLE` or `SERVICE_UNAVAILABLE` |
| `warnings` | Server-authored guidance for review or recovery |
| `model` | Validated responding model ID, otherwise null |
| `latency_ms` | Wall time for the CAIMEx completion request, otherwise null |
| `analysis_source` | `LIVE_AI` for validated model responses, otherwise `FALLBACK` |

A completed extraction or unavailable vision service returns HTTP 200 with
the status above. Upload errors use 408 for timeout, 413 for excess bytes,
415 for an unsupported media type and 422 for invalid images. Admission
control uses 429 with Retry-After, or 503 when concurrency capacity is full.
Transcription responses carry `Cache-Control: no-store`.

## Resource and data handling

- The 5 MiB (5,242,880 byte) upload ceiling applies to both declared and
  streamed sizes. Other endpoints retain their configured request limit.
  Each upload has a 20-second body deadline.
- The server verifies the claimed format, bounds each side at 8,192 pixels
  and total decoded area at 12 million pixels, rejects multi-frame uploads,
  checks integrity and decodes in a bounded worker slot. It applies EXIF
  orientation, scales to at most 2,048 pixels per side, flattens transparency
  onto white and writes fresh JPEG pixels without source metadata.
- TrustLine processes images in memory. It releases input buffers and
  decoder resources, and never writes screenshots or transcripts to a
  database, file or application log. The browser revokes preview URLs.
  Health metrics aggregate counts, latency and token usage.
- Each worker accepts at most five uploads per client per minute, thirty
  globally per minute and two in flight. Lower configured Phase 7 limits
  still apply. Limits are process-local. Each inference uses at most 2,048
  completion tokens, zero automatic retries and a 40-second catalog-plus-
  inference deadline. Configure a workspace budget for an aggregate spend cap.
- Reverse proxies must stream this exact upload route, accept 5 MiB, disable
  request/response body capture and disk buffering, and preserve HTTPS.
  For nginx, use `client_max_body_size 5m`, `proxy_http_version 1.1`,
  `proxy_request_buffering off` and `proxy_buffering off` in the route.
  Also disable body capture in tracing, crash reporting and intermediaries.

## Provider and release gate

CAIMEx accepts inline image data in chat messages. A model's advertised
modality, its serving location and its retention terms are separate properties.
An API key scopes catalog access and inference to its workspace.
[Image input](https://api.caimex.ai/media/images) · [Model catalog and routing](https://api.caimex.ai/models-and-routing) · [Workspace authentication](https://api.caimex.ai/authentication)

The authenticated catalog returned these entries on 4 December 2026.

| Model | Catalog finding | Customer eligibility |
|---|---|---|
| `deepseek-v4-flash` | Chat model lists image input. Capability list says chat. Self-hosted in ZW, training flag false, ZDR false, retention days unknown. | Blocked |
| `caimex/auto` | Vision-capable router. Hosting and retention unspecified. | Blocked |
| `qwen-qwen3.5-122b-a10b-gptq-int4` | Lists image input, categorized as rerank. Hosting and retention days unknown. | Blocked |

Before enabling customer use, a workspace administrator must verify and
record the effective data policy for the actual key, including hosting country,
zero retention, training exclusion, content logging, caching and fallback
routes. The workspace must enforce these conditions on every eligible route.
The inference key and catalog alone did not establish this workspace policy.
Evaluate the selected model on representative synthetic screenshots before
enabling it. Revisit the review on model, key, routing or policy changes.

Set `SCREENSHOT_REVIEWED_WORKSPACE` to the reviewed workspace UUID,
`SCREENSHOT_HOSTING_COUNTRY` to its approved country,
`CAIMEX_VISION_MODEL` to the exact tested model and `SCREENSHOT_ENABLED=true`
only after review. The app pins the official gateway, sends the workspace
header, disables gateway caching and requests no fallback. Before sending any
customer pixels, it requires a matching chat model with image input, text
output, self-hosting in the approved country, explicit zero retention days,
ZDR enabled and training disabled. Missing metadata fails closed. The
application also rejects swapped model responses and incomplete output.

Version 1.0.0 of the vision prompt requests transcription only. Screenshot
instructions remain data. The request provides no tools, URL retrieval or QR
scanner. A strict Pydantic schema rejects extra fields, invalid statuses and
inconsistent text. The server supplies warnings. A valid transcript can still
contain OCR errors, which is why the user reviews it.

## Measured live results

Two opt-in live requests used freshly generated images. Each included a
random six-character code visible only in the pixels. The responding model was
`deepseek-v4-flash` on both requests and the gateway reported no modality
swap. The benchmark measured character edit distance after folding whitespace,
preserving case, punctuation and digits. Latency covers the model request.

| Synthetic case | Reference characters | Character errors | Latency | Prompt tokens | Completion tokens |
|---|---:|---:|---:|---:|---:|
| Transfer amount and reference | 35 | 0 | 593 ms | 579 | 29 |
| Two messages and reference | 49 | 0 | 578 ms | 579 | 30 |

Both transcriptions matched exactly. These two clear English samples do
not establish accuracy across handset fonts, mixed-language conversations,
blurred images or dense threads. Mocked tests exercise handling of these
extraction statuses without estimating real-world accuracy.

## Regression results

| Verification on 4 December 2026 | Result |
|---|---|
| Previous-phase baseline | 178 backend tests passed. All 73 frontend assertions passed, with an unhandled jsdom scroll error. Supplying the missing browser method in the test setup made the baseline pass cleanly. |
| Final offline suites | 218 backend and 83 frontend tests passed, including Scam Checker and Charge Explainer. Six opt-in Python cases were skipped in the offline run and passed in separate runs. |
| Opt-in integrations | Two live CAIMEx vision cases, three existing live Scam Checker cases and one real Chromium crop case passed. |
| Production frontend | TypeScript and Vite build passed. At a 390-pixel viewport, Chromium sent a 240 × 50 JPEG from a 240 × 100 source only after Extract Message. The removed red band contributed no red pixels. |

The backend suite emits an existing Starlette test-client deprecation warning.
Frontend lint reports an existing render-time `Date` warning on the landing page.

To repeat the benchmark from the repository root in PowerShell:

```powershell
$env:TRUSTLINE_LIVE_VISION = "1"
$env:CAIMEX_VISION_MODEL = "deepseek-v4-flash"
.\.venv\Scripts\python.exe -m pytest -q -s tests/test_live_vision.py
```

The benchmark can only generate synthetic inputs. Its opt-in switch has no
effect on the upload API. For offline regressions use `python -m pytest -q tests`
and run `npm test` in `frontend`. For the real browser crop check, build the
frontend, set `TRUSTLINE_TEST_BROWSER` to a Chromium executable, and run
`python -m pytest -q tests/test_browser_crop.py`. It runs the production build
against a loopback API and inspects every color channel of the uploaded JPEG.

## Files

| Change | Paths |
|---|---|
| New backend | `app/api/v1/screenshots.py`, `app/core/vision_prompt.py`, `app/models/vision.py`, `app/services/screenshot.py`, `app/services/vision.py` |
| Updated backend and configuration | `app/main.py`, `app/core/config.py`, `.env.example`, `requirements.txt` |
| New frontend | `frontend/src/api/screenshot.ts`, `frontend/src/api/screenshotFile.ts`, `frontend/src/components/ScreenshotUpload.tsx` |
| Updated frontend | `frontend/src/components/ScamChecker.tsx`, `frontend/src/test/setup.ts` |
| New tests | `tests/test_screenshots.py`, `tests/test_live_vision.py`, `tests/test_browser_crop.py`, `frontend/src/test/ScreenshotUpload.test.tsx` |
| Documentation | Updated `README.md`, added `docs/SCREENSHOT_SPEC.md` |
