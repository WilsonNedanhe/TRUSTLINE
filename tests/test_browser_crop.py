"""Optional Chromium pixel test against the production build and a loopback-only API."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from io import BytesIO
import json
import os
from pathlib import Path
import subprocess
from threading import Event, Thread

from PIL import Image
import pytest

BROWSER = os.getenv("TRUSTLINE_TEST_BROWSER")
BUILD = Path(__file__).resolve().parents[1] / "frontend" / "dist"

SCENARIO = """
(async () => {
  const pause = () => new Promise(resolve => setTimeout(resolve, 30));
  async function until(get) {
    for (let i = 0; i < 250; i++) { const value = get(); if (value) return value; await pause(); }
    throw Error('UI timed out');
  }
  const button = text => [...document.querySelectorAll('button')].find(b => b.textContent.trim() === text);
  (await until(() => button('Check a Message Now'))).click();
  (await until(() => button('Upload Screenshot'))).click();
  const source = document.createElement('canvas');
  source.width = 240; source.height = 100;
  const ctx = source.getContext('2d');
  ctx.fillStyle = 'teal'; ctx.fillRect(0, 0, 240, 100);
  ctx.fillStyle = 'red'; ctx.fillRect(0, 0, 240, 50);
  const png = await new Promise(resolve => source.toBlob(resolve, 'image/png'));
  const files = new DataTransfer();
  files.items.add(new File([png], 'fixture.png', {type: 'image/png'}));
  const input = document.querySelector('input[type=file]');
  input.files = files.files; input.dispatchEvent(new Event('change', {bubbles:true}));
  const slider = await until(() => document.querySelector('[aria-label="Crop top"]'));
  Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, 'value').set.call(slider, '50');
  slider.dispatchEvent(new Event('input', {bubbles:true}));
  await until(() => document.querySelector('canvas').height === 50 && !button('Extract Message').disabled);
  await fetch('/test/extract-click', {method:'POST'});
  button('Extract Message').click();
  await until(() => document.querySelector('textarea')?.value === 'Synthetic result');
  await fetch('/test/done', {method:'POST'});
})().catch(() => fetch('/test/failed', {method:'POST'}));
"""


@pytest.mark.skipif(not BROWSER, reason="Real browser pixel test is opt-in")
def test_browser_sends_only_visible_pixels(tmp_path):
    assert (BUILD / "index.html").is_file(), "Build the frontend first"
    finished = Event()
    calls, images = [], []

    class Handler(SimpleHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def reply(self, body, media):
            self.send_response(200)
            self.send_header("Content-Type", media)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Content-Security-Policy", "default-src 'self'; img-src 'self' blob: data:; style-src 'self' 'unsafe-inline'")
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            if self.path == "/":
                page = (BUILD / "index.html").read_bytes().replace(b"</body>", b'<script src="/scenario.js"></script></body>')
                self.reply(page, "text/html")
            elif self.path == "/scenario.js":
                self.reply(SCENARIO.encode(), "application/javascript")
            elif self.path.endswith("/screenshot-availability"):
                self.reply(b'{"enabled":true}', "application/json")
            else:
                super().do_GET()

        def do_POST(self):
            calls.append(self.path)
            if self.path.endswith("/extract-image"):
                with Image.open(BytesIO(self.rfile.read(int(self.headers["Content-Length"])))) as img:
                    images.append((img.format, img.size, img.getextrema()))
                self.reply(json.dumps(dict(extraction_status="SUCCESS", extracted_text="Synthetic result",
                                           warnings=[])).encode(), "application/json")
            else:
                self.reply(b"{}", "application/json")
                if self.path in ("/test/failed", "/test/done"):
                    finished.set()

    with ThreadingHTTPServer(("127.0.0.1", 0), partial(Handler, directory=BUILD)) as server:
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            with subprocess.Popen([
                BROWSER, "--headless", "--disable-background-networking", "--disable-extensions",
                "--no-first-run", "--window-size=390,844", f"--user-data-dir={tmp_path / 'browser'}",
                f"http://127.0.0.1:{server.server_port}/",
            ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL) as browser:
                try:
                    assert finished.wait(35), "Browser did not complete the upload flow"
                finally:
                    browser.terminate()
        finally:
            server.shutdown()
            thread.join()
    assert calls == ["/test/extract-click", "/api/v1/scam/extract-image", "/test/done"]
    (fmt, size, channels), = images
    assert fmt == "JPEG" and size == (240, 50)
    assert channels[0][1] < 5 and channels[1][0] >= 125 and channels[2][0] >= 125
