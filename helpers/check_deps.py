"""Preflight 'doctor' for video-caption-joel. Run this FIRST.

Policy (decided with the user):
  - pip packages (Pillow, numpy, openai-whisper) -> AUTO-INSTALL silently.
  - system / heavy bits (ffmpeg, a cached Whisper model) -> REPORT with the fix
    command, don't silently pull (ffmpeg is system-level; the model is ~0.1-1.5GB).

Exit code 0 = good to render. Non-zero = a hard dep is missing (see report).

Usage: python helpers/check_deps.py
"""
from __future__ import annotations
import shutil, subprocess, sys
from pathlib import Path

PIP = {"PIL": "pillow", "numpy": "numpy", "whisper": "openai-whisper"}
ok = True
notes: list[str] = []

def line(sym, msg): print(f"  {sym} {msg}")

def ensure_pip(mod, pkg):
    try:
        __import__(mod); return True
    except ImportError:
        line("…", f"{pkg} missing — installing (pip)…")
        r = subprocess.run([sys.executable, "-m", "pip", "install", "--quiet", pkg])
        try:
            __import__(mod); return True
        except ImportError:
            notes.append(f"pip install {pkg}  (auto-install failed — run manually)")
            return False

print("video-caption-joel — preflight\n")

print("Python libraries (auto-installed):")
for mod, pkg in PIP.items():
    if ensure_pip(mod, pkg): line("✅", f"{pkg}")
    else: line("❌", f"{pkg}"); ok = False

print("\nSystem tools:")
for tool in ("ffmpeg", "ffprobe"):
    if shutil.which(tool): line("✅", tool)
    else:
        line("❌", f"{tool} — install ffmpeg (macOS: brew install ffmpeg | "
                     "Linux: apt install ffmpeg | Windows: winget install ffmpeg)")
        ok = False

print("\nWhisper model (for transcription):")
cache = Path.home() / ".cache" / "whisper"
models = sorted(p.name for p in cache.glob("*.pt")) if cache.exists() else []
if models:
    line("✅", f"cached: {', '.join(models)}")
else:
    line("⚠️", "no model cached. First transcribe will download one (~150MB base / "
                "~1.5GB medium.en). If downloads are blocked, pre-place a .pt in "
                f"{cache}.")
    notes.append("Whisper model not cached (will download on first run).")

print("\nFont:")
try:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import joel_fonts
    line("✅", f"bold:    {joel_fonts.bold_path()}")
    line("✅", f"regular: {joel_fonts.regular_path()}")
except Exception as e:
    line("❌", f"font resolve failed: {e}"); ok = False

print("\nVendored video-use helpers (MIT © Browser Use):")
vd = Path(__file__).resolve().parent / "vendor"
need = ["transcribe.py", "pack_transcripts.py", "render.py", "grade.py", "timeline_view.py"]
miss = [f for f in need if not (vd / f).exists()]
if not miss: line("✅", f"all present in {vd}")
else: line("❌", f"missing from vendor/: {miss}"); ok = False

print("\n" + ("READY ✅" if ok else "NOT READY ❌ — fix the items above"))
if notes:
    print("\nManual follow-ups:")
    for n in notes: print("  -", n)
sys.exit(0 if ok else 1)
