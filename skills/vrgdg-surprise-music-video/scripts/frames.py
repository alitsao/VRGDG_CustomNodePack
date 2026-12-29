"""H3 Image sheets and start frames from WORK/frames.json, with retries and a crash restart.

frames.py WORK ID [ID ...]             render these ids, one picture each -> output/<Title> frames/sIIII_00001_.png
frames.py WORK grid NAME ID [ID ...]   tile the newest picture of each id -> WORK/review/NAME.jpg
frames.py WORK pick S [S ...]          a page where the user picks between several ideas per scene; opens in the browser

Ids: 9001, 9002 ... are character sheets; scene * 100 + attempt are start frames (301 = scene 3, first try).
A new wording gets a new id, so nothing is overwritten. Keep the old "seed" when only one thing should change.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import h3_image as T
from common import ASSETS, OUT, clear, ensure_up, ff, logger, project, read, scenes, wait_idle


def newest(folder, i):
    f = T.newest(folder, i)
    if not f:
        raise SystemExit(f"no picture yet for id {i}")
    return f"{folder}/{f}"


def grid(work, folder, name, ids):
    cols = 2 if len(ids) <= 4 else 3 if len(ids) <= 9 else 4
    args, chain = [], []
    for k, i in enumerate(ids):
        args += ["-i", newest(folder, i)]
        chain.append(f"[{k}:v]scale=720:405,drawtext=text='{i}':fontsize=30:fontcolor=yellow:box=1:boxcolor=black@0.6:x=8:y=8[v{k}]")
    if len(ids) == 1:
        graph = chain[0].replace("[v0]", "")
    else:
        layout = "|".join(f"{k % cols * 720}_{k // cols * 405}" for k in range(len(ids)))
        graph = ";".join(chain) + ";" + "".join(f"[v{k}]" for k in range(len(ids))) + f"xstack=inputs={len(ids)}:fill=black:layout={layout}"
    os.makedirs(work + "/review", exist_ok=True)
    ff(*args, "-filter_complex", graph, "-frames:v", 1, "-q:v", 3, f"{work}/review/{name}.jpg")
    print(f"{work}/review/{name}.jpg")


def pick_page(work, p, cfg, folder, nums):
    words, data = read(work + "/words.json"), []
    page = folder + "/PICK"
    os.makedirs(page, exist_ok=True)
    for s in (x for x in scenes(work) if x["n"] in nums):
        opts = []
        for k, i in enumerate(sorted(int(k) for k in cfg["frames"] if int(k) // 100 == s["n"] and T.newest(folder, int(k))), 1):
            src = newest(folder, i)
            ff("-i", src, "-vf", "scale=960:-2", "-q:v", 3, f"{page}/{i}.jpg")
            opts.append({"n": k, "id": i, "full": "../" + os.path.basename(src), "thumb": f"{i}.jpg", "cap": cfg["frames"][str(i)].get("note", "")})
        sung = " ".join(w["text"] for w in words if s["start"] <= (w["start"] + w["end"]) / 2 < s["end"])
        data.append({"scene": s["n"], "room": s.get("area", ""), "start": s["start"], "end": s["end"], "lines": [sung] if sung else [], "opts": opts})
    key = "-".join([p["title"].lower().replace(" ", "-"), *map(str, nums)])
    h = open(ASSETS + "/pick_page.html", encoding="utf-8").read()
    for a, b in (("__KEY__", key), ("__FILE__", key + "-picks.json"), ("__TITLE__", p["title"]), ("__DATA__", json.dumps(data))):
        h = h.replace(a, b)
    out = f"{page}/pick {key}.html"
    with open(out, "w", encoding="utf-8") as fh:
        fh.write(h)
    print(out)
    os.startfile(os.path.normpath(out))


def main():
    if len(sys.argv) < 3:
        raise SystemExit(__doc__)
    work = os.path.abspath(sys.argv[1]).replace("\\", "/")
    p, cfg, a = project(work), T.load(work), sys.argv[2:]
    cfg["out_folder"] = p["title"] + " frames"
    folder = f"{OUT}/{cfg['out_folder']}"
    if a[0] == "grid":
        return grid(work, folder, a[1], [int(x) for x in a[2:]])
    if a[0] == "pick":
        return pick_page(work, p, cfg, folder, [int(x) for x in a[1:]])
    ids, log, failed = [int(x) for x in a], logger(work + "/frames.log"), []
    missing = [i for i in ids if str(i) not in cfg["frames"]]
    if missing:
        raise SystemExit(f"not in frames.json: {missing}")
    for i in ids:
        T.build(cfg, i, 0)                 # every prompt and reference must be complete before anything renders
    for i in ids:
        if T.newest(folder, i):
            log(f"s{i:04d} already has a picture, skipped")
            continue
        for k in (1, 2, 3):
            ensure_up(log)
            wait_idle(log)
            clear()
            try:
                f = T.render(work, cfg, i, 0)
            except Exception as e:
                f = None
                log(f"s{i:04d} error {e}")
            if f:
                log(f"s{i:04d} OK {folder}/{f}")
                break
            log(f"s{i:04d} FAILED try {k}")
        else:
            failed.append(i)
    clear()
    log(f"FAILED frames {failed}" if failed else "FRAMES DONE")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
