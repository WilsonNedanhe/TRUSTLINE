from io import BytesIO
import logging
import struct

from PIL import Image, ImageOps

MAX_BYTES = 5 * 1024 * 1024
MAX_EDGE = 8192
MAX_PIXELS = 12_000_000
FORMATS = {"image/png": "PNG", "image/jpeg": "JPEG", "image/webp": "WEBP"}
# Decoder debugging includes metadata values.
logging.getLogger("PIL").setLevel(logging.ERROR)


class InvalidScreenshot(ValueError):
    pass


def check_dimensions(width: int, height: int) -> None:
    if min(width, height) < 1 or max(width, height) > MAX_EDGE or width * height > MAX_PIXELS:
        raise InvalidScreenshot()


def check_webp_header(data: bytearray) -> None:
    # libwebp may allocate its canvas as soon as Pillow opens the file.
    if data[:4] != b"RIFF" or data[8:12] != b"WEBP" or int.from_bytes(data[4:8], "little") + 8 != len(data):
        raise InvalidScreenshot()
    kind = data[12:16]
    if kind == b"VP8X" and len(data) >= 30:
        check_dimensions(1 + int.from_bytes(data[24:27], "little"), 1 + int.from_bytes(data[27:30], "little"))
    elif kind == b"VP8L" and len(data) >= 25:
        bits = int.from_bytes(data[21:25], "little")
        check_dimensions(1 + (bits & 0x3fff), 1 + ((bits >> 14) & 0x3fff))
    elif kind == b"VP8 " and len(data) >= 30:
        width, height = struct.unpack_from("<HH", data, 26)
        check_dimensions(width & 0x3fff, height & 0x3fff)
    else:
        raise InvalidScreenshot()


def prepare_screenshot(data: bytearray, mime: str) -> bytes:
    """Fully decode a single frame, flatten transparency, then export pixels only."""
    try:
        if not data or len(data) > MAX_BYTES or mime not in FORMATS:
            raise InvalidScreenshot()
        if mime == "image/webp":
            check_webp_header(data)
        with BytesIO(data) as source:
            with Image.open(source, formats=[FORMATS[mime]]) as probe:
                check_dimensions(*probe.size)
                if getattr(probe, "n_frames", 1) != 1:
                    raise InvalidScreenshot()
                if mime == "image/png" and not data.endswith(b"\x00\x00\x00\x00IEND\xaeB`\x82"):
                    raise InvalidScreenshot()
                if mime == "image/jpeg" and not data.endswith(b"\xff\xd9"):
                    raise InvalidScreenshot()
                probe.verify()
                if mime == "image/png" and source.tell() != len(data) - 4:
                    raise InvalidScreenshot()
            source.seek(0)
            with Image.open(source, formats=[FORMATS[mime]]) as original:
                original.load()
                ImageOps.exif_transpose(original, in_place=True)
                original.thumbnail((2048, 2048), Image.Resampling.LANCZOS)
                with original.convert("RGBA") as rgba, Image.new("RGB", rgba.size, "white") as pixels:
                    with rgba.getchannel("A") as alpha:
                        pixels.paste(rgba, mask=alpha)
                    with BytesIO() as output:
                        pixels.save(output, format="JPEG", quality=88)
                        return output.getvalue()
    except Exception:
        # Native decoders and metadata parsers use different exception types.
        # Never include their messages or image-derived metadata in responses.
        raise InvalidScreenshot("Invalid, damaged or oversized screenshot.") from None
