"""Spoken replies in Indian languages with Sarvam AI text-to-speech (Bulbul).

`speak(text, language, config)` sends the text to Sarvam and plays the WAV it
returns. Sarvam's voices cover 11 languages (bn, en, gu, hi, kn, ml, mr, od,
pa, ta, te); for the others `supported()` is False and callers print instead.
"""

from __future__ import annotations

import base64
import os
import subprocess
import sys
import tempfile

import httpx

from ..providers._http import _safe_error_text
from .stt import normalize_language

SARVAM_TTS_MODEL = "bulbul:v3"
SARVAM_TTS_LANGUAGES = ("bn", "en", "gu", "hi", "kn", "ml", "mr", "or", "pa", "ta", "te")
MAX_CHARS = 2500


class TTSError(RuntimeError):
    pass


def supported(language: str) -> bool:
    return normalize_language(language or "en") in SARVAM_TTS_LANGUAGES


def tts_code(language: str) -> str:
    base = normalize_language(language or "en") or "en"
    return "od-IN" if base == "or" else f"{base}-IN"


def request_body(text: str, language: str, speaker: str = "", model: str = "") -> dict:
    body = {
        "text": text[:MAX_CHARS],
        "language_code": tts_code(language),
        "model": model or os.environ.get("OPENDIVE_SARVAM_TTS_MODEL", SARVAM_TTS_MODEL),
        "output_audio_codec": "wav",
    }
    speaker = speaker or os.environ.get("OPENDIVE_SARVAM_SPEAKER", "")
    if speaker:
        body["speaker"] = speaker
    return body


def synthesize(text: str, language: str, api_key: str, base_url: str, *, http: httpx.Client | None = None) -> bytes:
    """WAV bytes of `text` spoken in `language`."""
    if not api_key:
        raise TTSError("no Sarvam API key (set SARVAM_API_KEY)")
    if not supported(language):
        raise TTSError(f"Sarvam has no voice for {language!r}")
    owned = http is None
    http = http or httpx.Client(timeout=30.0)
    try:
        resp = http.post(
            f"{base_url.rstrip('/')}/text-to-speech",
            headers={"api-subscription-key": api_key, "content-type": "application/json"},
            json=request_body(text, language),
        )
    finally:
        if owned:
            http.close()
    if resp.status_code >= 400:
        raise TTSError(f"TTS HTTP {resp.status_code}: {_safe_error_text(resp.content, 200)}")
    audios = resp.json().get("audios") or []
    if not audios:
        raise TTSError("Sarvam returned no audio")
    return base64.b64decode(audios[0])


def play_wav(wav: bytes) -> None:
    """Play WAV bytes and wait for the end, with the OS's own player."""
    if sys.platform == "win32":
        import winsound

        winsound.PlaySound(wav, winsound.SND_MEMORY)
        return
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
        f.write(wav)
        path = f.name
    try:
        player = ["afplay", path] if sys.platform == "darwin" else ["aplay", "-q", path]
        subprocess.run(player, check=False, timeout=120)
    finally:
        os.unlink(path)


def speak(text: str, language: str, config) -> bool:
    """Say `text` aloud. False (nothing played) when the language has no
    Sarvam voice or no key is set; errors from Sarvam are raised."""
    key = config.api_key("sarvam")
    if not text.strip() or not key or not supported(language):
        return False
    play_wav(synthesize(text, language, key, config.base_url("sarvam")))
    return True
