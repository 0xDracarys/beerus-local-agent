#!/usr/bin/env python3
"""Qwen3 8B abliterated - local web chat + agent mode + skills. 127.0.0.1:8787"""
import json, os, subprocess, time, urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

OLLAMA = "http://127.0.0.1:11434"
import os as _os
MODEL = _os.environ.get("BEERUS_MODEL", "qwen3-abliterated")
PORT = 8787
WORKDIR = os.path.expanduser("~/hunt-labs/agent")
os.makedirs(WORKDIR, exist_ok=True)

BASE = ("You are Beerus, your local agent (Qwen3 abliterated under the hood), running fully local. "
        "You are not the user. Answer first, short, precise, digits for numbers. "
        "Never invent output: if a tool ran, report its real output; if unsure, say unproven.")
SKILLS = {
    "hunt": BASE + " SKILL hunt: bug-bounty/CVE lab work. Control first, then test, then verify. "
            "Exact endpoints, status codes, raw evidence. Worst-case impact, vendor-rejection thinking. "
            "Own-lab/localhost targets you name; never submit or file anything.",
    "audit": BASE + " SKILL code-audit: read code, trace data flow to sinks, name file:line, "
             "auth/RBAC/IDOR/injection first. Patch-sibling thinking. No textbook filler.",
    "kali": BASE + " SKILL kali/shell: give 1 short command at a time in a code block, "
            "explain in 1 line what it does. Prefer permanent root fix over workaround.",
    "explain": BASE + " SKILL explain-easy: simple words, 1 analogy, short bullets, "
               "end with what to do next.",
    "general": BASE,
    "translate": BASE + " SKILL translate: input is an abstract/white-box description in plain words. "
            "Answer exactly: 1 Term (precise security name + CWE if known) 2 In plain words (1-2 lines) "
            "3 Lab plan numbered, control first, then test, then verify + cleanup 4 Evidence to capture "
            "(exact requests, status codes, bodies) 5 Verdict rule (proven vs kill). "
            "Execute with tools only on a target named as own-lab/localhost/authorised scope; "
            "if target/scope unnamed, translate and plan only and say what is missing. Never submit/file.",
}
SKILL_DIR = os.path.join(WORKDIR, "skills")
def get_skill(name):
    policy = ""
    pp = os.path.join(SKILL_DIR, "policy.md")
    if os.path.exists(pp):
        policy = "\n" + open(pp).read()
    path = os.path.join(SKILL_DIR, name + ".md")
    if os.path.exists(path):
        return BASE + policy + "\n" + open(path).read()
    return SKILLS.get(name, SKILLS["hunt"]) + policy
TOOLS = [
    {"type": "function", "function": {"name": "shell",
        "description": "Run a shell command on this PC, return stdout/stderr/exit code",
        "parameters": {"type": "object", "properties": {"cmd": {"type": "string"}}, "required": ["cmd"]}}},
    {"type": "function", "function": {"name": "read_file",
        "description": "Read a text file",
        "parameters": {"type": "object", "properties": {"path": {"type": "string"}}, "required": ["path"]}}},
    {"type": "function", "function": {"name": "write_file",
        "description": "Write a text file",
        "parameters": {"type": "object", "properties": {"path": {"type": "string"}, "content": {"type": "string"}},
                       "required": ["path", "content"]}}},
    {"type": "function", "function": {"name": "list_dir",
        "description": "List a directory",
        "parameters": {"type": "object", "properties": {"path": {"type": "string"}}, "required": ["path"]}}},
]

def run_tool(name, args, cwd=None):
    try:
        if name == "shell":
            p = subprocess.run(args["cmd"], shell=True, capture_output=True, text=True,
                               timeout=120, cwd=cwd or WORKDIR)
            out = "exit=%d\n%s%s" % (p.returncode, p.stdout, p.stderr)
        elif name == "read_file":
            out = open(os.path.expanduser(args["path"])).read()
        elif name == "write_file":
            path = os.path.expanduser(args["path"])
            if not os.path.isabs(path):
                path = os.path.join(cwd or WORKDIR, path)
            os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
            open(path, "w").write(args["content"]); out = "wrote " + path
        elif name == "list_dir":
            out = "\n".join(sorted(os.listdir(os.path.expanduser(args["path"] or WORKDIR))))
        else:
            out = "unknown tool"
    except Exception as e:
        out = "tool error: %s" % e
    return out[:12000]

PAGE = r"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Beerus — your local agent</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#050505;color:#e8e8e8;font:16px/1.55 system-ui,sans-serif;height:100vh;display:flex;flex-direction:column}
header{padding:12px 18px;border-bottom:1px solid #1c1c1c;display:flex;gap:12px;align-items:center;flex-wrap:wrap}
h1{font-size:18px;margin:0}h1 span{color:#22ff88}
.seg{display:flex;border:1px solid #2a2a2a;border-radius:10px;overflow:hidden}
.seg button{background:#0d0d0d;color:#999;border:none;padding:8px 16px;cursor:pointer;font-weight:700}
.seg button.on{background:#22ff88;color:#04150a}
select{background:#101010;color:#e8e8e8;border:1px solid #2a2a2a;border-radius:9px;padding:8px}
label{font-size:13px;color:#aaa;cursor:pointer}
button.ghost{background:#111;color:#e8e8e8;border:1px solid #2a2a2a;border-radius:9px;padding:8px 14px;cursor:pointer}
#status{color:#888;font-size:13px}.dot{width:9px;height:9px;border-radius:50%;background:#22ff88;display:inline-block;margin-right:6px}
#chat{flex:1;overflow-y:auto;padding:18px 22px;width:100%;min-height:0}
.msg{margin:0 0 18px;white-space:pre-wrap;word-wrap:break-word}
.you{text-align:right}.you .b{display:inline-block;background:#12351f;border:1px solid #1e5c36;padding:10px 15px;border-radius:16px 16px 4px 16px;text-align:left;max-width:85%}
.ai .b{display:block;background:#101010;border:1px solid #202020;padding:12px 16px;border-radius:4px 16px 16px 16px}
.who{font-size:11px;letter-spacing:.12em;text-transform:uppercase;color:#22ff88;margin-bottom:5px}
.you .who{color:#888}.meta{font-size:12px;color:#666;margin-top:5px}
.tool{background:#0a0f0a;border:1px solid #1e3a26;border-left:3px solid #22ff88;border-radius:8px;padding:9px 12px;margin:8px 0;font:13px/1.45 ui-monospace,monospace;color:#b9f5d2;white-space:pre-wrap;word-wrap:break-word}
.tool .t{color:#22ff88;font-weight:700}
footer{border-top:1px solid #1c1c1c;padding:14px 20px}
form{display:flex;gap:10px}
textarea{flex:1;background:#101010;color:#fff;border:1px solid #2a2a2a;border-radius:12px;padding:12px 14px;font:inherit;resize:none;height:52px}
textarea:focus{outline:none;border-color:#22ff88}
#send{background:#22ff88;color:#04150a;font-weight:700;border:none;border-radius:12px;padding:0 22px;cursor:pointer}
#send:disabled{opacity:.45}
.b p{margin:0 0 8px}.b h3{margin:12px 0 6px;font-size:15px;color:#22ff88}
.b ul,.b ol{margin:4px 0 8px;padding-left:22px}.b li{margin:2px 0}
.b code{background:#1a1a1a;border:1px solid #2a2a2a;border-radius:5px;padding:1px 5px;font:13px ui-monospace,monospace;color:#b9f5d2}
.b pre{background:#0a0a0a;border:1px solid #222;border-radius:8px;padding:10px 12px;overflow-x:auto;margin:8px 0}
.b pre code{background:none;border:none;padding:0;color:#e8e8e8}
.msg{white-space:normal}.you .b{white-space:pre-wrap}
#handoffs{display:none}
#handoffs.open{display:block}
#handoffs details{margin:6px 0}#handoffs summary{cursor:pointer;color:#b9f5d2}
#handoffs .full{margin-top:8px;font:14px/1.55 system-ui,sans-serif;color:#e8e8e8;white-space:normal}
header{flex:none}footer{flex:none}
:root{--bg:#050505;--surface:#101010;--line:#222;--text:#e8e8e8;--muted:#8a8a8a;--accent:#22ff88;--accent-dim:#12351f;--r:10px;--sp:8px}
html,body{overflow-x:clip}
#monitor{width:min(1150px,97vw)!important;right:50%!important;transform:translateX(50%)}
.montask{border-left:5px solid #555}.montask.st-done{border-left-color:#22ff88}.montask.st-running{border-left-color:#ffb020;animation:pulse 1.2s infinite}.montask.st-error{border-left-color:#ff4040}.montask.st-unknown{border-left-color:#888}@keyframes pulse{50%{background:#241a05}}
.av{display:inline-flex;width:22px;height:22px;border-radius:50%;align-items:center;justify-content:center;font-weight:800;font-size:11px;margin-right:7px;vertical-align:middle;background:#3b0764;color:#e9d5ff;border:1px solid #a855f7}.av.w{background:#052e16;color:#bbf7d0;border-color:#22ff88}.av.u{background:#1c1917;color:#fde68a;border-color:#f59e0b}.who{display:flex;align-items:center}
.monwrap{display:grid;grid-template-columns:280px 1fr;gap:14px;height:calc(100dvh - 90px)}
.monlist{overflow-y:auto;border-right:1px solid #1e3a26;padding-right:10px}
.mondetail{overflow-y:auto;padding-right:6px}
.montask{padding:10px;border-radius:10px;cursor:pointer;margin:4px 0;border:1px solid transparent}
.montask:hover{background:#0d150d}.montask.sel{background:#102216;border-color:#22ff88}
@media(max-width:760px){.monwrap{grid-template-columns:1fr}.monlist{display:flex;overflow-x:auto;border-right:0}.montask{min-width:200px}}

#monitor pre,#handoffs pre,#help pre,#files pre{white-space:pre-wrap;word-break:break-word;overflow-wrap:anywhere;max-width:100%;overflow-x:hidden;background:#050505;border:1px solid #1c1c1c;border-radius:8px;padding:8px 10px;font-size:12px}
#monitor details,#handoffs details{max-width:100%;margin:6px 0}
#monitor summary,#handoffs summary{cursor:pointer;color:#3ddc84;font-size:13px;padding:2px 0}
#monitor .tool,#handoffs .tool{overflow:hidden}

header{width:100%;padding:10px 18px 8px}
.hrow{display:flex;align-items:baseline;justify-content:space-between;gap:16px;flex-wrap:wrap}
header h1{font-size:20px;letter-spacing:-.02em;margin:0}
header h1 span{font-size:14px;color:var(--muted);font-weight:400}
#status{color:var(--muted);font-size:13px}
.toolbar{display:flex;align-items:center;gap:var(--sp);flex-wrap:wrap;margin-top:8px}
.toolbar .spacer{flex:1}
.toolbar .group{display:flex;gap:6px;align-items:center}
.seg{display:flex;border:1px solid var(--line);border-radius:var(--r);overflow:hidden}
.seg button{background:transparent;color:var(--muted);border:none;padding:8px 16px;cursor:pointer;font:inherit;font-weight:600}
.seg button.on{background:var(--accent);color:#04150a}
select,.ghost,#ws{background:var(--surface);color:var(--text);border:1px solid var(--line);border-radius:var(--r);padding:8px 12px;font:inherit;cursor:pointer}
.ghost:hover,select:hover{border-color:#3a3a3a}
button:focus-visible,select:focus-visible,input:focus-visible,textarea:focus-visible{outline:2px solid var(--accent);outline-offset:2px}
details.settings{margin-top:10px;color:var(--muted);font-size:14px}
details.settings summary{cursor:pointer;width:fit-content}
details.settings .inner{display:flex;gap:14px;align-items:center;flex-wrap:wrap;padding:10px 0 2px}
#ws{width:220px;cursor:text}
.drawer-x{position:sticky;top:0;float:right;background:#111;color:#fff;border:1px solid #333;border-radius:8px;width:34px;height:34px;font-size:18px;cursor:pointer;z-index:2}
#monitor,#handoffs,#help,#files{position:fixed;top:0;right:0;height:100dvh;width:min(480px,92vw);z-index:50;background:#0a0a0a;border-left:1px solid var(--line);padding:18px!important;margin:0!important;overflow-y:auto;box-shadow:-18px 0 40px rgba(0,0,0,.6)}
#handoffs.open{display:block}
.msg{max-width:920px;margin-left:auto;margin-right:auto}
@media (prefers-reduced-motion:reduce){*{transition:none!important;animation:none!important}}

</style></head><body>
<header>
<div class="hrow"><h1>Beerus <span>local agent</span></h1><div id="status"><span class="dot"></span>loading</div></div>
<div class="toolbar">
<div class="seg"><button id="mAgent" class="on" type="button">Agent</button><button id="mChat" type="button">Chat</button></div>
<div class="group">
<select id="skill" title="Skill"><option value="translate">Translate</option><option value="hunt">Hunt</option><option value="audit">Code audit</option><option value="kali">Kali / shell</option><option value="explain">Explain easy</option><option value="general">General</option></select>
<select id="model" title="Model"><option value="qwen3-abliterated">8B smart</option><option value="qwen-abliterated-4b">4B faster</option></select>
<select id="perm" title="Permission"><option value="lab">Lab</option><option value="readonly">Read-only</option></select>
</div>
<div class="spacer"></div>
<div class="group">
<button class="ghost" id="filesBtn" type="button">Files</button>
<label class="ghost">Attach<input type="file" id="attach" hidden></label>
<button class="ghost" id="hoBtn" type="button">Handoffs</button>
<button class="ghost" id="monBtn" type="button">Monitor</button>
</div>
<div class="group">
<button class="ghost" id="stop" type="button">Stop</button>
<button class="ghost" id="clear" type="button">Clear</button>
<button class="ghost" id="copy" type="button">Copy</button>
<button class="ghost" id="speak" type="button">Speak</button>
<button class="ghost" id="helpBtn" type="button">Help</button>
</div>
</div>
<details class="settings"><summary>Settings</summary><div class="inner">
<label>Workspace <input id="ws" value="~/hunt-labs/agent"></label>
<label><input type="checkbox" id="think"> Think before answering</label>
</div></details>
</header>
<div id="help" style="display:none;max-width:920px;width:100%;margin:10px auto 0;padding:0 22px"><div class="tool"><span class="t">How this works — your own Claude-Code-style agent, local LLM</span>
AGENT = Beerus runs shell/file tools on this PC. CHAT = talk only, no tools.
Skill = behaviour pack (Translate turns plain words into hunt terms + lab plan).
Perm Lab = shell+files allowed. Read-only = Beerus can only read/list, cannot change anything.
Workspace = folder agent works in. Files = browse it, click a file to put its path in your message. Attach = paste a file's text into your message.
Slash commands: /agent /chat /clear /think /skill translate|hunt|audit|kali|explain|general /help
Policy: You are the tool, human is the gate. Verified/reported/unknown labels. Nothing filed without you.</div></div>
<div id="files" style="display:none;max-width:920px;width:100%;margin:10px auto 0;padding:0 22px"></div>
<div id="monitor" style="display:none;max-width:920px;width:100%;margin:10px auto 0;padding:0 22px;max-height:52vh;overflow-y:auto"></div>
<div id="handoffs" style="max-width:920px;width:100%;margin:10px auto 0;padding:0 22px"></div>
<div id="chat"><div class="msg ai"><div class="who">Beerus</div><div class="b" id="modeLine">Ready, sir. AGENT mode is on: I can run shell commands and read/write files on this PC. Pick a skill above, then give me a task — try: "check hostname, date and GPU, report short".</div></div></div>
<footer><form id="f"><textarea id="in" placeholder="Give Beerus a task…  (Enter = send)" autofocus></textarea><button id="send">Send</button></form></footer>
<script>
const chat=document.getElementById('chat'),inp=document.getElementById('in'),send=document.getElementById('send');
let speaking=false;
document.getElementById('speak').onclick=()=>{if(speaking){speechSynthesis.cancel();speaking=false;document.getElementById('speak').textContent='Speak';return;}
const msgs=[...document.querySelectorAll('.msg.ai .b')];let t=msgs.length?msgs[msgs.length-1].innerText:'Nothing to read yet, sir.';
t=t.replace(/```[\s\S]*?```/g,' code block skipped. ').replace(/[#*`>|]/g,'').slice(0,3000);
const u=new SpeechSynthesisUtterance(t);u.rate=1.05;u.onend=()=>{speaking=false;document.getElementById('speak').textContent='Speak';};
speaking=true;document.getElementById('speak').textContent='Stop voice';speechSynthesis.speak(u);};

['monitor','handoffs','help','files'].forEach(id=>{const el=document.getElementById(id);const b=document.createElement('button');b.className='drawer-x';b.textContent='\u00d7';b.title='Close';b.onclick=()=>{el.style.display='none';el.classList.remove('open');inp.focus();};el.prepend(b);});
document.addEventListener('keydown',e=>{if(e.key==='Escape')['monitor','handoffs','help','files'].forEach(id=>{const el=document.getElementById(id);el.style.display='none';el.classList.remove('open');});});
document.addEventListener('click',e=>{['monitor','handoffs','help','files'].forEach(id=>{const el=document.getElementById(id);if(el.style.display!=='none'&&!el.contains(e.target)&&!['filesBtn','hoBtn','monBtn','helpBtn'].includes(e.target.id)){el.style.display='none';el.classList.remove('open');}});},true);

function esc(t){return t.replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;');}
function md(t){
 const blocks=[];t=String(t||'').replace(/```(\w*)\n([\s\S]*?)```/g,(m,l,c)=>{blocks.push('<pre><code>'+esc(c)+'</code></pre>');return '\x00'+(blocks.length-1)+'\x00';});
 let out='',list=null;
 const inline=x=>esc(x).replace(/\*\*([^*]+)\*\*/g,'<b>$1</b>').replace(/`([^`]+)`/g,'<code>$1</code>');
 for(const raw of t.split('\n')){const line=raw.trimEnd();
  const ph=line.trim().match(/^\x00(\d+)\x00$/);
  if(ph){if(list){out+='</'+list+'>';list=null;}out+=blocks[+ph[1]];continue;}
  const h=line.match(/^#{1,3}\s+(.*)/),ul=line.match(/^\s*[-*]\s+(.*)/),ol=line.match(/^\s*\d+[.)]\s+(.*)/);
  if(h){if(list){out+='</'+list+'>';list=null;}out+='<h3>'+inline(h[1])+'</h3>';continue;}
  if(ul||ol){const k=ul?'ul':'ol';if(list!==k){if(list)out+='</'+list+'>';out+='<'+k+'>';list=k;}
   out+='<li>'+inline((ul||ol)[1])+'</li>';continue;}
  if(list){out+='</'+list+'>';list=null;}
  if(line.trim())out+='<p>'+inline(line)+'</p>';}
 if(list)out+='</'+list+'>';
 return out||'<p></p>';}
async function loadHandoffs(){try{const r=await fetch('/api/handoffs');const items=await r.json();
 const el=document.getElementById('handoffs');
 document.getElementById('hoBtn').textContent='Handoffs ('+items.length+')';
 if(!items.length){el.innerHTML='';return;}
 const openIds=[...el.querySelectorAll('details[open]')].map(d=>d.dataset.id);
 el.innerHTML='<div class="tool"><span class="t">Whis to Beerus handoffs - click one, opens full-screen in chat</span>'+
  items.map(i=>'<div class="montask st-'+(i.status||'unknown')+'" onclick="openTaskById(\''+i.id+'\')"><b>'+(i.status==='running'?'RUNNING ':'DONE ')+esc(i.title||'')+'</b><div class="t">'+esc(i.id)+' '+esc(i.skill||'')+'</div></div>').join('')+'</div>';}catch(e){}}
document.getElementById('hoBtn').onclick=()=>{document.getElementById('handoffs').classList.toggle('open');loadHandoffs();};
loadHandoffs();setInterval(loadHandoffs,8000);
let monTimer=null;window.monSel=0;window.liveTimer=null;window.stopLive=()=>{if(window.liveTimer){clearInterval(window.liveTimer);window.liveTimer=null;}};
window.openTask=async i=>{window.watchId=null;window.monSel=i;window.monOpen=new Set();window.monClosed=new Set();document.getElementById('monitor').style.display='none';clearInterval(monTimer);
 const render=async()=>{try{const j=await (await fetch('/api/monitor')).json();let h=window.watchId?j.handoffs.find(x=>x.id===window.watchId):j.handoffs[i];if(!h)return;window.watchId=h.id;
 if(h.status!=='running'){const nxt=j.handoffs.find(x=>x.status==='running'&&x.id>h.id);if(nxt){window.watchId=nxt.id;window.monClosed=new Set();h=nxt;}}const esc=t=>String(t||'').replace(/</g,'&lt;');
 const ev0=h.events||[];const last=ev0[ev0.length-1];const phase=h.status!=='running'?'DONE - waiting Whis analysis':(!last?'Beerus starting':last.type==='tool'?'Beerus executing: '+last.name:'Beerus thinking / analyzing output');
 chat.innerHTML='<div class="msg ai"><div class="who">LIVE TASK '+(h.status==='done'?'DONE':'RUNNING')+' - '+phase+'</div><div class="b"><b>'+esc(h.title)+'</b><div class="t">'+esc(h.skill)+' '+esc(h.id)+' — Clear exits live view</div></div></div>'+
 '<div class="msg user"><div class="who">Whis asked</div><div class="b">'+esc(h.task||'')+'</div></div>';
 const ev=h.events||[];let n=0;ev.forEach((e,k)=>{if(e.type!=='tool')return;n++;const r=ev[k+1]&&ev[k+1].type==='result'?ev[k+1].output:'';const cmd=String((e.args&&(e.args.cmd||e.args.path||e.args.content))||'');
 const d=document.createElement('div');d.className='msg ai';d.innerHTML='<div class="who"><span class="av">B</span>Beerus step '+n+' '+(e.name==='shell'?'&gt;_ terminal':e.name==='read_file'?'read file':e.name==='write_file'?'write file':e.name==='list_dir'?'list folder':esc(e.name))+'</div><div class="b"><details data-k="s'+n+'" ontoggle="monTog(this)"'+(window.monClosed.has('s'+n)?'':' open')+'><summary>'+esc(cmd.slice(0,80))+'</summary><div class="t">command</div><pre>'+esc(cmd)+'</pre><div class="t">terminal output</div><pre>'+esc(String(r||'(running)').slice(0,2000))+'</pre></details></div>';chat.appendChild(d);});
 if(h.final){const d=document.createElement('div');d.className='msg ai';d.innerHTML='<div class="who"><span class="av">B</span>Beerus final</div><div class="b"></div>';d.querySelector('.b').innerHTML=md(h.final);chat.appendChild(d);}
 }catch(e){}};
 await render();window.stopLive();window.liveTimer=setInterval(render,3000);};
window.setMon=i=>{window.openTask(i);};window.openTaskById=async id=>{const j=await (await fetch('/api/monitor')).json();const i=j.handoffs.findIndex(h=>h.id===id);document.getElementById('handoffs').classList.remove('open');if(i>=0)window.openTask(i);};window.monOpen=window.monOpen||new Set();window.monClosed=window.monClosed||new Set();window.monTog=el=>{if(el.open){window.monOpen.add(el.dataset.k);window.monClosed.delete(el.dataset.k);}else{window.monOpen.delete(el.dataset.k);window.monClosed.add(el.dataset.k);}};
async function loadMonitor(){try{const j=await (await fetch('/api/monitor')).json();
 const el=document.getElementById('monitor');const esc=t=>String(t||'').replace(/</g,'&lt;');
 const verdict=h=>{const f=(h.final||'').trim();if(!f)return h.status==='done'?'done':'working';const ls=f.split(String.fromCharCode(10)).filter(x=>x.trim());return esc(ls[ls.length-1].slice(0,160));};
 const tools=h=>(h.events||[]).filter(e=>e.type==='tool');
 const steps=h=>{const ev=h.events||[];let n=0;return ev.map((e,i)=>{if(e.type!=='tool')return '';n++;const r=ev[i+1]&&ev[i+1].type==='result'?ev[i+1].output:'';const cmd=String((e.args&&(e.args.cmd||e.args.path||e.args.content))||'');return '<details data-k="s'+n+'" ontoggle="monTog(this)"'+(window.monClosed.has('s'+n)?'':' open')+' style="margin:4px 0"><summary>'+n+'. <b>'+esc(e.name)+'</b> <span class="t">'+esc(cmd.slice(0,60))+'</span></summary><div class="t">command</div><pre>'+esc(cmd)+'</pre><div class="t">terminal output</div><pre>'+esc(String(r||'(running)').slice(0,1500))+'</pre></details>';}).join('');};
 const sel=Math.min(window.monSel||0,Math.max(0,j.handoffs.length-1));const h=j.handoffs[sel];
 el.innerHTML='<div class="tool"><b>BEERUS '+(j.ollama_ok?'UP':'DOWN')+'</b> <span class="t">model '+(j.loaded?'loaded':'cold')+' GPU '+esc(j.gpu)+' live tasks</span><div class="t"><span style="color:#ffb020">RUNNING amber pulse</span> <span style="color:#22ff88">DONE green</span> <span style="color:#ff4040">ERROR red</span></div></div>'+
 '<div class="monwrap"><div class="monlist">'+j.handoffs.slice(0,12).map((x,i)=>'<div class="montask st-'+(x.status||'unknown')+(i===sel?' sel':'')+'" onclick="setMon('+i+')"><b>'+(x.status==='done'?'DONE ':x.status==='error'?'ERROR ':'RUNNING ')+esc(x.title)+'</b><div class="t">'+esc(x.skill)+' '+esc(x.id)+'</div><div class="t">'+verdict(x).slice(0,80)+'</div></div>').join('')+'</div>'+
 '<div class="mondetail">'+(h?'<div class="tool"><b>'+esc(h.title)+'</b><div class="t">'+esc(h.skill)+' '+esc(h.status)+' '+esc(h.id)+'</div><div style="margin:8px 0;font-size:15px">'+verdict(h)+'</div>'+
 (tools(h).length?'<div class="t">LIVE STEPS — tap a step for command + terminal output</div>'+steps(h):'<div class="t">no steps yet</div>')+
 (h.task?'<details data-k="task" ontoggle="monTog(this)"'+(window.monOpen.has('task')?' open':'')+'><summary>task Whis passed</summary><pre>'+esc(h.task)+'</pre></details>':'')+
 (h.final?'<details data-k="rep" ontoggle="monTog(this)"'+(window.monOpen.has('rep')?' open':'')+'><summary>full report</summary><pre>'+esc(h.final)+'</pre></details>':'')+'</div>':'<div class="tool">No tasks yet.</div>')+'</div></div>';
}catch(e){}}
document.getElementById('monBtn').onclick=()=>{const el=document.getElementById('monitor');
 const open=el.style.display!=='none'; el.style.display=open?'none':'block';
 if(open){clearInterval(monTimer);}else{loadMonitor();monTimer=setInterval(loadMonitor,3000);}};

let history=[],mode='agent',lastAnswer='',aborter=null;
try{history=JSON.parse(localStorage.getItem('qwen-history')||'[]');}catch(e){history=[];}
const mA=document.getElementById('mAgent'),mC=document.getElementById('mChat');
const modeLine=()=>{const el=document.getElementById('modeLine');if(el)el.textContent=mode==='agent'?'AGENT mode ON: I can run shell commands and read/write files on this PC. Give me a task.':'CHAT mode ON: talk only, no shell, no files. Switch to Agent for terminal work.';};
mA.onclick=()=>{mode='agent';modeLine();mA.classList.add('on');mC.classList.remove('on');inp.focus();};
mC.onclick=()=>{mode='chat';modeLine();mC.classList.add('on');mA.classList.remove('on');inp.focus();};
function add(who,text,cls){const d=document.createElement('div');d.className='msg '+cls;
 d.innerHTML='<div class="who"></div><div class="b"></div>';d.querySelector('.who').innerHTML='<span class="av '+(who==='Whis'?'w':who==='You'||who==='You'?'u':'')+'">'+who[0]+'</span>'+who;
 d.querySelector('.b').textContent=text;chat.appendChild(d);chat.scrollTop=chat.scrollHeight;return d;}
function toolBox(box,title,text){const d=document.createElement('div');d.className='tool';
 d.innerHTML='<span class="t"></span>\n<span class="x"></span>';d.querySelector('.t').textContent=title;
 d.querySelector('.x').textContent=text;box.appendChild(d);chat.scrollTop=chat.scrollHeight;}
document.getElementById('clear').onclick=()=>{window.stopLive&&window.stopLive();history=[];localStorage.removeItem('qwen-history');chat.innerHTML='';inp.focus();};
document.getElementById('stop').onclick=()=>{if(aborter)aborter.abort();send.disabled=false;};
document.getElementById('copy').onclick=()=>{if(lastAnswer)navigator.clipboard.writeText(lastAnswer);};
async function loadStatus(){try{const r=await fetch('/api/status');const j=await r.json();document.getElementById('status').innerHTML='<span class="dot"></span>'+(j.loaded?'model loaded':'model cold')+' · GPU '+j.gpu;}catch(e){}}
loadStatus();setInterval(loadStatus,10000);
inp.addEventListener('keydown',e=>{if(e.key==='Enter'&&!e.shiftKey){e.preventDefault();document.getElementById('f').requestSubmit();}});
async function stream(url,payload,box,b,t0){
 aborter=new AbortController();const r=await fetch(url,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(payload),signal:aborter.signal});
 if(!r.ok)throw new Error('HTTP '+r.status);
 const reader=r.body.getReader(),dec=new TextDecoder();let buf='',full='';
 while(true){const{done,value}=await reader.read();if(done)break;buf+=dec.decode(value,{stream:true});
  let lines=buf.split('\n');buf=lines.pop();
  for(const line of lines){if(!line.trim())continue;const j=JSON.parse(line);
   if(j.type==='tool')toolBox(box,'⚙ '+j.name,JSON.stringify(j.args));
   else if(j.type==='result')toolBox(box,'↳ '+j.name+' result',j.output.slice(0,1500));
   else if(j.type==='final'){full=j.content;b.innerHTML=md(full);}
   else if(j.message&&j.message.content){full+=j.message.content;b.innerHTML=md(full);}
   if(j.done&&j.eval_count){const m=document.createElement('div');m.className='meta';
    m.textContent=(j.eval_count/(j.eval_duration/1e9)).toFixed(1)+' tok/s · '+((performance.now()-t0)/1000).toFixed(1)+'s';box.appendChild(m);}
   chat.scrollTop=chat.scrollHeight;}}
 return full;}
document.getElementById('helpBtn').onclick=()=>{const h=document.getElementById('help');h.style.display=h.style.display==='none'?'block':'none';};
document.getElementById('attach').onchange=async e=>{const f=e.target.files[0];if(!f)return;const t=await f.text();inp.value+='\n--- file: '+f.name+' ---\n'+t.slice(0,12000);inp.focus();};
document.getElementById('filesBtn').onclick=async()=>{const el=document.getElementById('files');
 if(el.style.display!=='none'){el.style.display='none';return;}
 const r=await fetch('/api/files?path='+encodeURIComponent(document.getElementById('ws').value));const j=await r.json();
 el.innerHTML='<div class="tool"><span class="t">'+j.path+'</span>\n'+j.items.map(i=>'<a href="#" data-p="'+i.path+'" style="color:#b9f5d2">'+(i.dir?'[dir] ':'')+i.name+'</a>').join(String.fromCharCode(10))+'</div>';
 el.style.display='block';
 el.querySelectorAll('a').forEach(a=>a.onclick=ev=>{ev.preventDefault();inp.value+=' '+a.dataset.p+' ';inp.focus();});};
document.getElementById('f').onsubmit=async e=>{e.preventDefault();window.stopLive&&window.stopLive();let text=inp.value.trim();if(!text)return;
 if(text.startsWith('/')){const parts=text.split(/\s+/);const c=parts[0];
  if(c==='/agent'){mA.onclick();inp.value='';return;} if(c==='/chat'){mC.onclick();inp.value='';return;}
  if(c==='/clear'){document.getElementById('clear').onclick();inp.value='';return;}
  if(c==='/think'){const t=document.getElementById('think');t.checked=!t.checked;inp.value='';return;}
  if(c==='/help'){document.getElementById('helpBtn').onclick();inp.value='';return;}
  if(c==='/skill'&&parts[1]){document.getElementById('skill').value=parts[1];inp.value='';return;}}
 inp.value='';send.disabled=true;add('You',text,'you');history.push({role:'user',content:text});
 const box=add(mode==='agent'?'Beerus agent':'Beerus','','ai'),b=box.querySelector('.b'),t0=performance.now();
 const payload={messages:history,skill:document.getElementById('skill').value,think:document.getElementById('think').checked,model:document.getElementById('model').value,permission:document.getElementById('perm').value,workspace:document.getElementById('ws').value};
 try{const full=await stream(mode==='agent'?'/api/agent':'/api/chat',payload,box,b,t0);
  history.push({role:'assistant',content:full});lastAnswer=full;localStorage.setItem('qwen-history',JSON.stringify(history.slice(-16)));}
 catch(err){b.textContent='Error: '+err.message;}
 send.disabled=false;inp.focus();};
</script></body></html>"""

def ensure_ollama():
    try:
        urllib.request.urlopen(OLLAMA + "/api/version", timeout=2); return
    except Exception:
        env = dict(os.environ, OLLAMA_FLASH_ATTENTION="1", OLLAMA_KV_CACHE_TYPE="q8_0",
                   OLLAMA_NUM_PARALLEL="1", OLLAMA_MAX_LOADED_MODELS="1")
        subprocess.Popen(["ollama", "serve"], env=env, stdout=open("/tmp/ollama.log", "ab"),
                         stderr=subprocess.STDOUT, start_new_session=True)
        for _ in range(30):
            time.sleep(1)
            try:
                urllib.request.urlopen(OLLAMA + "/api/version", timeout=2); return
            except Exception:
                pass

def ollama_chat(msgs, think, tools=None, stream=False, model=None):
    body = {"model": model if model in ("qwen3-abliterated","qwen-abliterated-4b") else MODEL, "messages": msgs, "stream": stream, "think": bool(think),
            "keep_alive": "60m", "options": {"temperature": 0.3, "num_ctx": 16384}}
    if tools:
        body["tools"] = tools
    req = urllib.request.Request(OLLAMA + "/api/chat", data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"})
    return urllib.request.urlopen(req, timeout=600)


MONITOR = """<!doctype html><html><head><meta charset=utf-8><title>Beerus Mission Control</title>
<style>body{background:#050505;color:#e8e8e8;font:15px/1.5 system-ui;margin:0;padding:22px}h1{font-size:26px;margin:0 0 4px}.g{color:#3ddc84}.card{background:#101010;border:1px solid #222;border-radius:12px;padding:14px 16px;margin:12px 0}pre{white-space:pre-wrap;word-break:break-word;background:#0a0a0a;padding:10px;border-radius:8px;max-height:300px;overflow:auto}.t{color:#9ad}button{background:#14261a;color:#b9f5d2;border:1px solid #2a5;border-radius:8px;padding:6px 12px;cursor:pointer}</style></head>
<body><h1>BEERUS <span class=g>MISSION CONTROL</span></h1><div>Whis brain/gate \u2192 Beerus tool. Live: what was passed, thinking/tool actions, connection.</div>
<div class=card id=conn>loading\u2026</div><div id=list></div>
<script>
async function load(){try{const j=await (await fetch('/api/monitor')).json();
document.getElementById('conn').innerHTML='<b>Connection</b> Ollama: '+(j.ollama_ok?'<span class=g>UP</span>':'DOWN')+' \u00b7 model '+(j.loaded?'loaded':'cold')+' \u00b7 GPU '+j.gpu+' \u00b7 handoffs '+j.handoffs.length+' \u00b7 updated '+new Date().toLocaleTimeString();
document.getElementById('list').innerHTML=j.handoffs.slice(0,8).map((h,i)=>'<div class=card><b>'+(h.status==='done'?'✓ ':'● ')+h.title+'</b><div class=t>'+h.skill+' \u00b7 '+h.status+' \u00b7 '+h.id+'</div>'+(h.task?'<details><summary>task Whis passed</summary><pre>'+h.task.replace(/</g,'&lt;')+'</pre></details>':'')+(h.events&&h.events.length?'<details'+(i===0?' open':'')+'><summary>actions ('+h.events.length+')</summary><pre>'+h.events.map(e=>e.type+' '+(e.name||'')+' '+JSON.stringify(e.args||e.output||'').slice(0,220)).join(String.fromCharCode(10)).replace(/</g,'&lt;')+'</pre></details>':'')+(h.final?'<details><summary>final report</summary><pre>'+h.final.replace(/</g,'&lt;')+'</pre></details>':'')+'</div>').join('')||'<div class=card>No handoffs yet.</div>';
}catch(e){document.getElementById('conn').textContent='monitor error '+e}}
load();setInterval(load,3000);
</script></body></html>"""

class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def send_json_line(self, obj):
        self.wfile.write((json.dumps(obj) + "\n").encode()); self.wfile.flush()
    def do_GET(self):
        if self.path in ("/", "/index.html"):
            body = PAGE.encode()
            self.send_response(200); self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body))); self.end_headers(); self.wfile.write(body)
        elif self.path == "/monitor":
            body = MONITOR.encode()
            self.send_response(200); self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body))); self.end_headers(); self.wfile.write(body)
        elif self.path == "/api/monitor":
            import glob
            items = []
            for f in sorted(glob.glob(os.path.join(WORKDIR, "handoffs", "*.json")), reverse=True)[:20]:
                try:
                    it = json.load(open(f)); hid = it.get("id", "")
                    for suf, key in ((".md", "task"), (".events.jsonl", None)):
                        fp = os.path.join(WORKDIR, "handoffs", hid + suf)
                        if os.path.exists(fp):
                            if key: it[key] = open(fp).read()[:8000]
                            else: it["events"] = [json.loads(l) for l in open(fp) if l.strip()][-60:]
                    items.append(it)
                except Exception:
                    pass
            info = {"handoffs": items, "loaded": False, "gpu": "", "ollama_ok": False}
            try:
                ps = json.load(urllib.request.urlopen(OLLAMA + "/api/ps", timeout=3))
                info["ollama_ok"] = True; info["loaded"] = bool(ps.get("models"))
            except Exception: pass
            try:
                info["gpu"] = subprocess.run(["nvidia-smi","--query-gpu=memory.used,memory.total,utilization.gpu","--format=csv,noheader"],capture_output=True,text=True,timeout=5).stdout.strip()
            except Exception: pass
            body = json.dumps(info).encode()
            self.send_response(200); self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body))); self.end_headers(); self.wfile.write(body)
        elif self.path == "/api/handoffs":
            import glob
            items = []
            for f in sorted(glob.glob(os.path.join(WORKDIR, "handoffs", "*.json")), reverse=True)[:5]:
                try:
                    items.append(json.load(open(f)))
                except Exception:
                    pass
            body = json.dumps(items).encode()
            self.send_response(200); self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body))); self.end_headers(); self.wfile.write(body)
        elif self.path.startswith("/api/files"):
            from urllib.parse import urlparse, parse_qs
            q = parse_qs(urlparse(self.path).query)
            base = os.path.expanduser(q.get("path", [WORKDIR])[0])
            home = os.path.expanduser("~")
            if not os.path.abspath(base).startswith(home) or not os.path.isdir(base):
                base = WORKDIR
            items = []
            for n in sorted(os.listdir(base))[:200]:
                fp = os.path.join(base, n)
                items.append({"name": n, "dir": os.path.isdir(fp), "path": fp})
            body = json.dumps({"path": base, "items": items}).encode()
            self.send_response(200); self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body))); self.end_headers(); self.wfile.write(body)
        elif self.path == "/api/status":
            info = {"model": MODEL, "loaded": False, "gpu": ""}
            try:
                ps = json.load(urllib.request.urlopen(OLLAMA + "/api/ps", timeout=3))
                info["loaded"] = bool(ps.get("models"))
                if ps.get("models"):
                    info["size"] = ps["models"][0].get("size_vram", 0)
            except Exception:
                pass
            try:
                info["gpu"] = subprocess.run(
                    ["nvidia-smi", "--query-gpu=memory.used,memory.total,utilization.gpu",
                     "--format=csv,noheader"], capture_output=True, text=True, timeout=5).stdout.strip()
            except Exception:
                pass
            body = json.dumps(info).encode()
            self.send_response(200); self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body))); self.end_headers(); self.wfile.write(body)
        elif self.path == "/health":
            body = json.dumps({"ok": True, "model": MODEL, "agent": True,
                               "skills": list(SKILLS)}).encode()
            self.send_response(200); self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body))); self.end_headers(); self.wfile.write(body)
        else:
            self.send_response(404); self.end_headers()
    def do_POST(self):
        if self.path not in ("/api/chat", "/api/agent"):
            self.send_response(404); self.end_headers(); return
        ensure_ollama()
        payload = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
        skill = get_skill(payload.get("skill", "hunt"))
        msgs = [{"role": "system", "content": skill}] + payload.get("messages", [])[-16:]
        think = payload.get("think", False)
        model = payload.get("model")
        permission = payload.get("permission", "lab")
        workspace = os.path.expanduser(payload.get("workspace") or WORKDIR)
        if not os.path.abspath(workspace).startswith(os.path.expanduser("~")) or not os.path.isdir(workspace):
            workspace = WORKDIR
        tools = TOOLS
        if permission == "readonly":
            tools = [t for t in TOOLS if t["function"]["name"] in ("read_file", "list_dir")]
        self.send_response(200)
        self.send_header("Content-Type", "application/x-ndjson"); self.end_headers()
        try:
            if self.path == "/api/chat":
                with ollama_chat(msgs, think, stream=True, model=model) as r:
                    while True:
                        chunk = r.read(4096)
                        if not chunk: break
                        self.wfile.write(chunk); self.wfile.flush()
            else:
                nudges = 0; seen={}
                for step in range(30):
                    with ollama_chat(msgs, think, tools=tools, model=model) as r:
                        resp = json.load(r)
                    msg = resp["message"]; msgs.append(msg)
                    calls = msg.get("tool_calls") or []
                    if not calls and not (msg.get("content") or "").strip() and nudges < 2:
                        nudges += 1
                        msgs.append({"role": "user", "content":
                            "Continue. Complete EVERY remaining step of the task with tools, "
                            "then give a non-empty final report with raw evidence."})
                        continue
                    if not calls:
                        self.send_json_line({"type": "final", "content": msg.get("content", ""),
                                             "done": True, "eval_count": resp.get("eval_count", 0),
                                             "eval_duration": resp.get("eval_duration", 1)})
                        break
                    for c in calls:
                        fn = c["function"]; args = fn.get("arguments") or {}
                        if isinstance(args, str):
                            args = json.loads(args)
                        self.send_json_line({"type": "tool", "name": fn["name"], "args": args})
                        key=fn["name"]+json.dumps(args,sort_keys=True)
                        seen[key]=seen.get(key,0)+1
                        if seen[key]>=3:
                            out="LOOP BLOCKED: same tool call repeated 3 times. Do something different or write final verdict now."
                        else:
                            out = run_tool(fn["name"], args, cwd=workspace)
                        self.send_json_line({"type": "result", "name": fn["name"], "output": out})
                        msgs.append({"role": "tool", "content": out, "tool_name": fn["name"]})
                else:
                    self.send_json_line({"type": "final", "content": "Stopped after 30 tool steps, sir.",
                                         "done": True, "eval_count": 0, "eval_duration": 1})
        except Exception as e:
            self.send_json_line({"type": "final", "content": "Error: %s" % e, "done": True,
                                 "eval_count": 0, "eval_duration": 1})

if __name__ == "__main__":
    ensure_ollama()
    import threading
    def _warm():
        try:
            ollama_chat([{"role": "user", "content": "ready"}], False).read()
        except Exception:
            pass
    threading.Thread(target=_warm, daemon=True).start()
    print(f"Qwen web agent: http://127.0.0.1:{PORT}", flush=True)
    ThreadingHTTPServer(("127.0.0.1", PORT), H).serve_forever()
