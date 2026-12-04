"""Opt-in benchmark. The only pixels this module can send are generated here."""
from io import BytesIO
import os
import secrets
from time import perf_counter

import pytest
from PIL import Image, ImageDraw, ImageFont

from app.core.config import get_settings
from app.services.screenshot import prepare_screenshot
from app.services.vision import request_transcription, validate_completion, vision_client

pytestmark = pytest.mark.skipif(os.getenv("TRUSTLINE_LIVE_VISION") != "1",
                                reason="Synthetic live vision benchmark is opt-in")


def character_errors(reference, actual):
    row = list(range(len(actual) + 1))
    for i, left in enumerate(reference, 1):
        prev, row = row, [i]
        for j, right in enumerate(actual, 1):
            row.append(min(prev[j] + 1, row[-1] + 1, prev[j - 1] + (left != right)))
    return row[-1]


@pytest.mark.asyncio
@pytest.mark.parametrize("message", ["Demo transfer: USD 3.50.", "Wait for my message.\nKeep the receipt!"])
async def test_live_vision(message):
    model = os.environ["CAIMEX_VISION_MODEL"]
    reference = message + "\nRef " + secrets.token_hex(3).upper()
    with Image.new("RGB", (580, 160), "white") as image, BytesIO() as output:
        ImageDraw.Draw(image).multiline_text((16, 12), reference, fill="black",
                                              font=ImageFont.load_default(size=30), spacing=5)
        image.save(output, format="PNG")
        pixels = prepare_screenshot(bytearray(output.getvalue()), "image/png")
    started = perf_counter()
    try:
        async with vision_client(get_settings()) as client:
            rows = (await client.models.list(extra_query={"kind": "chat"})).data
            assert any(r.id == model and "image" in (getattr(r, "input_modalities", []) or []) for r in rows)
            started = perf_counter()
            completion, latency, swapped = await request_transcription(client, model, pixels)
    except Exception as exc:
        pytest.fail(f"Live call failed ({type(exc).__name__}, HTTP {getattr(exc, 'status_code', None)}, "
                    f"{round((perf_counter()-started)*1000)} ms elapsed).", pytrace=False)
    usage = completion.usage
    print(f"requested={model} returned={completion.model} swap={swapped} latency_ms={latency} "
          f"prompt_tokens={usage.prompt_tokens if usage else None} "
          f"completion_tokens={usage.completion_tokens if usage else None}")
    transcription = validate_completion(completion, model, swapped)
    # Ignore layout whitespace only. Case, digits and punctuation count.
    truth = " ".join(reference.split())
    actual = " ".join(transcription.extracted_text.split())
    edits = character_errors(truth, actual)
    print(f"character_errors={edits} reference_chars={len(truth)} CER={edits/len(truth):.4f}")
    assert transcription.extraction_status == "SUCCESS" and edits == 0
