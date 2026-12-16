# Contributing

Thanks for helping build Opendive. This page says how to pick work, how to send it, and the rules that keep Opendive safe to run on people's computers.

## How to contribute, step by step

### 1. Pick an issue

Browse the [open issues](https://github.com/harshbopaliya/opendive/issues). New here? Start with one labeled [`good first issue`](https://github.com/harshbopaliya/opendive/issues?q=is%3Aopen+label%3A%22good+first+issue%22).

- **Check that nobody has it.** If someone already commented "I'm picking this" in the last 7 days, or the issue has an assignee, pick another one.
- **Claim it** with a comment on the issue, so two people do not build the same thing:

  > I'm picking this. My plan: (one or two lines on how you will do it). I expect a PR by (date).

- The maintainer assigns the issue to you. If there is no PR or update from you within **7 days**, the issue becomes free again; a short "still working on it" comment keeps it yours.
- **One issue at a time.** Finish or drop your current issue before claiming the next.
- **Have an idea that has no issue?** Open an issue first and wait for a 👍 from the maintainer before writing code. Typo and small doc fixes can go straight to a PR.

### 2. Fork and create a feature branch

Never work on `main`. Fork the repo on GitHub, then:

```bash
git clone https://github.com/<your-username>/opendive.git
cd opendive
git remote add upstream https://github.com/harshbopaliya/opendive.git
git fetch upstream
git switch -c feat/12-indian-number-format upstream/main
```

Branch names are `<type>/<issue number>-<short-description>`, in lowercase with hyphens:

| Type | For | Example |
|---|---|---|
| `feat/` | a new feature | `feat/4-vertex-ai-provider` |
| `fix/` | a bug fix | `fix/31-sarvam-timeout` |
| `docs/` | documentation only | `docs/40-hindi-readme` |
| `test/` | tests only | `test/22-task-benchmark` |
| `refactor/` | code changes with no new behaviour | `refactor/50-split-agent-loop` |
| `chore/` | tooling, CI, dependencies | `chore/6-github-actions` |

Keep your branch up to date while you work:

```bash
git fetch upstream
git rebase upstream/main
```

### 3. Make the change

- Keep the PR to **one issue**. Small PRs are reviewed faster.
- Add or update **tests** for what you changed (see [Rules](#rules): tests stay offline).
- Update the **README** or docs when users would notice the change.
- Run the tests before you push:

  ```bash
  python -m pytest tests
  ```

- **Commit messages** use [Conventional Commits](https://www.conventionalcommits.org/) and name the issue:

  ```
  feat(stt): add Indian number formats to replies (#12)
  fix(hands): stop asking twice before Remove-Item (#31)
  docs: explain Sarvam keys in Hindi (#40)
  ```

### 4. Open a pull request

```bash
git push -u origin feat/12-indian-number-format
```

Then open a pull request from your branch to `harshbopaliya/opendive:main`. The PR template asks for:

- **Title** in the same style as commits: `feat(stt): add Indian number formats to replies`.
- **`Closes #12`** in the description, so the issue closes when the PR is merged.
- **What changed and why**, in a few lines.
- **How you tested it**: the commands you ran and what you saw. For voice or language changes, name the languages you tried.
- **Screenshots or a short recording** for anything a user sees.

Open it as a **draft PR** early if you want feedback before it is finished.

### 5. Review and merge

- The maintainer reviews within a few days. Reply to every comment, push fixes to the same branch, and mark threads resolved when done.
- Do not force-push after review has started, except to rebase on `main` when asked.
- PRs are merged with **squash and merge**, so the final commit uses your PR title.
- After the merge, delete your branch and sync your fork:

  ```bash
  git switch main && git pull upstream main && git push origin main
  ```

### Be kind

Be respectful in issues, PRs and reviews. Everyone is welcome, whatever their language, experience or background. Write in English or Hindi in issues; code, comments and commit messages stay in English.

## Setup

```bash
uv venv --python 3.12 .venv
uv pip install --python .venv/bin/python -e ".[dev]"
.venv/bin/python -m pytest
```

### Windows development

From the checkout in PowerShell:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"
.\.venv\Scripts\python.exe -m pytest
```

Keep Win32 calls behind platform checks. Test event encoding with a fake dispatcher, use synthetic frames, and bind local test servers to loopback only. The Swift app builds on macOS only.

## The merge gate: `make ci`

Nothing merges unless `make ci` passes on your machine. Automatic CI on pull requests is not set up yet ([issue #6](https://github.com/harshbopaliya/opendive/issues/6)); until it is, say in your PR which checks you ran. `make ci` stops at the first problem:

| Part | Target | What it checks |
| --- | --- | --- |
| Lint | `make ci-lint` | `ruff check`, `ruff format --check`, `cargo fmt --check`; mypy prints its error count (report only for now) |
| Schema | `make ci-schema` | the protocol schema is valid, its examples validate, the brain's frames match it |
| Python | `make ci-python` | every test, with line coverage at or above the floor in the Makefile (macOS) |
| Rust | `make ci-rust` | `cargo clippy -D warnings` (also for the Windows backends), every client test |
| Swift | `make ci-swift` | `swift build` and `swift test` (macOS only) |
| Security | `make ci-security` | gitleaks on the full history; pip-audit on every pin and lock; cargo-deny (advisories, licenses, crates.io only); actionlint, zizmor and the workflow policy; the leak scan |

On Windows without `make`, run at least `python -m pytest tests`.

`make fmt` formats Python and Rust and applies the safe lint fixes. The tools
are pinned and checksum-verified into `.tools/` by `scripts/ci/tools.sh`
(`make tools`); Rust is the pinned toolchain from rustup (`rustup toolchain
install 1.98.1 --component clippy,rustfmt` and `rustup target add
x86_64-pc-windows-msvc --toolchain 1.98.1`).

Run `make tools` to install the full set. Individual CI targets install only
their required binaries and share the same pinned Python tools environment
when needed. The standalone `make ci-leaks` and `make ci-conflicts` scans
use an existing project interpreter or Python 3.11+ on the path.
`make ci-workflows` checks the tool selection. To run just that check
offline, use `sh scripts/ci/test_tools.sh`.

Workflow policy (checked by `make ci-workflows`): no `pull_request_target`,
every action pinned by full commit SHA, a read-only token by default, a
timeout on every job, no `continue-on-error`. A test that cannot pass on
Windows yet is skipped by name in `tests/conftest.py` with its reason and
issue, never the whole job.


## Rules

1. **Tests stay offline.** No network, no real screen injection. Use `providers/fake.py`, `decide/fake.py`, `httpx.MockTransport` and synthetic frames.
2. **Dry-run stays the default.** Anything that injects input must go through `act/executor.py`, the safety gate and the kill switch.
3. **No vendor SDKs.** Provider adapters use httpx directly and follow `providers/base.py` (`create(model, config)`, set `self.timing`, never put keys in errors).
4. **No remote telemetry or analytics,** ever. Local JSONL only.
5. **Pin exact versions** for any new dependency and explain why it is needed.
6. **No secrets in code, tests, fixtures or git history.**

## Adding a provider

1. Add `src/opendive/providers/<vendor>.py` with `create(model, config) -> Provider`.
2. Register the vendor alias in `providers/__init__.py` (`VENDORS`).
3. Add a key env var default in `config.py` (`DEFAULT_KEY_ENVS`) and a base URL if needed.
4. Add a mocked streaming test in `tests/test_providers.py`.

An OpenAI-compatible API needs only steps 2 and 3: map the vendor to `openai_compatible` in `VENDORS` (see `mistral`, `moonshot`, `xai`).

## Adding an app CLI

Add an `AppCLI` entry to `CATALOG` in `src/opendive/hands/apps.py`: the name, one line on what its CLI is good for, one example invocation, the command names on PATH and the usual install paths per OS. Add its name to `test_app_catalog_lookup` in `tests/test_do_agent.py`.

## Adding a decider

Implement `decide/base.py`'s `Decider` protocol in `decide/<name>.py` with `create(spec_rest, config)`, register it in `decide/__init__.py`, and test it with a mocked transport.

## Windows and Linux clients

The Windows and Linux clients are Rust, in `clients/` (shared core plus one
crate per OS); every test runs on any OS with fake backends:
`make test-clients`. The wire protocol is `protocol/opendive-protocol.v1.json`;
change it first, then the brain and the clients (`make test-protocol`). Layout,
technology choice and the first tasks per OS: `clients/MONOREPO.md`.

## Style

Python 3.11+, type hints, small modules, plain docstrings that say why. Run `make ci` before sending a change.
