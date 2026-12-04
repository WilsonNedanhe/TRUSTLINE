import os
import time
from dotenv import load_dotenv
from openai import OpenAI, APIStatusError
from pathlib import Path

load_dotenv(dotenv_path=Path(__file__).parent / ".env")

key = os.getenv("CAIMEX_API_KEY", "")
model = os.getenv("CAIMEX_MODEL", "caimex/auto")
base_url = os.getenv("CAIMEX_BASE_URL")

client = OpenAI(
    api_key=key,
    base_url=base_url,
    timeout=30.0,
    max_retries=0
)

print("API key configured:", bool(key))
print("Configured model:", model)
print("Base URL:", base_url)

start = time.perf_counter()

try:
    response = client.chat.completions.create(
        model=model,
        messages=[
            {
                "role": "user",
                "content": "Reply only with: TrustLine AI is online."
            }
        ],
        max_tokens=100
    )

    print("Connection successful!")
    print("Response:", response.choices[0].message.content)
    print("Model:", response.model)
    print(f"Latency: {time.perf_counter() - start:.2f}s")

except APIStatusError as e:
    print("HTTP status:", e.status_code)
    print("Error type:", type(e).__name__)
    print("Error details:", str(e).replace(key, "[REDACTED]") if key else str(e))

except Exception as e:
    print("Error type:", type(e).__name__)
    print("Details:", str(e).replace(key, "[REDACTED]") if key else str(e))
