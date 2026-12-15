"""Love / cute Short in the style of BiBi's IG reels: movie scene in a rounded card on black, soft top line in mixed
fonts (serif + italic accent), the spoken line as a clean yellow subtitle under the card, soft music low underneath.
usage: love_render.py manifest.json index clip.mp4 song.mp3 out.mp4   (manifest from tg_source.py)"""
import json, os, re, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONT_DIR = os.path.join(ROOT, "fonts")
W, H, CW, R = 1080, 1920, 1000, 46

def sh(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode: raise RuntimeError(r.stderr[-600:])
    return r.stdout
def dur(p): return float(sh(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p]).strip())
def wh(p):
    w, h = sh(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height", "-of", "csv=p=0", p]).strip().split(",")[:2]
    return int(w), int(h)
def t(x):
    x = max(0, x); return f"{int(x//3600)}:{int(x%3600//60):02d}:{x%60:05.2f}"
def esc(s): return s.replace("\\", "").replace("{", "(").replace("}", ")")

def top_line(item, cid=""):
    if item.get("from_plan") and 2 <= len(str(item.get("hook","")).split()) <= 14: return item["hook"].strip()   # 0) Drive plan file
    import drive_scripts
    o = drive_scripts.get(cid) if cid else None          # 1) script written in Drive by Gemini/Grok app
    if o and 2 <= len(str(o.get("top", "")).split()) <= 14: return str(o["top"]).strip().strip('"')
    from tg_common import gemini_json                     # 2) fallback: API
    talk = " / ".join(l["t"] for l in item["lines"])
    try:
        r = gemini_json(f"""Write the soft top text for a romantic/wholesome YouTube Short of this movie moment.
Dialogue: {talk}
Rules: 4-9 words, gentle, relatable, like hopecore/love reels ("love is easy with the right person", "we don't meet people by accident").
Mark ONE or TWO words to accent with *stars*. No emojis, no hashtags, no movie name. Return JSON {{"top": "..."}}""", 0.9)
        s = (r.get("top") or "").strip().strip('"')
        if 3 <= len(s.split()) <= 12: return s
    except Exception: pass
    return "some people just *feel* like home"

GATE = """These {n} frames are from one short movie/series clip for a LOVE / romance Shorts channel.
Accept ONLY if: a woman/girl, or a romantic couple (two people with romantic chemistry, incl. animated Disney/Pixar couples),
is clearly visible as a main subject, AND the mood is romantic, tender, longing or heartbreak.
Reject: men only, no woman on screen, action/war/violence/politics/business, crowds, text-heavy or watermark-heavy frames.
Return JSON {{"ok": true/false, "woman": true/false, "couple": true/false, "mood": "one word", "why": "short"}}"""

def groq_vision(prompt, imgs):
    import base64, urllib.request
    keys = [os.environ[k] for k in sorted(os.environ) if re.fullmatch(r"GROQ_API_KEY(_\d+)?", k) and os.environ[k]]
    content = [{"type": "text", "text": prompt}] + [{"type": "image_url", "image_url": {"url": "data:image/jpeg;base64," + base64.b64encode(open(p, "rb").read()).decode()}} for p in imgs[:5]]
    body = json.dumps({"model": "meta-llama/llama-4-scout-17b-16e-instruct", "messages": [{"role": "user", "content": content}],
                       "response_format": {"type": "json_object"}, "temperature": 0.2}).encode()
    for k in keys:
        try:
            req = urllib.request.Request("https://api.groq.com/openai/v1/chat/completions", data=body,
                                         headers={"Authorization": f"Bearer {k}", "Content-Type": "application/json", "User-Agent": "lv/1"})
            with urllib.request.urlopen(req, timeout=90) as r: return json.loads(json.loads(r.read())["choices"][0]["message"]["content"])
        except Exception: print("Q:x", flush=True)
    raise RuntimeError("groq failed")

def romance_ok(clip):
    """Vision gate: the clip must show a woman or a romantic couple and feel romantic. Fails closed."""
    import tempfile
    d = dur(clip); tmp = tempfile.mkdtemp(); imgs = []
    for i in range(4):
        p = os.path.join(tmp, f"{i}.jpg")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{d*(i+0.5)/4:.2f}", "-i", clip, "-frames:v", "1", "-vf", "scale=480:-2", p])
        if os.path.exists(p): imgs.append(p)
    prompt = GATE.format(n=len(imgs))
    try:
        from tg_common import gemini_json
        r = gemini_json(prompt, 0.1, images=imgs)
    except Exception:
        try: r = groq_vision(prompt, imgs)
        except Exception: return False
    return bool(r.get("ok")) and bool(r.get("woman") or r.get("couple"))

def mask(cw, ch, path):
    from PIL import Image, ImageDraw
    m = Image.new("L", (cw, ch), 0); ImageDraw.Draw(m).rounded_rectangle([0, 0, cw - 1, ch - 1], R, fill=255); m.save(path)

def main(man, idx, clip, song, out):
    item = json.load(open(man))[int(idx)]
    if os.environ.get("SKIP_GATE") != "1" and not romance_ok(clip):
        print("L:notlove"); sys.exit(3)
    lines = item["lines"]; d = dur(clip); total = d + 0.8
    sw, shh = wh(clip); ch = int(round(CW * shh / sw / 2) * 2); ch = min(ch, 1100)
    cy = (H - ch) // 2 - 60
    mp = os.path.abspath(out + ".mask.png"); mask(CW, ch, mp)
    top = top_line(item, os.path.splitext(os.path.basename(clip))[0])
    # mixed fonts: normal words white serif, accented words italic peach
    top_ass = " ".join(("{\\fnPoppins\\i1\\c&H9FC8FF&}" + esc(w.strip("*")) + "{\\fnPlayfair Display\\i0\\c&HFFFFFF&}") if w.startswith("*") else esc(w)
                       for w in top.split())
    head = (f"[Script Info]\nScriptType: v4.00+\nPlayResX: {W}\nPlayResY: {H}\nWrapStyle: 0\n\n[V4+ Styles]\n"
            "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding\n"
            # white top bar hook (BiBi Dec 16): black bold text on a white box, sitting just above the picture
            f"Style: Top,Montserrat,54,&H00000000,&H00000000,&H00FFFFFF,&H00FFFFFF,1,0,0,0,100,100,0,0,3,22,0,2,70,70,{H - cy + 34},1\n"
            # caption INSIDE the picture, near its bottom edge (never on faces)
            f"Style: Sub,Montserrat,46,&H0000E6FF,&H0000E6FF,&H00000000,&H96000000,1,0,0,0,100,100,0,0,1,3,1,2,80,80,{H - (cy + ch) + 26},1\n\n"
            "[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n")
    top_ass = esc(top.replace("*", "").strip())          # plain black text on the white bar
    ev = [f"Dialogue: 1,{t(0)},{t(total)},Top,,0,0,0,,{{\\fad(300,0)}}{top_ass}"]
    pos = 0.0
    for l in lines:     # one subtitle per spoken line, sentence case like the refs
        ln = l["end"] - l["start"]; txt = esc(l["t"].strip())
        at = float(l.get("at", pos))                     # plan clips keep the scene around lines: real spot in the clip
        if txt: ev.append(f"Dialogue: 0,{t(at)},{t(at + ln)},Sub,,0,0,0,,{{\\fad(120,120)}}{txt}")
        pos = at + ln
    ass = os.path.abspath(out + ".ass"); open(ass, "w").write(head + "\n".join(ev) + "\n")
    v = (f"color=c=black:s={W}x{H}:r=30:d={total:.2f}[bg];"
         f"[0:v]scale={CW}:{ch}:force_original_aspect_ratio=increase,crop={CW}:{ch},setsar=1,eq=saturation=0.92:contrast=1.03,format=rgba[c];"
         f"[2:v]format=gray,scale={CW}:{ch}[m];[c][m]alphamerge[card];"
         f"[bg][card]overlay=(W-w)/2:{cy}:shortest=0,tpad=stop_mode=clone:stop_duration=0.8,trim=0:{total:.2f},subtitles='{ass}':fontsdir='{FONT_DIR}',format=yuv420p[vout];"
         f"[0:a]apad=pad_dur=0.8,loudnorm=I=-15:TP=-1.5[dl];"
         f"[1:a]atrim=0:{total+0.3:.2f},asetpts=PTS-STARTPTS,volume=0.16,afade=t=in:d=0.6,afade=t=out:st={total-0.6:.2f}:d=0.6[mus];"
         f"[dl][mus]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.95[aout]")
    sh(["ffmpeg", "-y", "-v", "error", "-i", clip, "-ss", os.environ.get("SONG_START", "20"), "-i", song, "-loop", "1", "-i", mp,
        "-filter_complex", v, "-map", "[vout]", "-map", "[aout]", "-t", f"{total:.2f}", "-c:v", "libx264", "-preset", "slow",
        "-crf", "18", "-r", "30", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", out])
    json.dump({"top": top, "seconds": round(total, 2), "title": item["title"], "lines": [l["t"] for l in lines]}, open(out + ".json", "w"), indent=1)
    print("OK")
if __name__ == "__main__": main(*sys.argv[1:6])
