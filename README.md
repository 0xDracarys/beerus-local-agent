# Beerus — local LLM agent UI

**Your local model, with hands.** Single-file web UI + agent harness for
Ollama. No cloud, no API keys, Python 3 stdlib only. Built for security
research / bug-bounty lab work, usable for any local-model task.

> Working and buttons unchanged by the Dec 2026 UI redo — only look,
> size and readability changed. Brain, skills and hunt power untouched.

## 📱 Looks right at any size

Full screen, half screen, phone — no cut-off, no sideways scroll.
Chat fills the screen, typing box pinned at the bottom, buttons big
enough to tap (40px), clear focus ring, reduced-motion respected.

| 1920 desktop | 960 half-screen | 360 phone |
|---|---|---|
| ![1920](screenshots/responsive/1920.png) | ![960 half-screen](screenshots/responsive/960-half-screen.png) | ![360 phone](screenshots/responsive/360-phone.png) |

Also tested: [1280](screenshots/responsive/1280.png) ·
[480](screenshots/responsive/480.png). Breakpoints 1100 / 760 / 420px,
full-height `100dvh`, design tokens, `overflow-x: clip`, no `100vw`.

![Live task](screenshots/live-task.png)
![Monitor](screenshots/monitor.png)
![Agent mode](screenshots/agent-mode.png)

## ✨ Every feature, plain words

### 💬 Chat + Agent modes
- **Agent mode**: model runs shell, reads/writes files, lists folders.
  30 tool steps, 16k context, loop-blocker kills repeats.
- **Chat mode**: talk only, no shell. Banner switches live, mode obvious.
- Permission modes: lab (full shell) vs readonly.
- Attach file, Copy last answer, Speak (browser TTS), Stop, Clear.

### 💓 Heartbeat — never blank
While Beerus thinks, UI shows **“Beerus thinking… live”**. You always
see it working, never a frozen empty screen.

### 1️⃣2️⃣3️⃣ Steps in order, no repeats
Tool steps display chronological 1-2-3. Identical tool calls are
deduped in live view — same command never shown twice.

### ❌ Drawers close easy
Monitor / Handoffs / Files / Help drawers: tap **×**, press **Esc**,
or tap outside. Full-width on small screens, chat never shrinks.
Never refresh-to-close.

### 📊 Monitor + Scoreboard (GPU audit)
Every delegated task live: amber RUNNING / green DONE / red ERROR,
phase line, steps expanded with command + terminal output, click to
watch full-screen, auto-switch to next running task.
Scoreboard logs every handoff: steps, waste, duration, verdict valid,
**GPU time / temp / util / memory** — so wasted compute is visible
and auditable. Monitor shows last 10 + averages.

### ✅ Validator — no fake verdicts
Hunt/audit finals must carry exit code, control PASS/FAIL, verdict
LEAD/KILL/UNKNOWN and raw numbers, or the task continues. One big
exact number no longer false-rejected. Narration claims are diffed
against real tool events; mismatch flagged, never auto-killed.

### 🛡️ Permanent guards (in code, any target)
- No empty first write — compute/read must run before writing a report
- Max 2 reads/file, overlapping-range and repeat-call guards
- Efficiency is correctness: reread loops and duplicate writes blocked
- Guards persist across continue rounds, early stop on validator pass

### 🎯 Hunt workflow
Control first, exact scale, raw numbers, vendor rejection written
before filing, default + strict config, worst case proven or killed.
Whis (brain/gate) designs the task; Beerus (hands) executes numbered
steps and returns evidence. Nothing submitted without human word.

### 📚 Skills kept
`skills/hunt.md` · `skills/policy.md` (always loaded: verified /
reported / unknown, no claim without tool output) ·
`skills/translate.md` (plain words → precise term/CWE + control-first
plan) · `skills/classes.md` (bug-class invariants, only 1-2 relevant
loaded per task, never whole file). Skills auto-load when a test
aligns — no re-telling, permanent in code, not target-specific.

### ⏸️ Web3 parked
Web3 skills and templates stay saved for later. The Rysk Finance
setup was removed Dec 2026; current hunting is paid open-source
Web2. No target-specific code remains in Beerus.

### 🔁 Handoffs
File-based queue (`qwen-handoff.py`): another agent/script delegates
work, reads results + live events from `handoffs/`, visible in Monitor.

```bash
echo "Audit /path/to/code, control first, report file:line" | \
  python3 qwen-handoff.py audit "my audit title"
```

## 🚀 Quick start
```bash
# 1. Install Ollama: https://ollama.com
ollama pull qwen3:8b                 # 16GB RAM, safe default
# abliterated/uncensored variants work the same, refuse less on research
# 16GB Mac: Gemma 4 12B Q4. 24GB+: Qwen3-Coder 30B-A3B.

# 2. Run Beerus
git clone https://github.com/0xDracarys/beerus-local-agent
cd beerus-local-agent
BEERUS_MODEL=qwen3:8b python3 server.py
# open http://127.0.0.1:8787
```

## 🩺 Health watcher
`scripts/pc-health.sh` — RAM/GPU/CPU/disk logger, 0.024s/run,
optional systemd user timer every 5 min.

## 🔒 Security note
Agent mode = shell access as your user. Localhost bind only.
Never expose 8787 publicly without auth. Phone access: Tailscale
(`tailscale serve`), tailnet-only, never public.

## License
MIT
