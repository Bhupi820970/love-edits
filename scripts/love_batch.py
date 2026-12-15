"""Render every new clip from release tg-dialogue (downloaded into dl/) into love Shorts in out/. Coded logs only."""
import glob, json, os, random, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LEDGER = os.path.join(ROOT, "config", "love_rendered.json")
done = json.load(open(LEDGER)) if os.path.exists(LEDGER) else []
songs = sorted(glob.glob(os.path.join(ROOT, "music", "*.mp3")))
os.makedirs("out", exist_ok=True)
limit = int(os.environ.get("COUNT", "3")); n = 0
for man in sorted(glob.glob("dl/*.json")):
    for i, it in enumerate(json.load(open(man))):
        clip = os.path.join("dl", it.get("file", ""))
        if n >= limit or it.get("file") in done or not os.path.exists(clip): continue
        out = f"out/love-{len(done)+1:04d}.mp4"
        r = subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "love_render.py"), man, str(i), clip, random.choice(songs), out])
        print({0: "L:ok", 3: "L:rej"}.get(r.returncode, "L:fail"), flush=True)
        if r.returncode == 0: done.append(it["file"]); n += 1
        elif r.returncode == 3: done.append(it["file"])   # not romantic: never retry
json.dump(done, open(LEDGER, "w"), indent=1)
print("L:made", n)
