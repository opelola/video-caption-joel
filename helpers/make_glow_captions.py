"""Joel-style GLOW keyword captions -> transparent PNG sequence (PIL).

This ffmpeg build has no libass; captions are rendered as PNGs and composited
with the `overlay` filter. PIL also gives a better soft halo + true pop-in.

Reads an EDL (video-use format) + the per-source Whisper transcript, maps every
word to the OUTPUT timeline using the ACTUAL rendered segment durations
(clips_graded/seg_*.mp4) so captions never drift, chunks into 2-3 word stacked
screens, and emphasises the keyword of each phrase (gold, bigger, brighter glow).

Usage:
  python make_glow_captions.py --edit-dir <edit>            # single source
  python make_glow_captions.py --edit-dir <edit> --edl edl_hookcut.json \
        --transcript transcripts/Raw-footage.json
Then composite: overlay caps_frames/ on top of everything (LAST).
"""
from __future__ import annotations
import argparse, json, re
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from joel_fonts import bold_path

# ---- LOCKED Joel caption look (change only if the user asks) ----------------
W, H, FPS = 1080, 1920, 24
CENTER_Y = int(0.575 * H)
POP, FADE, LEAD, TAIL = 0.13, 0.10, 0.05, 0.45
FONT_PATH = bold_path()   # bundled Poppins-Bold (portable), with OS fallbacks
FS, FS_KEY = 96, 112
SPACE = int(FS * 0.30); LINE_GAP = int(FS * 0.18)
WHITE = (255, 255, 255, 255)
ACCENT = (255, 214, 10, 255)      # gold #FFD60A
HALO = (0, 0, 0, 255)
GLOW_BLUR, KEY_GLOW_BLUR = 14, 6
MAXW = 3

# Per-clip Whisper timing corrections: {original_start_rounded2: new_start}.
# Fill after verifying cut/caption-critical words with timeline_view (waveform).
TIME_FIX: dict[float, float] = {}

STOP = {"a","an","the","to","of","in","is","it","you","your","want","do","this",
        "these","that","with","and","or","for","into","only","need","every","other",
        "must","have","which","are","very","after","so","on","out","up","as"}
POWER = {"job","months","month","3","three","100%","100","possible","ignore","career",
         "path","transition","transitioning","simple","plan","ai","gpt","claude","map",
         "structured","first","learning","new","contain","one","few","things","thing",
         "heard","craft"}

_f = {}
def font(sz):
    if sz not in _f: _f[sz] = ImageFont.truetype(FONT_PATH, sz)
    return _f[sz]
def norm(t): return re.sub(r"[^\w%]", "", t).lower()
def eo(t): return 1 - (1 - t) ** 3

def keyword_index(words):
    best_i, best = -1, -10
    for i, w in enumerate(words):
        n = norm(w)
        s = 1000 + len(n) if n in POWER else (-500 if n in STOP else len(n))
        if s > best: best, best_i = s, i
    if best_i < 0: return -1
    nb = norm(words[best_i])
    return best_i if (nb in POWER or (nb not in STOP and len(nb) >= 4)) else -1

def split_lines(words):
    if len(words) <= 2: return [list(range(len(words)))]
    best = None
    for cut in range(1, len(words)):
        a = sum(len(words[i]) for i in range(cut)); b = sum(len(words[i]) for i in range(cut, len(words)))
        if best is None or abs(a-b) < best[0]: best = (abs(a-b), cut)
    c = best[1]
    return [list(range(c)), list(range(c, len(words)))]

def build_text_layout(words, key_i):
    lines = split_lines(words); dims = []
    for grp in lines:
        wsum = hmax = 0; items = []
        for j, i in enumerate(grp):
            sz = FS_KEY if i == key_i else FS; f = font(sz)
            adv = f.getlength(words[i]); bb = f.getbbox(words[i])
            items.append((words[i], sz, adv, i)); wsum += adv + (SPACE if j>0 else 0)
            hmax = max(hmax, bb[3]-bb[1], sz)
        dims.append((items, wsum, hmax))
    return dims

def render_tile(words, key_i):
    dims = build_text_layout(words, key_i)
    block_w = max(d[1] for d in dims)
    block_h = sum(d[2] for d in dims) + LINE_GAP*(len(dims)-1)
    pad = GLOW_BLUR*3 + 16
    TW, TH = int(block_w+2*pad), int(block_h+2*pad)
    text_l = Image.new("RGBA",(TW,TH),(0,0,0,0)); halo_l = text_l.copy(); key_l = text_l.copy()
    dt, dh, dk = ImageDraw.Draw(text_l), ImageDraw.Draw(halo_l), ImageDraw.Draw(key_l)
    y = pad
    for items, wsum, hmax in dims:
        x = (TW - wsum)/2; cy = y + hmax/2
        for word, sz, adv, i in items:
            f = font(sz); cx = x + adv/2; col = ACCENT if i == key_i else WHITE
            dh.text((cx,cy), word, font=f, fill=HALO, anchor="mm")
            dt.text((cx,cy), word, font=f, fill=col, anchor="mm")
            if i == key_i: dk.text((cx,cy), word, font=f, fill=ACCENT, anchor="mm")
            x += adv + SPACE
        y += hmax + LINE_GAP
    halo = halo_l.filter(ImageFilter.GaussianBlur(GLOW_BLUR))
    keyg = key_l.filter(ImageFilter.GaussianBlur(KEY_GLOW_BLUR))
    keyg.putalpha(keyg.getchannel("A").point(lambda v:int(v*0.8)))
    tile = Image.new("RGBA",(TW,TH),(0,0,0,0))
    tile.alpha_composite(halo); tile.alpha_composite(halo)
    tile.alpha_composite(keyg); tile.alpha_composite(text_l)
    return tile

def probe_dur(p):
    import subprocess
    out = subprocess.run(["ffprobe","-v","error","-show_entries","format=duration",
        "-of","default=noprint_wrappers=1:nokey=1", str(p)], capture_output=True, text=True)
    return float(out.stdout.strip())

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--edit-dir", type=Path, default=Path("edit"))
    ap.add_argument("--edl", type=Path, default=None)
    ap.add_argument("--transcript", type=Path, default=None)
    ap.add_argument("--out", type=Path, default=None)
    a = ap.parse_args()
    edit = a.edit_dir.resolve()
    edl_path = a.edl if a.edl else (edit/"edl_hookcut.json")
    edl = json.loads(Path(edl_path).read_text())
    # transcript: explicit, else the first cached one
    tpath = a.transcript or next((edit/"transcripts").glob("*.json"))
    tr = json.loads(Path(tpath).read_text())
    outdir = a.out or (edit/"caps_frames")
    clips = sorted((edit/"clips_graded").glob("seg_*.mp4"))

    words = []
    for w in (x for x in tr["words"] if x.get("type") == "word"):
        w = dict(w)
        if round(w["start"],2) in TIME_FIX:
            w["start"] = TIME_FIX[round(w["start"],2)]
            if w["end"] < w["start"]: w["end"] = w["start"]+0.3
        if w["text"].strip() == "%" and words:
            words[-1]["text"] += "%"; words[-1]["end"] = w["end"]; continue
        words.append(w)

    durs = [probe_dur(c) for c in clips]
    assert len(durs) == len(edl["ranges"]), f"{len(durs)} clips vs {len(edl['ranges'])} ranges (render base first)"

    chunks, offset = [], 0.0
    for r, bdur in zip(edl["ranges"], durs):
        rs, re_ = float(r["start"]), float(r["end"])
        seg = [w for w in words if w["start"] >= rs-0.02 and w["start"] < re_-0.06]
        cur = []
        for w in seg:
            cur.append((min(w["start"]-rs, bdur)+offset, w["text"]))
            if len(cur) >= MAXW or w["text"].rstrip()[-1:] in ".?!":
                chunks.append([cur[0][0], offset+bdur, [c[1] for c in cur]]); cur = []
        if cur: chunks.append([cur[0][0], offset+bdur, [c[1] for c in cur]])
        offset += bdur

    chunks.sort(key=lambda c: c[0])
    merged = []
    for c in chunks:
        if len(c[2]) == 1 and norm(c[2][0]) in STOP and merged: merged[-1][2] += c[2]
        else: merged.append(c)
    chunks = merged
    for i in range(len(chunks)): chunks[i][0] = max(0.0, chunks[i][0]-LEAD)
    for i in range(len(chunks)-1): chunks[i][1] = chunks[i+1][0]
    chunks[-1][1] += TAIL
    total = offset

    print(f"{len(chunks)} caption screens, {total:.2f}s")
    tiles = [render_tile(c[2], keyword_index(c[2])) for c in chunks]
    outdir.mkdir(exist_ok=True)
    for old in outdir.glob("*.png"): old.unlink()
    blank = Image.new("RGBA",(W,H),(0,0,0,0))
    for fi in range(int(round(total*FPS))+1):
        t = fi/FPS; frame = None
        for (cs,ce,_),tile in zip(chunks,tiles):
            if cs <= t < ce:
                s = 0.86+0.14*eo(min(1.0,(t-cs)/POP)); al = eo(min(1.0,(t-cs)/FADE))
                sw, sh = max(1,int(tile.width*s)), max(1,int(tile.height*s))
                st = tile.resize((sw,sh), Image.LANCZOS)
                if al < 1.0: st.putalpha(st.getchannel("A").point(lambda v:int(v*al)))
                frame = blank.copy(); frame.alpha_composite(st,(W//2-sw//2, CENTER_Y-sh//2)); break
        (frame or blank).save(outdir/f"f_{fi:05d}.png")
    print(f"wrote frames -> {outdir}")

if __name__ == "__main__":
    main()
