#!/usr/bin/env python3
"""Whis -> Qwen handoff bridge. Runs on Ragar, called by Whis over SSH.
Usage: qwen-handoff.py --skill hunt --title "short title" < task.md
Writes handoffs/<id>.md (task), <id>.result.md, <id>.json (status for web UI).
Prints final answer + result path. Qwen executes; Whis verifies raw output."""
import argparse, datetime, json, os, sys, urllib.request

BASE = os.path.expanduser("~/hunt-labs/agent/handoffs")
os.makedirs(BASE, exist_ok=True)

ap = argparse.ArgumentParser()
ap.add_argument("--skill", default="hunt", choices=["translate", "hunt", "audit", "kali", "explain", "general"])
ap.add_argument("--title", default="handoff")
ap.add_argument("--think", action="store_true")
a = ap.parse_args()
task = sys.stdin.read().strip()
if not task:
    print("empty task"); sys.exit(2)

hid = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
status = {"id": hid, "title": a.title, "skill": a.skill, "status": "running",
          "started": datetime.datetime.now().isoformat(timespec="seconds"), "final": ""}
def save_status():
    json.dump(status, open(os.path.join(BASE, hid + ".json"), "w"), indent=1)
open(os.path.join(BASE, hid + ".md"), "w").write("# %s\nskill: %s\n\n%s\n" % (a.title, a.skill, task))
save_status()

wrapped = ("HANDOFF FROM WHIS. Execute with tools, step by step. Do EVERY step before "
           "your final report. Final report: raw evidence first, verdict last, never empty.\n\n" + task)
payload = json.dumps({"skill": a.skill, "think": a.think,
                      "messages": [{"role": "user", "content": wrapped}]}).encode()
req = urllib.request.Request("http://127.0.0.1:8787/api/agent", data=payload,
                             headers={"Content-Type": "application/json"})
events, final = [], ""
try:
    with urllib.request.urlopen(req, timeout=900) as r:
        for line in r:
            line = line.decode().strip()
            if not line:
                continue
            ev = json.loads(line); events.append(ev); open(os.path.join(BASE, hid + ".events.jsonl"), "a").write(json.dumps(ev) + "\n")
            if ev.get("type") == "final":
                final = ev.get("content", "")
    status["status"] = "error" if ("Stopped after" in final or "UNKNOWN" in final or "LOOP BLOCKED" in final) else "done"
except Exception as e:
    final = "handoff error: %s" % e; status["status"] = "error"
status["final"] = final
status["finished"] = datetime.datetime.now().isoformat(timespec="seconds")
save_status()

out = ["# Result: %s" % a.title, "id: %s  status: %s" % (hid, status["status"]), ""]
for ev in events:
    if ev.get("type") == "tool":
        out.append("## tool %s\n```\n%s\n```" % (ev["name"], json.dumps(ev["args"])))
    elif ev.get("type") == "result":
        out.append("## %s output\n```\n%s\n```" % (ev["name"], ev["output"]))
out.append("## final\n" + final)
result_path = os.path.join(BASE, hid + ".result.md")
open(result_path, "w").write("\n\n".join(out) + "\n")
print(final)
print("\n[result: %s | status: %s]" % (result_path, status["status"]))
