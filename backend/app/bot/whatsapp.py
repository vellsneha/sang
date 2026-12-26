"""Calls to Meta's WhatsApp Cloud API. Only chat replies and posters are sent."""

import json
import os
import ssl
import urllib.request
import uuid
from pathlib import Path

import certifi

API = "https://graph.facebook.com/v27.0"
MIMES = {".png": "image/png", ".webp": "image/webp"}


def _post(path: str, body: bytes, content_type: str) -> dict:
    request = urllib.request.Request(
        f"{API}/{os.environ['WHATSAPP_PHONE_NUMBER_ID']}/{path}", body,
        {"authorization": f"Bearer {os.environ['WHATSAPP_TOKEN']}", "content-type": content_type})
    context = ssl.create_default_context(cafile=certifi.where())
    with urllib.request.urlopen(request, timeout=60, context=context) as response:
        return json.load(response)


def upload(path: Path) -> str:
    boundary = uuid.uuid4().hex
    mime = MIMES[path.suffix]
    head = (f'--{boundary}\r\nContent-Disposition: form-data; name="messaging_product"\r\n\r\nwhatsapp\r\n'
            f'--{boundary}\r\nContent-Disposition: form-data; name="type"\r\n\r\n{mime}\r\n'
            f'--{boundary}\r\nContent-Disposition: form-data; name="file"; filename="{path.name}"\r\n'
            f"Content-Type: {mime}\r\n\r\n")
    body = head.encode() + path.read_bytes() + f"\r\n--{boundary}--\r\n".encode()
    return _post("media", body, f"multipart/form-data; boundary={boundary}")["id"]


def send(to: str, kind: str, content: dict) -> str:
    message = {"messaging_product": "whatsapp", "recipient_type": "individual", "to": to,
               "type": kind, kind: content}
    sent = _post("messages", json.dumps(message).encode(), "application/json")
    return sent.get("messages", [{}])[0].get("id", "")
