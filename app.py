#!/usr/bin/env python3
"""AI to Watch cloud service. Secrets come only from environment variables."""
import base64
import binascii
import hmac
import io
import json
import os
import threading
import urllib.error
import urllib.request
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps

MAX_BODY = 18 * 1024 * 1024
MAX_PHOTOS = 8
MODEL = os.getenv("OPENAI_MODEL", "gpt-6.2-sol")
WIDTH, HEIGHT, MARGIN, LINE_H = 600, 720, 30, 45
PROMPT = (
    "Analyse every attached image in the order supplied. Treat them as pages "
    "of the same material where appropriate, combining context across pages. "
    "Answer every question as accurately and completely as possible. "
    "Provide only the requested answers, without additional explanations, "
    "introductions, conclusions or unnecessary commentary. "
    "Do not omit any question or subquestion. "
    "Preserve the original numbering and language. "
    "If code is requested, provide complete code. "
    "If a justification is explicitly required, provide only the necessary justification. "
    "Use plain text and avoid Markdown tables and code fences. "
    "If something is unreadable, indicate it instead of inventing information."
)

def font(size):
    for name in (
        str(Path(__file__).parent / "fonts" / "DejaVuSans.ttf"),
        "/System/Library/Fonts/Supplemental/Arial.ttf",
        "/Library/Fonts/Arial.ttf",
        "DejaVuSans.ttf",
    ):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            pass
    return ImageFont.load_default(size=size)

def wrap_line(line, draw, f, max_width):
    if not line.strip():
        return [""]
    result = []
    remaining = line.expandtabs(4)
    while remaining:
        if draw.textlength(remaining, font=f) <= max_width:
            result.append(remaining)
            break
        end = 1
        while end < len(remaining) and draw.textlength(remaining[:end+1], font=f) <= max_width:
            end += 1
        split = remaining.rfind(" ", 0, end+1)
        if split > 0 and remaining[:split].strip():
            end = split
        result.append(remaining[:end].rstrip())
        remaining = remaining[end:].lstrip()
    return result

def render_pages(text):
    f = font(34)
    small = font(23)
    draw = ImageDraw.Draw(Image.new("RGB", (WIDTH, HEIGHT)))
    lines = []
    for line in text.splitlines():
        lines.extend(wrap_line(line, draw, f, WIDTH - 2*MARGIN))
    line_count = 13
    blocks = [lines[i:i+line_count] for i in range(0, len(lines), line_count)] or [["No answer."]]
    result = []
    for index, block in enumerate(blocks, 1):
        im = Image.new("RGB", (WIDTH, HEIGHT), "#101015")
        d = ImageDraw.Draw(im)
        d.text((MARGIN, 20), "AI Notes", font=small, fill="#F2B1D0")
        d.text((WIDTH-MARGIN, 20), f"{index}/{len(blocks)}", font=small, fill="#B8B8C0", anchor="ra")
        d.line((MARGIN, 58, WIDTH-MARGIN, 58), fill="#666674", width=2)
        for j, line in enumerate(block):
            d.text((MARGIN, 80+j*LINE_H), line, font=f, fill="#FFFFFF")
        out = io.BytesIO()
        im.save(out, format="PNG")
        result.append(base64.b64encode(out.getvalue()).decode("ascii"))
    return result

def prepare_photo(data):
    raw = base64.b64decode(data, validate=True)
    with Image.open(io.BytesIO(raw)) as source:
        if source.width * source.height > 50_000_000:
            raise ValueError("Photo too large")
        photo = ImageOps.exif_transpose(source).convert("RGB")
        photo.thumbnail((2048, 2048))
        out = io.BytesIO()
        photo.save(out, format="JPEG", quality=92)
    return base64.b64encode(out.getvalue()).decode("ascii")

def ask_openai(photos):
    payload = {
        "model": MODEL, "store": False,
        "max_output_tokens": 8000,
        "input": [{"role":"user", "content":[
            {"type":"input_text", "text":PROMPT},
            *[{"type":"input_image", "image_url":"data:image/jpeg;base64,"+photo}
              for photo in photos]
        ]}]
    }
    req = urllib.request.Request(
        "https://api.openai.com/v1/responses",
        data=json.dumps(payload).encode(),
        headers={"Authorization":"Bearer "+os.environ["OPENAI_API_KEY"],
                 "Content-Type":"application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=120) as response:
        obj = json.load(response)
    if obj.get("status") != "completed":
        raise RuntimeError("AI response did not complete")
    parts = [c["text"] for item in obj.get("output", [])
             if item.get("type") == "message"
             for c in item.get("content", [])
             if c.get("type") == "output_text"]
    answer = "\n".join(parts).strip()
    if not answer:
        raise RuntimeError("No text returned")
    return answer


# A single in-flight AI request prevents accidental simultaneous paid jobs.
inference_lock = threading.Lock()

def app(environ, start_response):
    def reply(status, payload, extra=None):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        headers = [("Content-Type", "application/json; charset=utf-8"),
                   ("Cache-Control", "no-store"),
                   ("Content-Length", str(len(body)))]
        if extra:
            headers.extend(extra)
        start_response(status, headers)
        return [body]

    method = environ.get("REQUEST_METHOD", "")
    path = environ.get("PATH_INFO", "")
    if method == "GET" and path in ("/", "/health"):
        return reply("200 OK", {"ok": True})
    if path != "/notes" or method != "POST":
        return reply("404 Not Found", {"error": "Not found"})

    secret = os.getenv("SHORTCUT_TOKEN", "")
    key = os.getenv("OPENAI_API_KEY", "")
    if len(secret) < 32 or not key:
        return reply("503 Service Unavailable", {"error": "Server credentials not configured"})
    received = environ.get("HTTP_X_SHORTCUT_TOKEN", "")
    if not hmac.compare_digest(received.encode("utf-8"), secret.encode("utf-8")):
        return reply("401 Unauthorized", {"error": "Invalid shortcut token"})

    if not inference_lock.acquire(blocking=False):
        return reply("429 Too Many Requests", {"error": "Another request is running"},
                     [("Retry-After", "15")])
    try:
        try:
            length = int(environ.get("CONTENT_LENGTH") or "0")
            if not 0 < length <= MAX_BODY:
                return reply("413 Payload Too Large", {"error": "Invalid or oversized request"})
            data = json.loads(environ["wsgi.input"].read(length))
            if not isinstance(data, dict):
                raise ValueError("Invalid request")
            raw = data.get("photos", data.get("photo"))
            if isinstance(raw, str):
                raw = [v.strip() for v in raw.splitlines() if v.strip()]
            if not isinstance(raw, list) or not 1 <= len(raw) <= MAX_PHOTOS:
                return reply("400 Bad Request", {"error": f"Provide between 1 and {MAX_PHOTOS} photos"})
            if any(not isinstance(value, str) or not value.strip() for value in raw):
                raise ValueError("Invalid photo")
            photos = [prepare_photo(v.strip()) for v in raw]
        except (ValueError, KeyError, TypeError, OSError, binascii.Error, Image.DecompressionBombError):
            return reply("400 Bad Request", {"error": "Invalid photo; send JPEG or PNG base64"})

        try:
            answer = ask_openai(photos)
            return reply("200 OK", {"answer": answer, "images": render_pages(answer)})
        except urllib.error.HTTPError as error:
            return reply("502 Bad Gateway", {"error": f"OpenAI API returned HTTP {error.code}"})
        except Exception as error:
            # Log the exception class only. Never log images, tokens or API keys.
            print("Request failed:", type(error).__name__, flush=True)
            return reply("502 Bad Gateway", {"error": "AI request or image rendering failed"})
    finally:
        inference_lock.release()
