"""HTML player for a batch of drafts (the user's draft-review page): one letter button per scene, the active
letter shown large, a looping video, left/right keys to switch, Space to play/pause.

usage: viewer.py WORK [N ...]   (default: every scene with an OK draft in done.log; the newest draft per scene)
Writes <draft folder>/<Title>_drafts.html next to the videos (relative src, so the browser plays local files)
and opens it. Answer key: letter -> scene, printed and shown on the page.
"""
import html
import json
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import config  # noqa: E402


def main():
    work = os.path.abspath(sys.argv[1])
    cfg = config.load(work)
    only = {int(x) for x in sys.argv[2:]}
    newest = {}
    for line in open(os.path.join(work, "done.log"), encoding="utf-8"):
        p = line.rstrip("\n").split("\t")
        if len(p) >= 5 and p[2].startswith("draft") and p[3] == "OK" and os.path.isfile(p[4]):
            n = int(p[2].split()[1])
            if not only or n in only:
                newest[n] = p[4]
    if not newest:
        raise SystemExit("[VRGDG] no OK drafts found in done.log")
    root = os.path.dirname(os.path.dirname(next(iter(newest.values()))))
    notes = {}
    if os.path.isfile(os.path.join(work, "plan.json")):
        for s in json.load(open(os.path.join(work, "plan.json"), encoding="utf-8"))["scenes"]:
            notes[s["n"]] = f"{s['start']:.1f}-{s['end']:.1f} s"
    items = []
    for k, n in enumerate(sorted(newest)):
        letter = chr(65 + k) if k < 26 else "A" + chr(65 + k - 26)
        rel = os.path.relpath(newest[n], root).replace("\\", "/")
        items.append({"l": letter, "n": n, "src": rel, "note": f"Scene {n} ({notes.get(n, '')})"})
        print(letter, "= scene", n, newest[n])
    page = """<!DOCTYPE html><html><head><meta charset="utf-8"><title>%s drafts</title><style>
body{background:#111;color:#eee;font-family:Segoe UI,Arial;margin:0;padding:16px}
#big{font-size:64px;font-weight:700;color:#f5c542}#note{font-size:20px;margin:4px 0 12px}
button{font-size:22px;margin:3px;padding:8px 14px;background:#333;color:#eee;border:1px solid #555;border-radius:6px}
button.on{background:#f5c542;color:#111}video{width:100%%;max-height:78vh;background:#000}</style></head><body>
<div id="big"></div><div id="note"></div><div id="btns"></div><video id="v" controls autoplay loop></video>
<script>const D=%s;let i=0;const v=document.getElementById('v');
function show(k){i=(k+D.length)%%D.length;v.src=D[i].src;v.play();document.getElementById('big').textContent=D[i].l;
document.getElementById('note').textContent=D[i].note;document.querySelectorAll('button').forEach((b,j)=>b.className=j==i?'on':'');}
D.forEach((d,k)=>{const b=document.createElement('button');b.textContent=d.l+' (S'+d.n+')';b.onclick=()=>show(k);
document.getElementById('btns').appendChild(b);});
document.onkeydown=e=>{if(e.key=='ArrowRight')show(i+1);if(e.key=='ArrowLeft')show(i-1);
if(e.key==' '){e.preventDefault();v.paused?v.play():v.pause();}};show(0);</script></body></html>""" % (
        html.escape(cfg["title"]), json.dumps(items))
    out = os.path.join(root, config.slug(cfg["title"]) + "_drafts.html")
    open(out, "w", encoding="utf-8").write(page)
    print("[VRGDG] viewer:", out)
    subprocess.run(["powershell", "-NoProfile", "-Command", f"Invoke-Item '{out}'"], check=False)


if __name__ == "__main__":
    main()
