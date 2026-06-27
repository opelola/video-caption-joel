"""Font resolver for Joel-style renderers.

Uses the bundled Poppins (free, OFL) first so the skill is portable, then falls
back to sensible per-OS system fonts. No hardcoded macOS paths in the renderers.
Drop a different .ttf in ../fonts and point the lists here to re-skin.
"""
from pathlib import Path

FONTS = Path(__file__).resolve().parent.parent / "fonts"

_BOLD = [
    FONTS / "Poppins-Bold.ttf",                                   # bundled (preferred)
    "/System/Library/Fonts/Supplemental/Arial Bold.ttf",         # macOS
    Path.home() / "Library/Fonts/Inter-Bold.ttf",                # macOS user
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",      # Linux
    "C:/Windows/Fonts/arialbd.ttf",                              # Windows
]
_REG = [
    FONTS / "Poppins-Regular.ttf",                               # bundled (preferred)
    "/System/Library/Fonts/Supplemental/Arial Unicode.ttf",     # macOS
    Path.home() / "Library/Fonts/Inter-Regular.ttf",            # macOS user
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",          # Linux
    "C:/Windows/Fonts/arial.ttf",                               # Windows
]

def _first(cands):
    for c in cands:
        if Path(c).exists():
            return str(c)
    raise FileNotFoundError(
        "No usable font found. Bundle a .ttf in the skill's fonts/ dir "
        "(see joel_fonts.py) or install one of the fallbacks."
    )

def bold_path():    return _first(_BOLD)
def regular_path(): return _first(_REG)
