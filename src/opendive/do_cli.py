"""`opendive do "task"`: speak or type a task in any of 22 Indian languages
(or English), and the CLI-first agent does it (hands/agent.py)."""

from __future__ import annotations

import asyncio
import os
import re
import sys
import threading

from .config import Config

SARVAM_STT = "sarvam:saaras:v4"
RATE = 16000
MAX_RECORD_S = 29.5  # Sarvam's REST limit is 30 s


# Unicode blocks of Indian scripts -> the language most written in each.
# Devanagari is shared (Hindi, Marathi, Nepali, ...): Hindi is the default.
SCRIPTS = (
    (0x0900, 0x097F, "hi"),
    (0x0980, 0x09FF, "bn"),
    (0x0A00, 0x0A7F, "pa"),
    (0x0A80, 0x0AFF, "gu"),
    (0x0B00, 0x0B7F, "or"),
    (0x0B80, 0x0BFF, "ta"),
    (0x0C00, 0x0C7F, "te"),
    (0x0C80, 0x0CFF, "kn"),
    (0x0D00, 0x0D7F, "ml"),
    (0x0600, 0x06FF, "ur"),
    (0xABC0, 0xABFF, "mni"),
    (0x1C50, 0x1C7F, "sat"),
)


# Common romanized task words, avoiding ambiguous English words.
ROMANIZED_WORDS = {
    "hi": {"banao", "banado", "karo", "kardo", "mujhe", "dikhao", "batao", "kholo", "chahiye"},
    "te": {"cheyyi", "cheyandi", "chupinchu", "cheppu", "teruvu", "naaku", "kavali"},
    "ta": {"seyyavum", "uruvakku", "kaattu", "thirakka", "vendum", "pannunga", "enakku"},
    "kn": {"maadi", "maadu", "torisi", "tereyiri", "nanage", "beku"},
    "ml": {"cheyyuka", "kaanikkuka", "thurakkuka", "enikku", "venam", "undaakkuka"},
    "mr": {"kara", "banva", "dakhva", "sanga", "majhya", "pahije"},
    "bn": {"korun", "koro", "banan", "dekhao", "dekhun", "amar", "khulun"},
    "gu": {"banavo", "batavo", "kholavo", "karjo"},
    "pa": {"banaao", "dikhaao", "khollo", "mainu", "chahida", "dasso"},
    "or": {"karantu", "dekhantu", "kholantu", "banantu", "darkar"},
}


def guess_language(text: str) -> str:
    """Prefer native scripts, then recognizable romanized task words."""
    counts: dict[str, int] = {}
    for ch in text:
        cp = ord(ch)
        for lo, hi, lang in SCRIPTS:
            if lo <= cp <= hi:
                counts[lang] = counts.get(lang, 0) + 1
                break
    if counts:
        return max(counts, key=counts.get)

    words = set(re.findall(r"\b[a-z]+\b", text.lower()))
    scores = {lang: len(words & vocabulary) for lang, vocabulary in ROMANIZED_WORDS.items()}
    best = max(scores.values())
    matches = [lang for lang, score in scores.items() if score == best]
    return matches[0] if best and len(matches) == 1 else ""


def pick_stt(cfg: Config, explicit: str | None) -> str:
    """The --stt spec, else Sarvam when its key is set (all 22 Indian
    languages), else the configured speech-to-text."""
    if explicit:
        return explicit
    if cfg.api_key("sarvam"):
        return SARVAM_STT
    return cfg.stt


def record_until_enter(max_s: float = MAX_RECORD_S) -> bytes:  # pragma: no cover - needs a microphone
    try:
        import sounddevice as sd
    except ImportError:
        raise SystemExit("the microphone needs the voice extra: pip install 'opendive[voice]'") from None
    chunks: list[bytes] = []
    stop = threading.Event()

    def cb(indata, frames, t, status):
        chunks.append(bytes(indata))

    print(f"Listening... speak, then press Enter (at most {int(max_s)} s).", flush=True)
    with sd.RawInputStream(samplerate=RATE, channels=1, dtype="int16", callback=cb):
        waiter = threading.Thread(target=lambda: (sys.stdin.readline(), stop.set()), daemon=True)
        waiter.start()
        stop.wait(max_s)
    return b"".join(chunks)


async def transcribe(spec: str, cfg: Config, pcm: bytes, rate: int) -> tuple[str, str]:
    """(text, language heard) for `pcm`."""
    from .audio.stt import make_stt

    stt = make_stt(spec, cfg)
    text = await stt.transcribe(pcm, rate)
    return text, getattr(stt, "last_language", "") or cfg.stt_language


def cmd_do(args, cfg: Config) -> int:
    from .audio import tts
    from .hands.agent import DoAgent, Hooks, gui_handoff
    from .providers import get_provider

    language = cfg.stt_language
    task = " ".join(args.task or []).strip()
    if args.voice or args.voice_file:
        spec = pick_stt(cfg, args.stt)
        if args.voice_file:
            from .audio.sources import read_wav, resample

            pcm, rate = read_wav(args.voice_file)
            if rate != RATE:
                pcm, rate = resample(pcm, rate, RATE), RATE
        else:
            pcm, rate = record_until_enter(), RATE
        try:
            task, heard = asyncio.run(transcribe(spec, cfg, pcm, rate))
        except Exception as exc:
            print(f"error: speech-to-text ({spec}) failed: {exc}", file=sys.stderr)
            return 2
        language = heard or language
        print(f"You said: {task}")
    if not language:
        language = guess_language(task)
    if not task:
        print('nothing to do: opendive do "make a Python hello world on my Desktop", or --voice')
        return 2

    speak = args.speak

    def say(text: str) -> None:
        print(f"\n{text}\n", flush=True)
        if speak:
            try:
                if not tts.speak(text, language or "en", cfg):
                    pass  # no voice for this language, or no key: printed above
            except Exception as exc:
                print(f"(could not speak: {exc})", file=sys.stderr)

    def confirm(question: str) -> bool:
        print(f"\n? {question}", flush=True)
        if speak:
            try:
                tts.speak(question.splitlines()[0], language or "en", cfg)
            except Exception:
                pass
        try:
            answer = input("  [y/N] ").strip().lower()
        except EOFError:
            return False
        return answer in {"y", "yes", "haan", "ha", "हाँ", "हां", "ho", "hoy", "aam", "avunu"}

    def log(step: str) -> None:
        if not args.quiet:
            print(f"  > {step}", flush=True)

    try:
        provider = get_provider(cfg.provider, cfg)
    except Exception as exc:
        print(f"error: model {cfg.provider}: {exc}", file=sys.stderr)
        return 2
    hooks = Hooks(confirm=confirm, say=say, log=log, gui=None if args.no_gui else gui_handoff(cfg.provider))
    agent = DoAgent(
        provider, hooks, cfg.data_dir, language=language, cwd=args.cwd or os.getcwd(), max_turns=args.max_turns or 15
    )
    print(f"Model: {cfg.provider}" + (f" | language: {language}" if language else ""), flush=True)
    try:
        outcome = asyncio.run(agent.run(task))
    except KeyboardInterrupt:
        print("\nstopped (Ctrl+C)")
        return 130
    except Exception as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    if not outcome.done:
        print(outcome.summary)
        return 1
    return 0


def add_parser(sub, common, stt_language_help: str) -> None:
    d = sub.add_parser(
        "do",
        help="do a task with shell, app CLIs and the browser first (speak or type it, 22 Indian languages)",
    )
    common(d)
    d.add_argument("task", nargs="*", help='what to do, e.g. "Desktop par hello.py banao"')
    d.add_argument("--provider", help="vendor:model, e.g. gemini:gemini-3.5-flash, sarvam:sarvam-105b, ollama:qwen3")
    d.add_argument("--voice", action="store_true", help="say the task into the microphone")
    d.add_argument("--voice-file", help="read the spoken task from a 16-bit WAV file")
    d.add_argument("--stt", help=f"speech-to-text spec (default: {SARVAM_STT} when SARVAM_API_KEY is set)")
    d.add_argument("--stt-language", metavar="CODE", help=stt_language_help)
    d.add_argument("--speak", action="store_true", help="say replies aloud with Sarvam (11 Indian languages + English)")
    d.add_argument("--cwd", help="working folder for commands (default: the current folder)")
    d.add_argument("--max-turns", type=int, help="turn limit (default 15)")
    d.add_argument("--no-gui", action="store_true", help="never hand a step to the screen agent")
    d.add_argument("--quiet", action="store_true", help="hide each step")
