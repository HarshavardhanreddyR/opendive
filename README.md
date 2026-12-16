<h1 align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/opendive-logo-dark.png">
    <source media="(prefers-color-scheme: light)" srcset="assets/opendive-logo-light.png">
    <img src="assets/opendive-logo-light.png" alt="Opendive" width="320">
  </picture>
</h1>

<p align="center">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-blue" alt="License: MIT"></a>
  <img src="https://img.shields.io/badge/python-3.11%2B-blue?logo=python&logoColor=white" alt="Python 3.11 or later">
  <img src="https://img.shields.io/badge/platforms-Windows%20%7C%20macOS%20%7C%20Linux-555" alt="Windows, macOS and Linux">
  <img src="https://img.shields.io/badge/languages-22%20Indian%20%2B%20English-orange" alt="22 Indian languages and English">
</p>

<p align="center"><b>Speak in your language. Your computer does the rest.</b></p>

<p align="center">
  <img src="assets/opendive-hook-talk-small.gif" alt="Opendive in motion: you say what you want, and the Opendive companion flies to the right spot on screen and does it." width="420">
</p>

Opendive is an open-source voice agent for your computer. You say what you want, in Hindi, Tamil, Bengali, Hinglish or any of the 22 scheduled Indian languages, or in English, and it does the task: makes the file, moves the photos, converts the document, fills the web form. Then it tells you what it did, in your language.

It is built for people who are not technical. They never see a terminal, a command or a model name. Under the hood Opendive does as much as it can through the command line and the browser's text, because that is far faster and cheaper than looking at screenshots, and it moves the mouse only when nothing else can do the job.

It works with any AI model: Sarvam, Gemini, Claude, GPT, DeepSeek, Kimi, Mistral, Grok, MiniMax, models on Azure or Amazon Bedrock, anything on OpenRouter, or a free model running on your own computer with Ollama.

> **Status: early preview (v0.1).** The pieces below marked *preview* have tests but have not been used much by real people yet. Expect rough edges, and please [open an issue](https://github.com/harshbopaliya/opendive/issues) when something breaks.

## What works today

| Part | Status | Where |
|---|---|---|
| `opendive do`: say or type a task, the agent does it with the shell, app CLIs and the browser | preview | `src/opendive/hands/` |
| Speech in all 22 scheduled Indian languages, Hinglish and English (Sarvam) | preview | `src/opendive/audio/stt.py` |
| Spoken replies in 11 Indian languages and English (Sarvam) | preview | `src/opendive/audio/tts.py` |
| 20+ model providers, cloud and local | works | `src/opendive/providers/` |
| Screen agent that sees the screen and clicks and types (`opendive run`) | works on macOS, preview on Windows and Linux | `src/opendive/brain/` |
| Menu-bar app with push to talk and an on-screen companion | macOS 14+ | `app/` |
| Windows and Linux clients for the screen agent | preview | `clients/` |
| MCP server, so other agents (Claude Code, Codex, Cursor) can use Opendive | works | `src/opendive/mcp/` |

Planned work is listed under [Roadmap and open issues](#roadmap-and-open-issues).

## Quick start

Python 3.11 or later, on Windows, macOS or Linux:

```bash
git clone https://github.com/harshbopaliya/opendive && cd opendive
python -m venv .venv
source .venv/bin/activate           # Windows PowerShell: .venv\Scripts\Activate.ps1
pip install -e ".[voice]"
```

Set a key for Indian-language speech and one for a model (any model from [the table below](#models) works):

```bash
export SARVAM_API_KEY=...           # https://dashboard.sarvam.ai  (PowerShell: $env:SARVAM_API_KEY="...")
export GEMINI_API_KEY=...
```

Then ask:

```bash
opendive do --provider gemini:gemini-3.5-flash "मेरे Downloads के सारे PDF एक नए फ़ोल्डर में डाल दो"
opendive do --provider gemini:gemini-3.5-flash --voice --speak      # speak the task, hear the answer
opendive do --provider sarvam:sarvam-105b "Desktop par hello.py banao jo Namaste print kare"
opendive do --provider ollama:qwen3 "convert report.docx in Documents to PDF"   # free, offline model
```

To let it use websites, install [agent-browser](https://github.com/vercel-labs/agent-browser) once:

```bash
npm install -g agent-browser && agent-browser install
```

No key yet? `opendive do --provider fake:demo "hi"` runs a scripted model with no network.

## How it works

```mermaid
flowchart LR
    U[You speak or type<br/>any of 22 languages] --> STT[Speech to text<br/>Sarvam saaras:v4]
    STT --> M[Planner model<br/>any provider]
    M -->|1. cheapest| SH[Shell<br/>files, folders, code]
    M -->|2.| APP[App CLIs<br/>LibreOffice, Godot, Blender...]
    M -->|3.| BR[Browser<br/>agent-browser, page as text]
    M -->|4. last resort| GUI[Screen agent<br/>sees and clicks]
    SH & APP & BR & GUI -->|results as text| M
    M --> R[Reply in your language<br/>text and voice]
```

**CLI first, screen last.** Most everyday tasks need only a shell and a browser. `opendive do` tries the cheapest way that can do the job, in this order:

1. **Shell commands** (PowerShell on Windows, sh on macOS and Linux) for files, folders, settings and code.
2. **An app's own command line** when the app has one. The catalog in `src/opendive/hands/apps.py` finds LibreOffice (convert and print documents), Godot, Blender, VS Code, Inkscape, GIMP, ffmpeg, ImageMagick, pandoc, 7-Zip, VLC, OBS, git, Python, Node, winget and Homebrew when they are installed.
3. **The browser** through [agent-browser](https://github.com/vercel-labs/agent-browser): the page comes back as text with a reference for each element, so the model clicks `@e3` instead of reading a screenshot.
4. **The screen agent** (`opendive run`), only for what none of the above can reach, such as content drawn inside an app with no command line.

Text results cost far fewer tokens than screenshots, so tasks finish faster and cost less. The user only sees the result: "make a Python program in that folder" and the program is there.

**It knows your folders.** A local index of your Desktop, Documents, Downloads and other common folders is saved in `~/.opendive/filetree.json` (refreshed every hour), so "my resume" or "the Godot project" is found with one lookup instead of listing folders one by one. The index stays on your computer; only the few matching paths go to the model.

**It asks first.** Shell commands that delete, overwrite, install or uninstall software, run code downloaded from the internet, change the registry or system settings, stop programs or publish wait for your yes. The model is also told to ask before anything that sends, posts, buys or pays. Answer `y`, `yes`, `haan` or `हाँ`.

## Indian languages

For Indian-language replies, the planner is instructed to use Indian numbering
(for example, 1.5 lakh and 2 crore) and DD/MM/YYYY dates (for example,
16/12/2026). Commands, paths and code retain their original formats.

| | Languages | How |
|---|---|---|
| Understanding your voice | All 22 scheduled languages: Assamese, Bengali, Bodo, Dogri, Gujarati, Hindi, Kannada, Kashmiri, Konkani, Maithili, Malayalam, Manipuri, Marathi, Nepali, Odia, Punjabi, Sanskrit, Santali, Sindhi, Tamil, Telugu, Urdu, plus English and mixed speech such as Hinglish | `sarvam:saaras:v4` (default when `SARVAM_API_KEY` is set), up to 30 seconds per request |
| Typing | Any language the model reads; the script of what you type picks the reply language | the planner model |
| Speaking the reply (`--speak`) | Bengali, English, Gujarati, Hindi, Kannada, Malayalam, Marathi, Odia, Punjabi, Tamil, Telugu | Sarvam Bulbul; other languages are printed only |

Options: `--stt-language ta` fixes the spoken language instead of detecting it. `OPENDIVE_SARVAM_MODE=codemix` keeps Hinglish as spoken (also `translit`, `verbatim`, `translate`). `OPENDIVE_SARVAM_SPEAKER` and `OPENDIVE_SARVAM_TTS_MODEL` pick the voice.

Small offline models (Ollama) understand Indian languages less well than large cloud models. For the best results in a less common language, pick a large model or `sarvam:sarvam-105b`.

## Models

One `vendor:model` string picks the model, with `--provider` or `provider = "..."` in `~/.config/opendive/config.toml`. Keys are read from environment variables when needed and never written to disk.

| Vendor | Example | Key |
|---|---|---|
| Sarvam | `sarvam:sarvam-105b` | `SARVAM_API_KEY` |
| Google Gemini | `gemini:gemini-3.5-flash` | `GEMINI_API_KEY` |
| Anthropic Claude | `anthropic:claude-sonnet-5-5` | `ANTHROPIC_API_KEY` |
| OpenAI | `openai:<model>` | `OPENAI_API_KEY` |
| Azure OpenAI / AI Foundry | `azure:<deployment name>` | `AZURE_OPENAI_API_KEY` and `OPENDIVE_AZURE_BASE_URL` (`https://NAME.openai.azure.com/openai/v1`) |
| Amazon Bedrock | `bedrock:<model id>` | `AWS_BEARER_TOKEN_BEDROCK`; another region with `OPENDIVE_BEDROCK_BASE_URL` |
| DeepSeek | `deepseek:deepseek-flash` | `DEEPSEEK_API_KEY` |
| Mistral | `mistral:mistral-large-latest` | `MISTRAL_API_KEY` |
| Kimi (Moonshot) | `kimi:<model>` | `MOONSHOT_API_KEY` |
| MiniMax | `minimax:<model>` | `MINIMAX_API_KEY` |
| Grok (xAI) | `grok:<model>` | `XAI_API_KEY` |
| Groq, Together, Fireworks | `groq:<model>`, `together:<model>`, `fireworks:<model>` | `GROQ_API_KEY`, `TOGETHER_API_KEY`, `FIREWORKS_API_KEY` |
| OpenRouter (hundreds of models) | `openrouter:<vendor>/<model>` | `OPENROUTER_API_KEY` |
| Vercel AI Gateway | `vercel:<vendor>/<model>` | `AI_GATEWAY_API_KEY` |
| Your ChatGPT plan (through the Codex CLI) | `chatgpt:` | none: `codex login` |
| On your computer: Ollama, LM Studio, vLLM | `ollama:qwen3` | none |

Model names change often, so check each provider's current list (`opendive models --provider openrouter` lists OpenRouter's). The screen agent needs a model that reads images; `opendive do` works with text-only models too. Google Vertex AI is on the roadmap; until then use the Gemini API or OpenRouter.

`opendive doctor --ping` sends a tiny request to each provider you have a key for (this may cost a little).

## The screen agent and the macOS app

`opendive do` hands work to the screen agent when the command line and the browser cannot reach it. The screen agent can also be used on its own: it streams your screen and voice to the model, starts acting while you are still talking, and posts real mouse and keyboard input.

### Install the macOS app

macOS 14 or later. There is no packaged release yet, so build the app from source. Windows and Linux use the command line and the preview clients in `clients/`.

From source (needs the Command Line Tools, `xcode-select --install`, no Xcode, and Python 3.11+ or [uv](https://docs.astral.sh/uv/)):

```bash
git clone https://github.com/harshbopaliya/opendive && cd opendive
make app                      # Python brain in .venv + Opendive.app, one command
open app/build/Opendive.app
```

The app is not signed with an Apple Developer ID yet. If macOS blocks the first open, open System Settings > Privacy & Security and click **Open Anyway** once.

The app starts its own brain. Onboarding asks for three permissions, lets you pick a model and paste its key (saved in your login Keychain), tells you plainly what it will send and to whom (see [What leaves your computer](#what-leaves-your-computer)), then runs a **dry run**: Opendive plans steps on your real screen and shows where it would act, and clicks nothing. No key yet? Pick **Demo**, a scripted model that needs no key and no network.

To try the same demo from the command line, run `opendive run --provider fake:demo --decider local --text hi`. If the demo's usual click falls outside the screenshot, it uses the center instead.

Terminal only, no app:

```bash
make demo                     # scripted dry run, no key needed
make doctor                   # what is missing, and how to fix it, in plain words
```

To test provider access, run `opendive doctor --ping`. This sends a short text request to each
supported provider with a key and may incur charges. It uses your configured model for a matching
text provider and defaults for the others. To test just one model, use
`opendive doctor --ping --ping-spec gemini:YOUR_MODEL_ID`. A ping that returns no text within
20 tokens is inconclusive about model access and appears as a failed check.

### How the screen agent works

<p align="center">
  <img src="assets/opendive-feature-how-it-works.png" alt="How Opendive works: the screen stream and voice feed a planner model that writes one command per line, a fast decision model answers quick questions, each line passes a safety gate and goes to the executor on your Mac, and fresh frames flow back. Esc twice stops everything; touching the mouse or keyboard pauses it.">
</p>

```mermaid
flowchart LR
    S[Screen stream<br/>change-gated, timestamped] --> P
    V[Voice<br/>partial transcripts] --> D
    D{Decision model<br/>for me? done? risky?} --> P
    P[Planner model<br/>one command per line] -->|each line as it is written| G
    D --> G
    G[Safety gate<br/>rules, risk, confirmation] --> E[Executor<br/>mouse and keyboard]
    E --> M[Your Mac]
    M -->|fresh frames| S
    U[You: Esc twice,<br/>mouse or keyboard] -.->|stop or pause| E
```

### Screen agent features

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/opendive-readme-hero-dark.png">
    <source media="(prefers-color-scheme: light)" srcset="assets/opendive-readme-hero-light.png">
    <img src="assets/opendive-readme-hero-light.png" alt="Talk, it clicks. A spoken request, &quot;Find Jev in Directory&quot;, and the Opendive cursor moving to the search field of a contacts app on a Mac.">
  </picture>
</p>

- **Native macOS app.** A menu-bar app with push to talk (hold the talk shortcut, ⌃Space by default), an on-screen companion that shows where it is about to act, and four input modes: Dry-run, Background (works inside another app while your pointer stays put), Drive, and Guide (explains, points and draws, never acts). See [The macOS app](#the-macos-app).
- **Spoken replies, off by default.** Answers are written on screen. Turn on Speak replies (Settings > Voice) and every reply is spoken as it arrives, on your Mac with no key and no network. An OpenAI voice is optional. The talk shortcut (⌃Space by default) or Esc stops it at once.
- **Any model.** One `vendor:model` string picks the planner: OpenAI, Anthropic, Gemini, OpenRouter, Ollama, LM Studio, vLLM or any OpenAI-compatible server. Or your ChatGPT plan, with no API key, through the Codex CLI you already signed in with. No vendor SDKs; every adapter is a thin HTTP client.
- **Continuous screen.** ScreenCaptureKit capture that only sends changed frames, downscaled and timestamped. Retina and multi-display aware. Hide any app from capture with `--exclude-app <bundle id>`.
- **Voice in.** Live microphone or a WAV file. Partial transcripts are checked while you speak, and the agent starts as soon as the request is complete.
- **Voice that stays on your Mac.** `--stt whisper-local` (Settings > Voice > "Voice stays on this Mac") turns speech into text on a local Whisper server on 127.0.0.1; other hosts, redirects and proxies are refused. See [Voice that stays on your Mac](#voice-that-stays-on-your-mac).
- **Speak your language.** `--stt sarvam:saaras:v4` understands all 22 scheduled Indian languages; `--stt-language hi` (or ta, bn, es, fr, ...) goes to speech-to-text and tells the planner how to read you; commands stay English.
- **Instant commands, no model.** "Scroll down", "next tab", "zoom in", "press cmd+t", "click", "type hello", "open Safari", and "again" or "a little more" after a scroll run in about a millisecond with no model call and no key, through the same safety gate and mode as everything else. Anything else goes to the model. See [Command grammar](#command-grammar).
- **Commands run as they stream.** The planner writes one command per line (`click`, `type`, `press`, `drag`, `scroll`, ...) and each line runs the moment it is complete.
- **Fast decision model.** Bounded questions (is this speech for me, is the step done, is this action risky, is the plan stale) go to a typed decision backend: OpenAI Decisions, structured output from any provider, TypeSafe, or an offline heuristic.
- **Realtime and computer-use models.** OpenAI Realtime, Gemini Live and Gemini Computer Use are supported providers.
- **Live mode (preview).** An always-on voice and screen session: one realtime model hears you, watches the screen and acts through tools while you talk. See [Live mode](#live-mode-preview).
- **Six clocks.** Every action logs observation, transport, inference, dispatch, app response and feedback time to local JSONL. `opendive replay` prints the table; `opendive bench` measures capture and provider latency.
- **MCP server.** `opendive mcp` lets other agents (Claude Code, Codex, Cursor) watch the screen, start tasks and send commands through the same safety gate. See [Use it from other agents](#use-it-from-other-agents-mcp).
- **Brain server.** `opendive serve` runs the planner, decision model, safety gate and task list behind a local WebSocket. The macOS app streams frames and audio to it.
- **Out of your way.** The app acts in Background mode by default and asks only before sending, deleting, paying or entering a password. Esc twice stops everything. The command line stays dry-run unless you pass `--live`. See [Safety](#safety).

### Command line

`make app` (or `make brain-only` to skip the app) puts the `opendive` command in `.venv`. To install by hand instead:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"            # add ,voice for the microphone: ".[dev,voice]"
```

Grant Screen Recording, Accessibility and Input Monitoring to the terminal you run it from, then check your setup. `doctor` shows permissions, which API keys it can see (names only, never values), the selected model and whether its key is available (here, and in the app), and which models answer, then lists what to fix in plain words, with the exact System Settings page to open:

```bash
opendive doctor
```

Dry run on your real screen. It prints the commands and the OS events they would cause, and injects nothing:

```bash
export OPENROUTER_API_KEY=...       # and OPENAI_API_KEY for the decision model
opendive run --dry-run --text "search for Jev in the browser" \
  --provider openrouter:anthropic/claude-haiku-5.5 --decider openai:gpt-6-luna
```

When the dry run looks right, go live. Opendive asks you to confirm first. Press **Esc twice** within one second to stop everything; touching the mouse or keyboard pauses the agent.

```bash
opendive run --live --text "search for Jev in the browser" \
  --provider openrouter:anthropic/claude-haiku-5.5 --decider openai:gpt-6-luna
```

Talk instead of typing:

```bash
opendive run --voice --provider gemini:gemini-3.1-flash-lite           # microphone
opendive run --voice-file hello.wav --provider gemini:gemini-3.1-flash-lite
opendive run --voice-file hola.wav --stt whisper-local --stt-language es   # voice stays on this Mac (below)
opendive replay runs/                                                  # timing table of the last run
```

#### Voice that stays on your Mac

`--stt whisper-local` (in the app: Settings > Voice > "Voice stays on this Mac") turns speech into text on a Whisper server on this Mac. Opendive sends the audio only to a literal loopback address (127.0.0.1 or ::1), never follows a redirect, ignores proxy settings for this call and sends no key. Live mode is refused while it is on, because Live streams the microphone to its model. The text of your request still goes to the model you picked. No model is bundled; install the server once (tested with whisper.cpp v1.9.5, commit `d1be6fde11ac6e0407606b4e42fe72d34add8037`):

```bash
git clone --depth 1 --branch v1.9.5 https://github.com/ggml-org/whisper.cpp
cmake -S whisper.cpp -B whisper.cpp/build -DCMAKE_BUILD_TYPE=Release -DWHISPER_BUILD_SERVER=ON -DWHISPER_SDL2=OFF -DWHISPER_CURL=OFF
cmake --build whisper.cpp/build -j 8 --target whisper-server
curl -L --fail -o whisper.cpp/models/ggml-base.bin \
  https://huggingface.co/ggerganov/whisper.cpp/resolve/5359861c739e955e79d9a303bcbc70fb988958b1/ggml-base.bin
shasum -a 256 whisper.cpp/models/ggml-base.bin   # 60ed5bc3dd14eea856493d334349b405782ddcaf0028d4b5df4088345fba2efe
whisper.cpp/build/bin/whisper-server --host 127.0.0.1 --port 8178 \
  --inference-path /v1/audio/transcriptions -l auto -m whisper.cpp/models/ggml-base.bin
opendive doctor --stt whisper-local --stt-language es   # does the local server answer?
```

Use a multilingual model (not `.en`) for other languages, and `-l auto` (the server's own default is English). Another port: `OPENDIVE_WHISPER_LOCAL_BASE_URL=http://127.0.0.1:PORT/v1`. `--stt-language` takes an ISO 639-1 code (`es`, `fr`, `de`, `pt-BR`, `ar`, `hi`, `zh`, `ja`, `ko`, `ru` ...).

Per-app notes are instructions the model follows in one app only. They are sent with a request only while that app is the target app or in front, never for other apps, and they never turn confirmations off. Up to 10 apps, 5 notes each; stored in `~/.opendive/app-notes.json`. In the app: Settings > Privacy > Notes for one app, which lists the apps that are running under the names your Mac gives them (so on a French Mac, Mail is Courrier). Set `app_notes = false` in the config to never send them:

```bash
opendive notes add Mail "Sign emails with 'Best, Sam'"
opendive notes                                                         # list them
opendive notes remove Mail                                             # or: opendive notes clear
```

### Live mode (preview)

Live mode keeps one realtime multimodal model connected: it hears you continuously, sees the screen as it changes (about one frame per second while you talk, fewer when idle) and acts through tool calls while you are still speaking. It is separate from the `--live` flag, which only turns off dry-run.

- **Tools.** `act` runs command lines, `find` resolves a described target from the target app's accessibility tree first and falls back to a grounding model, `check` asks the decision model whether something is done, `say` shows text in the speech bubble, and `task` hands longer multi-step work to the regular planner.
- **Same safety.** Every action goes through the same gate as the rest of Opendive: confirmation for sends, deletes, payments and credentials, the Dry-run, Background and Drive modes, and Esc twice. Raw coordinates are only accepted near something `find` returned.
- **Privacy.** Live streams your voice and the whole screen to the Live model while it is on. In Private mode only the app you pick is captured and read: accessibility lookups read that app only and anything outside its windows is masked out of the frames. Password field values are never read in either mode.
- **Providers.** `live_provider` in `opendive.toml`: `gemini-live:<model>` (default) or `openai-realtime:<model>`. `qwen:<model>` (Qwen Omni realtime) is experimental and untested: the CLI can use it, the app never offers it. `fake:fixture` runs offline for tests.

Turn it on with **Live** in the app's popover, or headless with `app/build/opendive-client connect --target-app FixtureApp --mode background --live`. `opendive bench live` compares Live mode with the planner loop on `FixtureApp`. It reports the runs, success rate, and median and p95 latencies. For the first action it also splits the time into capture to model response, model response to input posted, and posted to result back. Add `--clients headless,overlay` to run the same requests with the companion overlay the app shows. Every run, failures included, goes to `results.json`.

Live mode is a preview. Results with real models are still being measured, and the OpenAI Realtime backend has not been run against the live API yet.

### The macOS app

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/opendive-app-popover-dark.png">
    <source media="(prefers-color-scheme: light)" srcset="assets/opendive-app-popover-light.png">
    <img src="assets/opendive-app-popover-light.png" alt="The Opendive menu-bar popover: a field to ask Opendive to do something with a Control-Space hint, the Dry-run, Background and Drive mode switch, and a running task, Search for Jev, with its finished steps, a Press Search step waiting 3 seconds, and a Stop button." width="360">
  </picture>
  <img src="assets/opendive-app-onboarding-light.png" alt="Opendive onboarding, step 4 of 6: Pick a model, with a provider menu, the model name, a field to paste the key into the Keychain, and a link to use the Demo model instead." width="440">
</p>

Opendive for Mac is a menu-bar app in `app/` (Swift, macOS 14 or later). It captures the screen, streams it with your voice to the Opendive brain, and runs the brain's commands. Build it with the Command Line Tools; Xcode is not needed.

```bash
make app                             # .venv brain + app/build/Opendive.app, ad-hoc signed
make app-debug                       # same with a faster debug build
```

Every ad-hoc build has a new signature, and macOS ties Screen Recording, Accessibility, Input Monitoring and Microphone to it, so after a rebuild those permissions quietly stop working (System Settings still shows them on, for the old build). If you rebuild often, use `make app-stable`: it creates a self-signed signing identity in its own keychain on the first run (`app/scripts/local-identity.sh`) and signs every later build with it, so the permissions you grant once are kept. The identity stays on your Mac and is not a Developer ID. Switching an existing install from ad-hoc to `make app-stable` needs one last round of granting.

When nothing answers at the brain URL (`ws://127.0.0.1:8765/v1/session` by default), the app starts the brain from this folder's `.venv` (or with `uv run`) using the model you picked, and stops it when you quit. The key you paste in onboarding or Settings is stored in your login Keychain and handed only to that brain process, as its environment: never over the network, never to files or logs. Saving a key or picking another model restarts that brain, so a pasted key works right away. If something is missing, the popover says what to run. The brain's log is `~/Library/Logs/Opendive/brain.log`.

To run the brain yourself (another port, a remote machine, your own keys from the environment), start it first and the app uses it as is, or turn off "Start the brain automatically" in Settings. Keys saved in the app are not sent to a brain you started; export them before `opendive serve`:

```bash
opendive serve --provider openrouter:anthropic/claude-haiku-5.5 --decider openai:gpt-6-luna
```

**Talk: hold ⌃Space** (Control and Space) from any app, and let go when you are done. The default is ⌃⇧Space (Control+Shift+Space) on a Mac with more than one keyboard layout, because macOS switches the input source on ⌃Space there. Or type in the popover. The shortcut is shown on the last onboarding screen, under the popover's ask field and in Settings > Shortcuts. Before you have a model key, try an instant command such as "scroll down" from the onboarding dry run.

If short push-to-talk clips are transcribed in the wrong language, add an ISO 639-1 language code (such as `fr` for French or `zh` for Chinese) at the top level of the brain's `~/.config/opendive/config.toml`:

```toml
stt_language = "fr"
```

Restart the brain for the change to take effect (quit and reopen the app if it starts the brain for you). For a brain you start yourself, you can also set `OPENDIVE_STT_LANGUAGE=fr`. The code goes to speech-to-text (OpenAI, Groq, a compatible server, whisper-local or Gemini) and tells the planner how to read you; Live mode detects the language itself. Leave it unset or empty to keep automatic language detection.

The on-device Canary model uses this setting for English (`en`), French (`fr`), German (`de`) and Spanish (`es`). With `auto` or another language, Canary keeps its usual language preference. On-device Parakeet and Whisper still detect the language themselves.

**Permissions.** Onboarding walks you through each one and opens the right System Settings page.

| Permission | Why |
|---|---|
| Screen Recording | frames for the model |
| Accessibility | pressing buttons, focusing fields and inserting text; posting input; noticing when you touch the mouse or keyboard |
| Microphone | push to talk, open only while the talk shortcut (⌃Space by default) is held |
| Input Monitoring | only if macOS refuses the listen-only input tap without it |

If screen capture cannot start, the overlay says why. Check Screen Recording for Opendive under System Settings > Privacy & Security; after granting it, quit and reopen Opendive, since macOS applies the permission only to a new launch. In Private mode, select an app and keep its window visible on the current desktop, then reconnect. Private mode never falls back to sharing your whole display.

**Four modes.** Pick one in the popover.

<p align="center">
  <img src="assets/opendive-feature-modes.png" alt="Three modes. Dry-run shows what it would do and clicks nothing. Background works inside the target app and your pointer never moves. Drive uses your real mouse and keyboard, and you move to take over. Esc twice stops everything.">
</p>

| Mode | What it does | Your pointer | When you touch the mouse or keyboard |
|---|---|---|---|
| Dry-run | Plans the input and shows the companion at the target. Posts nothing. | untouched | the current command stops |
| Background (app default) | Acts in the app it is working on through Accessibility (press, focus, insert text), else sends input to that app only. Another app can stay in front. | never moves | nothing: keep working in other apps |
| Drive | Uses the real mouse and keyboard, like a person. Needs "Allow Drive mode" in Settings. | moves | you take over: the command stops and held keys and buttons are released |
| Guide | Answers "how do I...?" out loud, then flies the companion to the right spot with a label and can circle, highlight or draw an arrow. Never clicks or types: the app refuses every acting command in this mode. | never moves | nothing: you are meant to follow along |

In Drive and Dry-run, moving the mouse or typing can interrupt a request while the model is still planning. Use the confirmation prompt normally when Opendive asks for approval.

In every mode, **Esc twice** within one second stops everything. Actions that need your confirmation show a countdown pill with Cancel and Now:

<p align="center">
  <img src="assets/opendive-app-confirm-light.png" alt="A confirmation pill over a Directory window: Press Search in 30 seconds, with Cancel and Now buttons, while the paused Opendive companion waits on the Search button." width="600">
</p>

The companion shows what Opendive is doing at a glance:

<p align="center">
  <img src="assets/opendive-app-states-dark.png" alt="The Opendive companion in seven states: Idle follows your cursor, Listening shows rings that follow your voice, Thinking shimmers, Working flies and leaves a trail, Paused is amber and still, Error shakes once with a plain message, Done has landed and verified.">
</p>

In Background mode, Opendive checks that Cmd+A selected the entire text field before replacing its contents.

Background mode is tested end to end against `FixtureApp`, a small test app in the package: Opendive typed into its search field and pressed Search, the result label read back "Results for Jev" through Accessibility, and the frontmost app stayed the same.

For scripts and CI there is a headless client with the same stack and no UI:

```bash
app/build/opendive-client doctor           # permissions, displays, keyboard layout
app/build/opendive-client connect --brain ws://127.0.0.1:8765 --mode background --target-app FixtureApp
```

Swift tests run offline (no capture, no microphone, no posted input; one test starts the brain from `.venv` on a free local port when it exists):

```bash
cd app && ./scripts/test.sh                # use this rather than plain `swift test` with only the Command Line Tools
```

### Screen agent models, decision models and speech-to-text

| Provider string | Uses |
|---|---|
| `openai:<model>` | OpenAI Responses API, streamed |
| `openai-realtime:<model>` | OpenAI Realtime over WebSocket |
| `anthropic:<model>` | Anthropic Messages API, streamed |
| `gemini:<model>` | Google Gemini, streamed |
| `gemini-live:<model>` | Gemini Live API (audio and frames in) |
| `gemini-computer-use:<model>` | Gemini Computer Use, actions converted to commands |
| `openrouter:<model id>` | any model on OpenRouter, e.g. `openrouter:anthropic/claude-haiku-5.5` |
| `deepseek:<model>` | DeepSeek Chat Completions, streamed with thinking off, e.g. `deepseek:deepseek-flash` (`deepseek-v4-pro` cannot read images) |
| `ollama:<model>`, `lmstudio:<model>`, `vllm:<model>`, `openai-compatible:<model>` | local or self-hosted servers |
| `chatgpt:` or `chatgpt:<model>` | your ChatGPT plan, no API key: runs the Codex CLI you installed and signed in with (`codex login`), locked down (no shell, apps, web search or MCP servers, read-only, ephemeral) to one tool that returns command lines. In the app: Settings > Models > Use my ChatGPT plan |

Decision models (`--decider`): `openai:gpt-6-luna` (OpenAI Decisions API), `structured:<provider string>` (JSON answers from any provider above), `jev` (TypeSafe), `jev:openrouter:typesafe/jev-1.14` (Jev through OpenRouter's Decisions API, same OpenRouter key as the planner), `nemotron` (NVIDIA Nemotron 3.5 Decision 8B on your own vLLM or SGLang server, no key, text only: frames are not sent, the safety gate keeps its offline check as a floor, a malformed or empty reply asks instead of running, and Live mode's `check` tool and MCP `decide` do not work; `OPENDIVE_NEMOTRON_BASE_URL`, default `http://127.0.0.1:8000/v1`), `local` (offline heuristics, used when no key is set).

With `run --voice`, Opendive keeps listening if speech-to-text fails or the decision model cannot tell whether you were addressing it. While waiting for the first request, it reports each kind of failure once and points you to `--stt` or `--decider`.

With `run --voice-file`, the decision model checks whether you were addressing Opendive. If the model gives no answer, Opendive skips that utterance and keeps listening. When the file ends without an accepted request, the command exits with code 3 if transcription or a decision failed, or code 1 for silence or background speech alone.

Speech-to-text (`--stt`) for push to talk: `openai:gpt-4o-mini-transcribe` by default, `deepseek:asr`, `gemini:<model>`, or on this computer, with no key (table below). `opendive serve` and the app use `deepseek:asr` by themselves when DeepSeek is the model and no OpenAI key is set.

| Model | Download | Notes |
|---|---|---|
| `parakeet:v3` | 670 MB | recommended, 25 European languages |
| `canary:180m-flash` | 580 MB | English, French, German or Spanish, selected with `stt_language` or your system preference |
| `whisper:small` | 250 MB | 99 languages, weaker on single words |
| `whisper:turbo` | 1.1 GB | 99 languages, slow on Intel Macs |

In the app, download and pick one in Settings > Voice. From the command line: `opendive speech-model install parakeet:v3`, then `opendive serve --stt parakeet:v3`. The speech engine (ONNX Runtime, about 121 MB) comes with Opendive.dmg; a source install adds it when its Python is 3.12 or 3.13 (`make app`, or `pip install -e '.[local-stt]'`). Nothing installs Python packages later: Settings > Voice only downloads the model. While a model here is in use, your voice stays on this Mac and Live mode stays off. Files come from Hugging Face, pinned to a revision and checked by SHA-256; a copy already downloaded by Handy is reused. After that, transcription is offline. Parakeet and Canary are by NVIDIA (CC BY 4.0), Whisper by OpenAI; the ONNX files are by istupakov and onnx-community.

To remove a downloaded model, run `opendive speech-model remove <model>`, for example `opendive speech-model remove parakeet:v3`. If Windows says a file is in use, close the program using the model and retry. The command prints `missing` once the model folder is gone.

Keys are read from environment variables (`OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, `GEMINI_API_KEY`, `OPENROUTER_API_KEY`, `DEEPSEEK_API_KEY`, ...) at call time and never written to disk. Use another variable name with `--key-env anthropic=MY_CLAUDE_KEY`. See `.env.example`.

Pointer lane (optional): with `OPENDIVE_POINTER=dexter` and `OPENDIVE_DEXTER_URL=ws://host:port/ws` pointing at a running Dexter-1 server, the planner can write `point "Click the \"Apply\" button"` and a small pointer model finds the target. The clicks, scrolls and drags it returns go through the same safety gate and modes. It only sees frames of the one app the client targets. On an M1 Pro (MLX) a step takes about 0.95 s; a 4090-class GPU is built for about 0.13 s. `opendive doctor` checks the connection. The instruction text and the app's frames go to that server: for a remote one use `wss://` or an SSH tunnel and set `DEXTER_SERVER_KEY` (server) and `OPENDIVE_DEXTER_KEY` (Opendive); `ws://` to another host is refused unless `OPENDIVE_DEXTER_ALLOW_CLEARTEXT=1`.

### Why it feels fast

- **Continuous screen, not screenshot turns.** Frames stream in as the screen changes, so the planner always sees a recent picture without waiting for a capture step.
- **Commands dispatched line by line.** The first click runs while the model is still writing the second line.
- **Quick judgments on a decision model.** Yes/no and pick-one questions go to a model built for them instead of the planner. On one screenshot, five typed judgments took 736 ms on the OpenAI Decisions API versus 2,619 ms to first text on the Responses API (single run, not a benchmark).
- **Risk checks overlap with streaming.** Each command is assessed as soon as its line arrives, so safety does not wait for the whole reply.

Measured from the end of speech to feedback, the first action and the first answer: [BENCHMARKS.md](BENCHMARKS.md). The benchmark runs offline with no model or network (`make bench-speed`), and the page is rendered from the committed raw runs.

### Command grammar

```
move X Y            click X Y [left|right|middle] [xN]     double X Y
drag X1 Y1 X2 Y2    scroll X Y DX DY                        type "text"
press KEY[+KEY]     hold KEY | release KEY                  wait MS
hold mouse [left|right|middle] | release mouse
inspect X Y W H     say "short spoken reply"                done "summary"
task add "..." | task activate ID | task done ID | note "..."
point "Click the \"Apply\" button"   (pointer lane, when configured)
press #N            type #N "text"      focus #N             (accessibility element N)
open "Safari"       open "Downloads"                        (open an app or a folder)
open "https://example.com"   open "mailto:hello@example.com"  (Mac app, web page or mail draft)
point X Y ["label"] | point #N ["label"]                     (Guide mode: show, never act)
circle X Y R        arrow X1 Y1 X2 Y2   highlight X Y W H    clear   (ink on the overlay)
```

**Instant commands.** These requests skip the model: the brain matches them first and sends the lines above through the same safety gate and mode.

| Say or type | Runs |
|---|---|
| scroll up / down [N], scroll down a bit | `scroll` at the pointer (push to talk) or the screen centre |
| next tab, previous tab | `press control+tab`, `press control+shift+tab` |
| zoom in, zoom out | `press cmd+=`, `press cmd+-` |
| press cmd+t, press return | `press ...` |
| click, double click, right click | at the pointer when you release the talk shortcut (⌃Space by default) |
| type hello, type "see you at 5, ok" | `type "..."` (quote text that reads like a task) |
| open Safari, open the Downloads folder | `open "..."`: Background opens without taking focus, Drive brings it forward, Dry-run only checks the name |
| open example.com, open github.com/trending | The Mac app adds `https://` to a bare domain and opens it in the default browser. Private mode requires the shared browser. |
| open mailto:hello@example.com?subject=Hello%20there | Start a draft in the default mail app. Only `subject` and `body` are supported. Private mode refuses mail drafts. |
| again, a little more | repeats the last scroll (or half of it) within 15 seconds |

On macOS, `open` can use an app's localized display name even when the Mac uses a different language. After trying filenames and running apps, Opendive checks names and bundle identifiers in the usual Applications folders. A translated name never wins over another app's filename, bundle identifier or Info.plist name. If several installed apps match at the same level, nothing opens: use the exact filename or the bundle identifier. In Private mode, `open` still opens only the shared app, whichever of its names you use.

Coordinates are screenshot pixels; the executor maps them to screen points. When the app limits itself to one target app, each turn also lists that app's accessibility elements as `#N`, and the model can act on an element by its number instead of guessing pixels. The app checks the element again right before acting and refuses if it changed.

For models that use a 0–1000 grid, Guide scales each point of a pen or marker stroke to the screenshot. It clips the bounds of boxes, highlights, ellipses and eraser marks to the frame. If both ends of a line or arrow land on one pixel, Guide rejects it.

## Use it from other agents (MCP)

`opendive mcp` serves MCP over stdio. For HTTP, set `OPENDIVE_MCP_TOKEN` to a random secret generated with `openssl rand -hex 32`, start `opendive mcp --http 127.0.0.1:8766`, and send `Authorization: Bearer <token>` on every request to `http://127.0.0.1:8766/mcp`. Put your provider keys in the environment the server starts in. If a client cannot find `opendive`, use the full path from `command -v opendive`.

Claude Code:

```bash
claude mcp add opendive -- opendive mcp
```

Codex (`~/.codex/config.toml`):

```toml
[mcp_servers.opendive]
command = "opendive"
args = ["mcp"]
```

Cursor (`.cursor/mcp.json`):

```json
{ "mcpServers": { "opendive": { "command": "opendive", "args": ["mcp"] } } }
```

Tools:

| Tool | What it does |
|---|---|
| `opendive_observe` | Latest screen frame plus label, mode and tasks |
| `opendive_run_task` | Start a task (`text`, `mode`, optional `provider` and `decider`); returns a task id |
| `opendive_task_status`, `opendive_tasks` | Follow one task or list them |
| `opendive_act` | Send command lines, validated and passed through the safety gate |
| `opendive_decide` | Ask the decision model typed questions about the current frame |
| `opendive_point` | Hand one mouse step (`Click the "Apply" button`) to the optional pointer lane |
| `opendive_stop` | Stop the planner and cancel pending commands |
| `opendive_set_mode` | Switch between `dry-run`, `background`, `drive` and `guide` while idle |

Run `opendive serve` with the app connected and the MCP server drives the app through the same brain. With no app connected, it captures the screen itself and runs in dry-run only.

## Opendive compared

| | Opendive | OpenAI Skydive | HeyClicky |
|---|---|---|---|
| Open source | Yes, MIT | No | No (an old MIT snapshot exists) |
| Indian languages | All 22 scheduled languages by voice (Sarvam) | Limited | Limited |
| How it acts | Shell and app CLIs first, browser as text, screen last | Screen | Screen |
| Models | Any: Sarvam, Gemini, Claude, GPT, DeepSeek, Kimi, Mistral, Grok, Azure, Bedrock, OpenRouter, local | OpenAI only | Chosen by the vendor |
| Platforms | `opendive do`: Windows, macOS, Linux. Screen agent: macOS; Windows and Linux in preview | macOS | macOS and Windows |
| Price | Free, you pay your model usage (or nothing with a local model) | ChatGPT Pro, from $100 a month | Free tier, $20 and $100 plans |

Details for other products as of December 2026.

## What leaves your computer

While Opendive runs, it streams your screen to the model you pick, like other screen agents. The first time, one screen says so before any frame is sent: "Opendive sends your screen, your voice and the text of the app you are using to <provider>, while it is running." You accept it once. While it is connected, the menu bar shows what goes where: "Screen → OpenAI" while it works for you, "Shared with OpenAI when you ask" while idle, and "OpenRouter (Google model)" when a router passes your request on.

| What | Whole screen (default) | Private mode (one app) |
|---|---|---|
| Screen frames | Every window on the display you use | That app's windows only, the rest black |
| Voice | While you hold the talk shortcut (⌃Space by default), or always while Live is on | Same |
| Accessibility text | The app being acted on; never password fields | That app only; never password fields |

| Who gets it | What | How often |
|---|---|---|
| Your model (OpenRouter, OpenAI, Anthropic, Google, DeepSeek, ...) | Newest frame, task, accessibility text, your notes for the app in use | Once per planning turn |
| Your model, with `opendive do` | The task, the output of the commands it ran (cut to a few thousand characters), a few matching paths from the folder index, the browser page as text. No screenshots unless it hands a step to the screen agent | Once per turn |
| Sarvam, if `SARVAM_API_KEY` is set | Your recorded voice (up to 30 s); with `--speak`, the reply text | Per spoken task; per reply |
| Live model (Google by default, or OpenAI) | Voice and screen | While Live is on: about 1 frame a second while you talk |
| DeepSeek, if it is your model, no OpenAI key is saved and no speech model on this Mac is selected | Push-to-talk audio | Per push to talk |
| OpenAI, if its key is saved | Push-to-talk audio, unless a speech model on this Mac is selected; the action and frame for the safety check | Per push to talk; per click or typed text |

A local model keeps it all on your Mac. Settings > Privacy switches between the whole screen and Private mode.

## Safety

Opendive acts for you and stays out of your way, and you can always stop it:

- **Background by default in the app.** It acts in your apps while your pointer stays put. Dry-run (plans, posts nothing) and Drive (real mouse and keyboard, its own opt-in in Settings) are one click away. The command line stays dry-run unless you pass `--live` and confirm.
- **`opendive do` asks before risky commands.** Deleting, overwriting, installing, running code from the internet, changing system settings or publishing waits for your yes, and the model must ask before sending, posting, buying or paying. Every command and its result is printed as it runs (hide them with `--quiet`); Ctrl+C stops it.
- **Asks only before what you cannot undo.** Sending a message or email, deleting, purchases and payments, and entering credentials ask first. Everything else runs without a prompt. Settings > Safety turns confirmations off entirely.
- **Esc twice stops everything.** Press it twice within one second; held keys are released. `--live` refuses to start if it cannot listen for this.
- **Your input wins.** In the CLI and in the app's Drive and Dry-run modes, moving the mouse or typing stops the agent. In Background mode you keep working in other apps while it acts, and Esc twice still stops it. With a gamepad, head pointer or other assistive pointer, set Settings > Safety > Pointer tolerance to Assistive: pointer drift no longer counts as taking over, while a deliberate move, a click or a key still does.
- **Passwords stay out.** Password and secure field values are never read or sent.
- **No telemetry.** Timing logs stay on your machine under `runs/`. Frames go only to the model providers you choose; use a local model if that is not acceptable.
- **MCP stays local.** HTTP binds to `127.0.0.1` and requires a bearer token. Anyone with the token can use the same brain and see screen images. Share it only with trusted clients.

Report vulnerabilities privately; see [SECURITY.md](SECURITY.md).

## FAQ

**Do I need an API key?** Not to try it: `--provider fake:demo` is a scripted model that runs offline, and a local model through Ollama needs no key. For real work, one key for any provider in [Models](#models) is enough; add `SARVAM_API_KEY` to speak Indian languages.

**Where do my keys go?** The app keeps them in your login Keychain and passes the ones the brain needs (your model's key, the Live model's key, and OpenAI's for voice) to the brain it starts, as environment variables of that one process. A brain you start yourself, and the command line, read your environment instead. Keys are never written to files or logs, and provider errors that echo a key back are scrubbed before they are shown or logged.

**What leaves my Mac?** Your whole screen while Opendive runs (or one app's windows in Private mode), your voice while you hold the talk shortcut (⌃Space by default) or while Live is on, and the text of the app you are using, sent to the providers you picked. See [What leaves your computer](#what-leaves-your-computer). There is no telemetry. Pick a local model if nothing should leave the machine.

**Will it take over my mouse?** Only in Drive mode, which you have to allow in Settings. Dry-run posts nothing, and Background acts in your apps while your pointer stays put. Esc twice stops everything in every mode.

**What does `network (cache write failed)` mean in `opendive models`?** The list is fresh, but Opendive could not save it for offline use. Check that the `catalog` folder under your configured `data_dir` is writable, then retry with `--refresh`.

**Do I need Xcode?** No. The Command Line Tools build and test everything.

**The app says it cannot find its brain.** Run `make app` in the Opendive folder (it records where the brain lives), then click Retry. `make doctor` explains anything else that is missing.

**Windows or Linux?** `opendive do` runs on Windows, macOS and Linux. The screen agent's app is macOS only for now; Windows and Linux clients are in `clients/` as a preview, built from source. There are no packaged installers yet.

**Which languages can I speak?** All 22 scheduled Indian languages, Hinglish and English, with a Sarvam key. Without one, the default speech-to-text understands Hindi and many world languages, but not all Indian ones.

**Is it free?** Opendive is free. You pay the model and speech provider you pick, or nothing with a model on your own computer (Ollama) and typed tasks.

## Roadmap and open issues

This is what we are building next. Each item is a good first issue or a bigger project; comment on the matching [GitHub issue](https://github.com/harshbopaliya/opendive/issues) or open one before you start, so two people do not build the same thing.

### Voice and languages
- [ ] **Spoken replies in all 22 languages.** Sarvam's voices cover 11; add a fallback voice for Assamese, Bodo, Dogri, Kashmiri, Konkani, Maithili, Manipuri, Nepali, Sanskrit, Santali, Sindhi and Urdu.
- [ ] **Translate for small models.** Before planning, translate the task to English with `sarvam-translate:v1` when the model is a small offline one, and translate the answer back.
- [ ] **Hands-free talk.** A wake word or a global push-to-talk key for `opendive do`, with voice activity detection instead of pressing Enter.
- [ ] **Answers in Indian numbering and dates** (lakh, crore, DD/MM/YYYY) in replies.
- [ ] **Offline Indian-language speech** with an on-device model, so voice never leaves the computer.

### The app for everyone
- [ ] **Windows app first.** A small floating mic button with a hotkey that runs `opendive do`, shows each step ("Opening Chrome... searching..."), and asks yes/no in a dialog instead of the terminal.
- [ ] **One-click installers** for Windows (signed MSI), macOS (notarized DMG) and Linux (AppImage), with keys saved in the system keychain.
- [ ] **First-run setup in your language**: pick a language, paste one key, try a sample task.
- [ ] **Android companion** to speak a task from the phone to the computer.

### Hands: CLI first, screen last
- [ ] **More app CLIs** in `src/opendive/hands/apps.py`: Microsoft Office through PowerShell COM, Tally, WhatsApp Desktop deep links, Photoshop scripting, OBS WebSocket, Zoom, and Indian government and banking tools where a CLI or API exists.
- [ ] **Settings without the GUI**: Wi-Fi, Bluetooth, volume, brightness, dark mode, default apps, through each OS's command line.
- [ ] **Smart pointing**: point at something and say "this one" or "open that", like Google's smart mouse, by combining the pointer position with the screen agent's element table.
- [ ] **Browser sign-ins**: reuse the user's own browser profile with agent-browser's `--auto-connect`, so sites where they are signed in just work.
- [ ] **Undo**: record what each command changed (files moved, created, renamed) and offer "undo the last task".
- [ ] **Hand back to the CLI**: when the screen agent finishes a step, return control to `opendive do` with a text summary instead of ending the task.
- [ ] **Smarter folder index**: watch for file changes instead of rebuilding every hour, and add file types and dates to searches ("PDFs from last week").

### Models
- [ ] **Google Vertex AI** with a service account or `gcloud` sign-in.
- [ ] **Native Amazon Bedrock** (Converse API with AWS credentials), for models that are not on Bedrock's OpenAI-compatible endpoint.
- [ ] **Pick the model for the user**: route short tasks to a small fast model and long ones to a large model, and fall back to another provider when one fails.
- [ ] **Usage and cost per task**, shown in rupees.

### Quality and safety
- [ ] **Real-world test suite**: 100 everyday tasks in 10 languages, run against several models, with success rate and cost published in `BENCHMARKS.md`.
- [ ] **CI on GitHub Actions** for Windows, macOS and Linux.
- [ ] **A safer shell**: run risky commands in a sandbox or a dry run first, and show the user a plain-language preview ("this will delete 3 files").
- [ ] **Accessibility**: screen-reader friendly output and voice-only use for people who cannot use a keyboard or mouse.

### Already done in v0.1
- [x] `opendive do`: shell, app CLIs, agent-browser and the screen agent as the last step
- [x] Speech in all 22 scheduled Indian languages with Sarvam, and spoken replies in 11
- [x] Sarvam, Azure, Bedrock, Mistral, Kimi, MiniMax, Grok, Groq, Together and Fireworks providers
- [x] Local JSON index of the user's folders
- [x] Confirmation before risky shell commands

## Contributing

Contributions are welcome, from first-timers too. The short version:

1. **Pick an issue** from the [open issues](https://github.com/harshbopaliya/opendive/issues) (new here? try a [`good first issue`](https://github.com/harshbopaliya/opendive/issues?q=is%3Aopen+label%3A%22good+first+issue%22)) and comment **"I'm picking this"** with a one-line plan, so nobody else builds the same thing. Unclaimed after 7 days without an update, it is free again.
2. **Fork the repo and create a feature branch** from the latest `main`, named `<type>/<issue>-<short-description>`, for example `feat/12-indian-number-format` or `fix/31-sarvam-timeout`. Never work on `main`.
3. **Make the change with offline tests**, and run `python -m pytest tests`.
4. **Open a pull request** to `main` with `Closes #<issue>` in the description and fill in the template: what changed, how you tested it.
5. **Respond to review**; the PR is squash-merged.

The full guide, with commit message style and the project's safety rules, is in [CONTRIBUTING.md](CONTRIBUTING.md).

## License

MIT. See [LICENSE](LICENSE). Third-party code and its notices are listed in [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

The optional pointer lane talks to [Dexter-1 0.8B](https://huggingface.co/SteelmanLabs/Dexter-1-0.8B) by Steelman Labs, whose model and [server code](https://github.com/Steelman-Labs/dexter) are licensed under Apache 2.0. Neither is bundled; you run the server yourself.
