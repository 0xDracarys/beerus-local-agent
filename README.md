# Beerus — local LLM agent UI

A single-file web UI + agent harness for a local Ollama model. Built for
security research / bug-bounty lab work, usable for any local-model task.
No cloud, no API keys, no dependencies beyond Python 3 stdlib + Ollama.

![Live task](screenshots/live-task.png)
![Monitor](screenshots/monitor.png)
![Agent mode](screenshots/agent-mode.png)

## Features
- **Agent mode**: model runs shell commands, reads/writes files, lists folders
  (30 tool steps, 16k context, loop-blocker kills repeated calls at 3)
- **Chat mode**: talk only, no shell — banner switches live so mode is obvious
- **Skills**: hunt, audit, kali, explain, general, translate (plain-words
  white-box description -> precise term/CWE + control-first lab plan)
- **Policy guardrails** (`skills/policy.md`, always appended): verified /
  reported / unknown labels, no claim without tool output, raw evidence
  first, report written by step 8, white-box briefs (file:line, attacker
  model, control first), absolute paths only
- **Monitor**: every delegated task live — amber RUNNING / green DONE /
  red ERROR, phase line (executing / thinking / waiting analysis),
  steps expanded by default with command + terminal output, click a task
  to watch it full-screen in chat, auto-switches to next running task
- **Handoffs**: file-based task queue (`qwen-handoff.py`) so another agent
  or script can delegate work and read results + live events
- **Drawers**: Monitor / Handoffs / Files / Help — sticky close button,
  Escape and outside-click close, chat never shrinks
- Avatars per speaker, terminal icon on shell steps, Speak button
  (browser TTS), Attach file, Copy last answer, Stop, Clear
- Permission modes: lab (full shell) vs readonly
- `scripts/pc-health.sh`: RAM/GPU/CPU/disk logger, 0.024s per run,
  systemd timer every 5 min

## Quick start (any local model)
```bash
# 1. Install Ollama: https://ollama.com
# 2. Pull a model (pick by RAM):
ollama pull qwen3:8b                 # 16GB RAM, safe default
# uncensored/abliterated variants work the same way, e.g. a Qwen3-8B
# abliterated GGUF from Hugging Face via: ollama run hf.co/<repo>:Q4_K_M
# 16GB Mac: Gemma 4 12B uncensored Q4 (~7GB) is a strong pick.
# 24GB+: Qwen3-Coder 30B-A3B abliterated (~19GB, 3B active, fast).

# 3. Run Beerus
git clone https://github.com/0xDracarys/beerus-local-agent
cd beerus-local-agent
BEERUS_MODEL=qwen3:8b python3 server.py
# open http://127.0.0.1:8787
```
Model name is set in `server.py` (`MODEL`) or via environment if you
patch it — any Ollama model with tool-calling works; abliterated models
refuse less on security research.

## Delegate a task (handoff)
```bash
echo "Audit /path/to/code, control first, report file:line" | \
  python3 qwen-handoff.py audit "my audit title"
# result + live events land in handoffs/, visible in Monitor
```

## Health watcher
```bash
cp scripts/pc-health.sh ~/ && chmod +x ~/pc-health.sh
# optional systemd user timer: see script header
```

## Security note
Agent mode = shell access as your user. Bind is localhost only.
Never expose port 8787 publicly without auth. For phone access use
Tailscale (`tailscale serve`) — tailnet-only, never public.

## License
MIT
