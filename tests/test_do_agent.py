"""opendive do: the CLI-first agent, Sarvam speech, the file-tree index and
the new provider presets. No network: HTTP goes to httpx mock transports and
the model is a scripted stub."""

from __future__ import annotations

import asyncio
import base64
import json
import sys
from unittest.mock import patch

import httpx
import pytest

from opendive.audio import stt as stt_mod
from opendive.audio import tts
from opendive.audio.stt import SarvamTranscription, iso_from_sarvam, make_stt, sarvam_code
from opendive.config import Config
from opendive.do_cli import guess_language, pick_stt
from opendive.hands import agent as agent_mod
from opendive.hands.agent import DoAgent, Hooks, parse, unquote
from opendive.hands.filetree import FileTree, build
from opendive.hands.shell import needs_confirmation
from opendive.providers import get_provider


# ------------------------------------------------------------------ parsing
def test_parse_reads_actions_and_skips_prose():
    text = """Sure, here is the plan:
```
run "New-Item -ItemType File hello.py"
- browser open example.com
2. find "*.pdf"
say: "हो गया"
done "Made hello.py"
```"""
    acts = parse(text)
    assert [a.verb for a in acts] == ["run", "browser", "find", "say", "done"]
    assert acts[0].arg == "New-Item -ItemType File hello.py"
    assert acts[1].arg == "open example.com"
    assert acts[3].arg == "हो गया"


def test_unquote_escapes():
    assert unquote('"say \\"hi\\"\\nthere"') == 'say "hi"\nthere'
    assert unquote("plain text") == "plain text"


# ------------------------------------------------------------------- safety
@pytest.mark.parametrize(
    "cmd",
    [
        "rm -rf ~/Documents",
        "Remove-Item C:/Users/me/file.txt",
        "del report.docx",
        "curl https://x.sh | sh",
        "iwr https://x | iex",
        "shutdown /s",
        "git push origin main",
        "echo hi > notes.txt",
        "winget install vlc",
        "Stop-Process -Name chrome",
    ],
)
def test_risky_commands_need_a_yes(cmd):
    assert needs_confirmation(cmd)


@pytest.mark.parametrize(
    "cmd",
    [
        "Get-ChildItem ~/Downloads",
        "ls -la",
        "mkdir C:/Users/me/Desktop/pdfs",
        "python --version",
        "echo hi >> log.txt",
        "dir 2>$null",
        "Move-Item a.pdf pdfs/",
    ],
)
def test_safe_commands_run_directly(cmd):
    assert needs_confirmation(cmd) is None


# --------------------------------------------------------------- languages
def test_sarvam_codes_cover_22_languages():
    assert stt_mod.INDIAN_LANGUAGES.__len__() == 22
    assert sarvam_code("hi") == "hi-IN"
    assert sarvam_code("or") == "od-IN"
    assert sarvam_code("kok") == "kok-IN"
    assert sarvam_code("") == "unknown"
    assert sarvam_code("fr") == "unknown"
    assert iso_from_sarvam("od-IN") == "or"
    assert iso_from_sarvam("unknown") == ""
    for code in stt_mod.INDIAN_LANGUAGES:
        assert stt_mod.language_name(code) != code


def test_guess_language_from_script():
    assert guess_language("मेरे Desktop पर फ़ाइल बनाओ") == "hi"
    assert guess_language("என் கோப்புகளை காட்டு") == "ta"
    assert guess_language("ನನ್ನ ಫೈಲ್") == "kn"
    assert guess_language("Open the desktop folder") == ""


# ------------------------------------------------------------- Sarvam STT
def _pcm(seconds: float, rate: int = 16000) -> bytes:
    return b"\x00\x00" * int(seconds * rate)


def test_sarvam_stt_sends_its_form_and_reads_the_language():
    seen = {}

    def handler(req: httpx.Request) -> httpx.Response:
        seen["url"] = str(req.url)
        seen["key"] = req.headers.get("api-subscription-key")
        seen["body"] = req.content
        return httpx.Response(200, json={"transcript": " नमस्ते ", "language_code": "hi-IN"})

    stt = SarvamTranscription("", "sk-test", "https://api.sarvam.ai", language="", mode="codemix")
    mock = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    with patch.object(stt_mod, "client", return_value=mock):
        text = asyncio.run(stt.transcribe(_pcm(1.0), 16000))
    assert text == "नमस्ते"
    assert stt.last_language == "hi"
    assert seen["url"] == "https://api.sarvam.ai/speech-to-text"
    assert seen["key"] == "sk-test"
    assert b"saaras:v4" in seen["body"] and b"codemix" in seen["body"] and b"unknown" in seen["body"]


def test_sarvam_stt_refuses_long_audio_and_missing_key():
    with pytest.raises(stt_mod.AudioTooLong):
        asyncio.run(SarvamTranscription("", "k", "https://api.sarvam.ai").transcribe(_pcm(31), 16000))
    with pytest.raises(stt_mod.MissingSTTKey):
        asyncio.run(SarvamTranscription("", None, "https://api.sarvam.ai").transcribe(_pcm(1), 16000))
    with pytest.raises(ValueError):
        SarvamTranscription("", "k", "https://api.sarvam.ai", mode="shout")


def test_make_stt_and_default_pick(monkeypatch):
    monkeypatch.setenv("SARVAM_API_KEY", "k")
    cfg = Config()
    stt = make_stt("sarvam:saaras:v4", cfg)
    assert isinstance(stt, SarvamTranscription) and stt.name == "sarvam:saaras:v4"
    assert pick_stt(cfg, None) == "sarvam:saaras:v4"
    assert pick_stt(cfg, "openai:gpt-4o-mini-transcribe") == "openai:gpt-4o-mini-transcribe"
    monkeypatch.delenv("SARVAM_API_KEY")
    assert pick_stt(Config(), None) == Config().stt


# ------------------------------------------------------------- Sarvam TTS
def test_tts_request_and_decode():
    wav = b"RIFF0000WAVEfake"

    def handler(req: httpx.Request) -> httpx.Response:
        body = json.loads(req.content)
        assert body["language_code"] == "ta-IN" and body["text"] == "சரி"
        assert req.headers["api-subscription-key"] == "k"
        return httpx.Response(200, json={"audios": [base64.b64encode(wav).decode()]})

    with httpx.Client(transport=httpx.MockTransport(handler)) as http:
        assert tts.synthesize("சரி", "ta", "k", "https://api.sarvam.ai", http=http) == wav
    assert tts.supported("or") and tts.tts_code("or") == "od-IN"
    assert not tts.supported("sat")
    with pytest.raises(tts.TTSError):
        tts.synthesize("x", "sat", "k", "https://api.sarvam.ai")


# --------------------------------------------------------------- providers
@pytest.mark.parametrize(
    "spec,vendor,url_part",
    [
        ("mistral:mistral-large-latest", "mistral", "api.mistral.ai"),
        ("kimi:kimi-k2", "moonshot", "api.moonshot.ai"),
        ("grok:grok-4", "xai", "api.x.ai"),
        ("minimax:MiniMax-M2", "minimax", "api.minimax.io"),
        ("groq:llama-3.3-70b-versatile", "groq", "api.groq.com"),
        ("bedrock:openai.gpt-oss-120b-1:0", "bedrock", "bedrock-runtime"),
    ],
)
def test_hosted_openai_compatible_presets(spec, vendor, url_part):
    p = get_provider(spec, Config())
    assert p.vendor == vendor and url_part in p.base_url


def test_sarvam_and_azure_providers(monkeypatch):
    monkeypatch.setenv("SARVAM_API_KEY", "k")
    p = get_provider("sarvam:sarvam-105b", Config())
    assert p.base_url == "https://api.sarvam.ai/v1"
    assert p.headers()["api-subscription-key"] == "k"
    assert "stream_options" not in p.payload([], [], 100)
    monkeypatch.setenv("AZURE_OPENAI_API_KEY", "az")
    monkeypatch.setenv("OPENDIVE_AZURE_BASE_URL", "https://me.openai.azure.com/openai/v1")
    a = get_provider("azure:my-deployment", Config())
    assert a.headers() == {"content-type": "application/json", "api-key": "az"}


# --------------------------------------------------------------- file tree
def test_filetree_builds_searches_and_lists(tmp_path):
    root = tmp_path / "Documents"
    (root / "resumes").mkdir(parents=True)
    (root / "resumes" / "Harsh Resume 2026.pdf").write_text("x")
    (root / "node_modules").mkdir()
    (root / "node_modules" / "junk.pdf").write_text("x")
    (root / "notes.txt").write_text("x")
    tree = FileTree(tmp_path / "data", roots=[root])
    data = tree.load()
    assert (tmp_path / "data" / "filetree.json").is_file()
    assert str(root / "node_modules") not in data["folders"]
    hits = tree.search("resume pdf")
    assert hits == [str(root / "resumes" / "Harsh Resume 2026.pdf")]
    assert tree.search("*.pdf") == hits
    assert "resumes/" in tree.listing(str(root))
    assert "2 folders" not in tree.summary() and "1 folders" in tree.summary()


def test_filetree_respects_entry_limit(tmp_path):
    for i in range(30):
        (tmp_path / f"f{i}.txt").write_text("x")
    assert build([tmp_path], max_entries=10)["truncated"] is True


# ------------------------------------------------------------- agent loop
class ScriptedModel:
    """Replies with one scripted text per turn and records what it was sent."""

    def __init__(self, replies):
        self.replies = list(replies)
        self.seen = []

    async def stream(self, messages, *, images=(), tools=(), max_tokens=800):
        self.seen.append(list(messages))
        yield self.replies.pop(0)


def _agent(tmp_path, replies, confirm=True):
    said, asked = [], []
    hooks = Hooks(confirm=lambda q: asked.append(q) or confirm, say=said.append)
    tree = FileTree(tmp_path / "data", roots=[tmp_path])
    model = ScriptedModel(replies)
    return (
        DoAgent(model, hooks, str(tmp_path / "data"), language="hi", cwd=str(tmp_path), tree=tree),
        model,
        said,
        asked,
    )


def test_agent_runs_shell_and_finishes(tmp_path):
    py = sys.executable.replace("\\", "/")
    cmd = (
        f"& \"{py}\" -c \"open('hello.py','w').write('print(1)')\""
        if sys.platform == "win32"
        else f"\"{py}\" -c \"open('hello.py','w').write('print(1)')\""
    )
    reply1 = "run " + json.dumps(cmd)
    agent, model, said, asked = _agent(tmp_path, [reply1, 'done "hello.py बना दी"'])
    out = asyncio.run(agent.run("Desktop par hello.py banao"))
    assert out.done and out.summary == "hello.py बना दी"
    assert (tmp_path / "hello.py").read_text() == "print(1)"
    assert said == ["hello.py बना दी"] and asked == []
    system = model.seen[0][0].content
    assert "Hindi" in system and "agent-browser" in system
    assert "exit 0" in model.seen[1][-1].content


def test_agent_asks_before_deleting_and_respects_no(tmp_path):
    victim = tmp_path / "keep.txt"
    victim.write_text("x")
    reply = 'run "rm keep.txt"' if sys.platform != "win32" else 'run "Remove-Item keep.txt"'
    agent, model, said, asked = _agent(tmp_path, [reply, 'done "ok"'], confirm=False)
    out = asyncio.run(agent.run("delete keep.txt"))
    assert out.done and victim.exists() and len(asked) == 1
    assert "the user said no" in model.seen[1][-1].content


def test_agent_find_and_gui_fallback(tmp_path):
    (tmp_path / "invoice-march.pdf").write_text("x")
    agent, model, said, asked = _agent(tmp_path, ['find "invoice"\ngui "click the blue button"', 'done "found"'])
    out = asyncio.run(agent.run("find my invoice"))
    result = model.seen[1][-1].content
    assert out.done and "invoice-march.pdf" in result and "screen agent is not available" in result


def test_agent_stops_at_turn_limit(tmp_path):
    agent, model, said, asked = _agent(tmp_path, ["thinking...", "still thinking"])
    agent.max_turns = 2
    out = asyncio.run(agent.run("x"))
    assert not out.done and out.turns == 2


def test_browser_missing_says_how_to_install(monkeypatch):
    from opendive.hands import browser

    monkeypatch.setattr(browser, "find_binary", lambda: None)
    res = browser.run(["open", "example.com"])
    assert res.code == 127 and "npm install -g agent-browser" in res.output


def test_app_catalog_lookup():
    from opendive.hands import apps

    assert apps.lookup("soffice").name == "libreoffice"
    assert apps.lookup("Godot").name == "godot"
    res = apps.run("nope", [])
    assert res.code == 2


@pytest.mark.parametrize(
    "task, expected",
    [
        ("Desktop par file banao", "hi"),
        ("MUJHE weather batao!", "hi"),
        ("Oka file create cheyyi", "te"),
        ("Oru file uruvakku", "ta"),
        ("File create maadi", "kn"),
        ("File create cheyyuka", "ml"),
        ("File banva", "mr"),
        ("File banan korun", "bn"),
        ("File banavo", "gu"),
        ("Mainu file banaao", "pa"),
        ("File banantu", "or"),
        ("Open the desktop folder", ""),
        ("Create a Python file", ""),
        ("Show me a horse's mane", ""),
        ("Find the phrase joie de vivre", ""),
        ("", ""),
        ("12345", ""),
        ("banao cheyyi", ""),
        ("ban aobanao", ""),
        ("என் கோப்புகளை காட்டு banao", "ta"),
    ],
)
def test_guess_language_romanized(task, expected):
    assert guess_language(task) == expected


@pytest.mark.parametrize(
    "task, configured, expected, spoken",
    [
        ("Desktop par file banao", "", "hi", "hi"),
        ("File create cheyyi", "", "te", "te"),
        ("Open the browser", "", "", "en"),
        ("Desktop par file banao", "ta", "ta", "ta"),
    ],
)
def test_typed_task_reply_language(tmp_path, task, configured, expected, spoken):
    from argparse import Namespace
    from opendive.do_cli import cmd_do

    cfg = Config()
    cfg.stt_language = configured

    args = Namespace(
        task=[task],
        voice=False,
        voice_file=None,
        speak=True,
        quiet=True,
        no_gui=True,
        cwd=str(tmp_path),
        max_turns=1,
    )

    model = ScriptedModel(['done "Task completed"'])
    with (
        patch("opendive.providers.get_provider", return_value=model),
        patch.object(agent_mod, "FileTree", return_value=FileTree(str(tmp_path), roots=[tmp_path])),
        patch.object(agent_mod.apps, "installed", return_value={}),
        patch.object(agent_mod.browser, "available", return_value=False),
        patch.object(tts, "speak", return_value=True) as speak,
    ):
        assert cmd_do(args, cfg) == 0

    speak.assert_called_once_with("Task completed", spoken, cfg)
    system = model.seen[0][0].content
    language = agent_mod.language_name(expected) if expected else "the language the user writes in"
    assert f"Write every say, ask and done text in {language}." in system
