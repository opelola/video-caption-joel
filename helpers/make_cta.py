"""Joel-style 'FOLLOW FOR PART 2' end card -> opaque PNG sequence (~2.5s).

BG = a late frame of the video (save it as <edit>/cta_bg.png first, e.g.
  ffmpeg -ss <near_end> -i final.mp4 -frames:v 1 <edit>/cta_bg.png )
settling into a darkened + blurred version, with the glow caption style
("FOLLOW / FOR PART 2", PART 2 gold) and a pulsing gold follow button.

Usage: python make_cta.py --edit-dir <edit> [--line1 FOLLOW --line2a FOR --line2b "PART 2"]

After rendering, append + mix music in ONE ffmpeg pass (example):
  ffmpeg -y -i final_main.mp4 -framerate 24 -i <edit>/cta_frames/f_%05d.png -i <edit>/music_bed.wav \
   -filter_complex "[0:v]setsar=1[mv];[1:v]format=yuv420p,setsar=1[cv];[mv][cv]concat=n=2:v=1:a=0[vout];\
   [0:a]apad=pad_dur=2.6[vo];[2:a]aresample=48000,volume=0.18[mus];\
   [vo][mus]amix=inputs=2:duration=longest:normalize=0,loudnorm=I=-14:TP=-1:LRA=11[aout]" \
   -map "[vout]" -map "[aout]" -shortest -c:v libx264 -preset fast -crf 18 -pix_fmt yuv420p \
   -c:a aac -b:a 192k -ar 48000 -movflags +faststart OUT.mp4
"""
from __future__ import annotations
import argparse, math
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from joel_fonts import bold_path

W, H, FPS, DUR = 1080, 1920, 24, 2.5
BOLD = bold_path()        # bundled Poppins-Bold (portable), with OS fallbacks
GOLD = (255,214,10,255); WHITE=(255,255,255,255); INK=(20,20,22,255)

def fb(sz): return ImageFont.truetype(BOLD, sz)
def eo(t): return 1-(1-t)**3
def clamp(v,a=0.0,b=1.0): return max(a,min(b,v))

def glow_text(canvas, cx, cy, s, font, fill, blur=12):
    bb = font.getbbox(s); tw, th = bb[2]-bb[0], bb[3]-bb[1]; pad = blur*3+20
    tile = Image.new("RGBA", (int(tw+2*pad), int(th+2*pad)), (0,0,0,0)); d = ImageDraw.Draw(tile)
    cxx, cyy = tile.width/2, tile.height/2
    halo = Image.new("RGBA", tile.size, (0,0,0,0))
    ImageDraw.Draw(halo).text((cxx,cyy), s, font=font, fill=(0,0,0,255), anchor="mm")
    halo = halo.filter(ImageFilter.GaussianBlur(blur))
    tile.alpha_composite(halo); tile.alpha_composite(halo)
    d.text((cxx,cyy), s, font=font, fill=fill, anchor="mm")
    canvas.alpha_composite(tile, (int(cx-tile.width/2), int(cy-tile.height/2)))

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--edit-dir", type=Path, default=Path("edit"))
    ap.add_argument("--line1", default="FOLLOW")
    ap.add_argument("--line2a", default="FOR")
    ap.add_argument("--line2b", default="PART 2")
    ap.add_argument("--btn", default="FOLLOW")
    a = ap.parse_args(); edit = a.edit_dir.resolve()
    sharp = Image.open(edit/"cta_bg.png").convert("RGBA")
    dark = Image.eval(sharp, lambda v:int(v*0.42)).filter(ImageFilter.GaussianBlur(16))
    outdir = edit/"cta_frames"; outdir.mkdir(exist_ok=True)
    for p in outdir.glob("*.png"): p.unlink()
    for fi in range(int(round(DUR*FPS))):
        t = fi/FPS; settle = eo(clamp(t/0.30))
        frame = Image.blend(sharp, dark, settle).convert("RGBA")
        frame.alpha_composite(Image.new("RGBA",(W,H),(0,0,0,int(90*settle))))
        ta = eo(clamp((t-0.12)/0.28)); ts = 0.9+0.1*ta
        if ta > 0:
            layer = Image.new("RGBA",(W,H),(0,0,0,0)); md = ImageDraw.Draw(layer)
            glow_text(layer, W/2, 720, a.line1, fb(132), WHITE, blur=14)
            f2 = fb(100)
            w1 = md.textlength(a.line2a, font=f2); wsp = md.textlength(" ", font=f2); w2 = md.textlength(a.line2b, font=f2)
            x0 = W/2-(w1+wsp+w2)/2
            glow_text(layer, x0+w1/2, 862, a.line2a, f2, WHITE, blur=12)
            glow_text(layer, x0+w1+wsp+w2/2, 862, a.line2b, f2, GOLD, blur=12)
            if ts != 1.0:
                nw,nh = int(W*ts),int(H*ts); layer = layer.resize((nw,nh), Image.LANCZOS)
                frame.alpha_composite(layer, (int((W-nw)/2),int((H-nh)/2)))
            else: frame.alpha_composite(layer)
        ba = eo(clamp((t-0.45)/0.3))
        if ba > 0:
            pulse = 1.0+0.05*math.sin(t*7); bw,bh = int(440*pulse),int(120*pulse); bx,by = W//2,1070
            btn = Image.new("RGBA",(W,H),(0,0,0,0)); d = ImageDraw.Draw(btn)
            d.rounded_rectangle([bx-bw//2,by-bh//2,bx+bw//2,by+bh//2], bh//2, fill=GOLD)
            d.line([bx-118,by,bx-78,by], fill=INK, width=10); d.line([bx-98,by-20,bx-98,by+20], fill=INK, width=10)
            d.text((bx+20,by), a.btn, font=fb(54), fill=INK, anchor="mm")
            if ba < 1.0: btn.putalpha(btn.getchannel("A").point(lambda v:int(v*ba)))
            frame.alpha_composite(btn)
        frame.convert("RGB").save(outdir/f"f_{fi:05d}.png")
    print(f"wrote {int(round(DUR*FPS))} CTA frames -> {outdir}")

if __name__ == "__main__":
    main()
