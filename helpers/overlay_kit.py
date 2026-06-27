"""Joel-style b-roll OVERLAYS -> transparent PNG sequence (PIL).

B-roll in Joel style = floating cards ON TOP of the talking head (never a
cutaway). Cards live in the TOP band (above the head), clean white with soft
shadow + gold accents, pop-in/out, and compose UNDER the captions.

This file is a KIT: reusable card/draw helpers + 4 example overlay builders
(timeline, noise-strike, chat-bar, roadmap). EDIT the `OVERLAYS` list at the
bottom per clip (text, timings, which patterns), then run. Output frames get
overlaid under the caption frames in the final composite.

Usage: python overlay_kit.py --edit-dir <edit> [--duration 23.0]
"""
from __future__ import annotations
import argparse, math
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from joel_fonts import bold_path, regular_path

W, H, FPS = 1080, 1920, 24
BOLD = bold_path()        # bundled Poppins-Bold (portable), with OS fallbacks
REG  = regular_path()     # bundled Poppins-Regular
INK  = (24,24,27,255); SUB=(120,120,128,255); WHITE=(255,255,255,255)
GOLD = (242,178,0,255); RED=(255,59,48,255); CHIP=(236,236,239,255)
APP, DIS = 0.22, 0.20

_f = {}
def fb(sz): _f.setdefault(("b",sz), ImageFont.truetype(BOLD,sz)); return _f[("b",sz)]
def fr(sz): _f.setdefault(("r",sz), ImageFont.truetype(REG,sz)); return _f[("r",sz)]
def eo(t): return 1-(1-t)**3
def clamp(v,a=0.0,b=1.0): return max(a,min(b,v))

def soft_card(canvas, box, r=30, fill=WHITE, sh_a=70, blur=16, dy=10):
    sh = Image.new("RGBA", canvas.size, (0,0,0,0)); d = ImageDraw.Draw(sh)
    x0,y0,x1,y1 = box
    d.rounded_rectangle([x0,y0+dy,x1,y1+dy], r, fill=(0,0,0,sh_a))
    canvas.alpha_composite(sh.filter(ImageFilter.GaussianBlur(blur)))
    ImageDraw.Draw(canvas).rounded_rectangle(box, r, fill=fill)

def ctext(d, cx, cy, s, font, fill): d.text((cx,cy), s, font=font, fill=fill, anchor="mm")

# ---------- example overlay builders (adapt per clip) -----------------------
def draw_timeline(c, t, dur, title="GET HIRED IN 3 MONTHS", nodes=("M1","M2","M3")):
    soft_card(c, [30,40,730,200], r=34); d = ImageDraw.Draw(c)
    ctext(d, 380, 78, title, fb(28), INK)
    x0,x1,y = 80,560,140
    d.rounded_rectangle([x0,y-9,x1,y+9], 9, fill=CHIP)
    p = eo(clamp((t-0.2)/(dur-0.7)))
    d.rounded_rectangle([x0,y-9,x0+int((x1-x0)*p),y+9], 9, fill=GOLD)
    xs = [x0,(x0+x1)//2,x1]
    for i,lx in enumerate(xs):
        on = p >= i/2-0.02
        d.ellipse([lx-16,y-16,lx+16,y+16], fill=GOLD if on else CHIP)
        ctext(d, lx, y+44, nodes[i], fb(24), INK if on else SUB)
    if p > 0.9:
        soft_card(c, [600,y-34,712,y+34], r=30, fill=GOLD, sh_a=40, blur=8, dy=4)
        d = ImageDraw.Draw(c)
        d.line([624,y,642,y+16], fill=WHITE, width=7); d.line([642,y+16,676,y-18], fill=WHITE, width=7)

def draw_noise(c, t, dur, items=("Expensive bootcamps","100 random tutorials","A 4-year degree")):
    for i,s in enumerate(items):
        ap = clamp((t-i*0.12)/0.25)
        if ap <= 0: continue
        dim = clamp((t-1.0)/0.4); a = int(255*(1-0.55*dim)*eo(ap)); y0 = 30+i*108
        layer = Image.new("RGBA", c.size, (0,0,0,0))
        soft_card(layer, [40,y0,600,y0+86], r=24, fill=CHIP, sh_a=40, blur=10)
        dl = ImageDraw.Draw(layer)
        dl.ellipse([66,y0+26,102,y0+62], outline=RED, width=6); dl.line([74,y0+34,94,y0+54], fill=RED, width=6)
        dl.text((128,y0+43), s, font=fb(34), fill=INK, anchor="lm")
        layer.putalpha(layer.getchannel("A").point(lambda v:int(v*a/255))); c.alpha_composite(layer)
    sw = clamp((t-0.95)/0.4)
    if sw > 0:
        ImageDraw.Draw(c).line([40,40,40+int(eo(sw)*580),360], fill=RED, width=14)

def _tab(c, box, label, active):
    soft_card(c, box, r=26, fill=GOLD if active else CHIP, sh_a=30, blur=7, dy=4)
    ctext(ImageDraw.Draw(c), (box[0]+box[2])//2, (box[1]+box[3])//2, label, fb(28), INK if active else SUB)

def draw_chatbar(c, t, dur, prompt="Build a 3-month plan to get hired", switch_at=2.25,
                 tabs=("ChatGPT","Claude")):
    second = t >= switch_at
    _tab(c, [70,30,280,86], tabs[0], not second); _tab(c, [296,30,470,86], tabs[1], second)
    soft_card(c, [40,110,900,226], r=40); d = ImageDraw.Draw(c)
    d.ellipse([70,142,124,196], fill=GOLD)
    cx,cy,R,i = 97,169,15,5
    d.polygon([(cx,cy-R),(cx+i,cy-i),(cx+R,cy),(cx+i,cy+i),(cx,cy+R),(cx-i,cy+i),(cx-R,cy),(cx-i,cy-i)], fill=WHITE)
    n = int(clamp((t-0.4)/1.5)*len(prompt)); shown = prompt[:n]
    d.text((150,168), shown, font=fr(34), fill=INK, anchor="lm")
    if (t*2)%1 < 0.5 and n < len(prompt):
        cw = d.textlength(shown, font=fr(34)); d.line([150+cw+4,150,150+cw+4,186], fill=SUB, width=3)
    sr = int(30*(1.0+0.08*math.sin(t*7)))
    d.ellipse([840-sr,168-sr,840+sr,168+sr], fill=GOLD); d.polygon([(830,156),(854,168),(830,180)], fill=WHITE)

def draw_roadmap(c, t, dur, title="3-MONTH PLAN",
                 rows=(("Month 1","Foundations"),("Month 2","Build projects"),("Month 3","Apply + interview")),
                 tease="1.", tease_at=1.9):
    soft_card(c, [30,30,870,390], r=34); d = ImageDraw.Draw(c)
    d.text((70,70), title, font=fb(34), fill=INK, anchor="lm"); d.rounded_rectangle([70,96,250,104], 4, fill=GOLD)
    for i,(m,lab) in enumerate(rows):
        ap = clamp((t-0.3-i*0.55)/0.4)
        if ap <= 0: continue
        y = 150+i*62; dx = int((1-eo(ap))*30)
        d.ellipse([74,y-9,92,y+9], fill=GOLD)
        d.text((112-dx,y), m, font=fb(30), fill=INK, anchor="lm"); d.text((270-dx,y), f"· {lab}", font=fr(30), fill=SUB, anchor="lm")
    if t >= tease_at:
        d.text((70,348), "It should contain:", font=fr(28), fill=SUB, anchor="lm")
        d.text((360,348), tease, font=fb(40), fill=GOLD, anchor="lm")
        if (t*2)%1 < 0.5: d.line([408,330,408,366], fill=GOLD, width=4)

# ---------- EDIT PER CLIP: windows, anchors, content ------------------------
# anchor = top-left of the card canvas on the 1080x1920 frame (keep in TOP band).
OVERLAYS = [
    dict(s=0.30,  e=2.45,  draw=draw_timeline, size=(760,240), anchor=(160,150)),
    dict(s=4.05,  e=6.50,  draw=draw_noise,    size=(660,400), anchor=(210,110)),
    dict(s=15.90, e=18.80, draw=draw_chatbar,  size=(960,260), anchor=(60,140)),
    dict(s=18.95, e=23.05, draw=draw_roadmap,  size=(920,430), anchor=(80,95)),
]

def pop(lt, dur):
    if lt < APP: a = eo(lt/APP); return 0.93+0.07*a, a
    if lt > dur-DIS: return 1.0, clamp((dur-lt)/DIS)
    return 1.0, 1.0

def place(frame, cv, anchor, scale, alpha):
    cw,ch = cv.size
    if scale != 1.0:
        nw,nh = max(1,int(cw*scale)), max(1,int(ch*scale)); cv = cv.resize((nw,nh), Image.LANCZOS)
    else: nw,nh = cw,ch
    if alpha < 1.0: cv.putalpha(cv.getchannel("A").point(lambda v:int(v*alpha)))
    frame.alpha_composite(cv, (int(anchor[0]+(cw-nw)/2), int(anchor[1]+(ch-nh)/2)))

def probe_dur(p):
    import subprocess
    out = subprocess.run(["ffprobe","-v","error","-show_entries","format=duration",
        "-of","default=noprint_wrappers=1:nokey=1", str(p)], capture_output=True, text=True)
    return float(out.stdout.strip()) if out.stdout.strip() else 0.0

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--edit-dir", type=Path, default=Path("edit"))
    ap.add_argument("--duration", type=float, default=None)
    a = ap.parse_args(); edit = a.edit_dir.resolve()
    total = a.duration or probe_dur(edit/"hookcut_base.mp4") or 23.0
    outdir = edit/"overlays_frames"; outdir.mkdir(exist_ok=True)
    for p in outdir.glob("*.png"): p.unlink()
    blank = Image.new("RGBA",(W,H),(0,0,0,0)); n = 0
    for fi in range(int(round(total*FPS))+1):
        t = fi/FPS; frame = blank.copy(); drew = False
        for ov in OVERLAYS:
            if ov["s"] <= t < ov["e"]:
                cv = Image.new("RGBA", ov["size"], (0,0,0,0))
                ov["draw"](cv, t-ov["s"], ov["e"]-ov["s"])
                sc,al = pop(t-ov["s"], ov["e"]-ov["s"]); place(frame, cv, ov["anchor"], sc, al); drew = True
        frame.save(outdir/f"f_{fi:05d}.png"); n += drew
    print(f"wrote {int(round(total*FPS))+1} frames ({n} with overlay) -> {outdir}")

if __name__ == "__main__":
    main()
