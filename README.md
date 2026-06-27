# video-caption-joel

A [Claude Code](https://claude.com/claude-code) **skill** that edits a raw vertical
talking-head clip into a hooked, captioned short — "Joel style."

Say *"edit this clip in Joel style"* and it will:

1. **Transcribe** (local Whisper, word-level)
2. **Talk through the clip with you** — the hook, the cut, the b-roll plan — and wait for approval
3. **Re-order into a hook + clean** — pull the boldest line to frame 1 (claim → pattern-interrupt → method), remove fillers + dead air
4. **Glow keyword captions** — bold white, 2–3 words stacked, soft dark halo, the keyword of each phrase popping in gold
5. **Floating b-roll overlays** — clean cards that sit *on top* of the talking head (never a cutaway): timelines, chat-bar mockups, roadmaps…
6. **Lo-fi music bed** — synthesized, royalty-free, mixed under the voice
7. **Optional "FOLLOW FOR PART 2" end card**

No Node.js, no HyperFrames, no API keys — pure **Python (Pillow) + ffmpeg + Whisper**.

## Install

```bash
git clone https://github.com/<you>/video-caption-joel ~/.claude/skills/video-caption-joel
cd ~/.claude/skills/video-caption-joel
python helpers/check_deps.py        # auto-installs pip deps, checks the rest
```

Then in Claude Code, point it at a video and say **"edit this in Joel style."**

### Requirements
- **ffmpeg + ffprobe** on PATH (`brew install ffmpeg` / `apt install ffmpeg` / `winget install ffmpeg`)
- **Python 3** with `pillow`, `numpy`, `openai-whisper` (the doctor auto-installs these)
- A cached **Whisper model** (downloads on first transcribe; `~150MB` base → `~1.5GB` medium.en)

## What's inside

```
SKILL.md            the recipe + locked style spec + gotchas
requirements.txt
fonts/              bundled Poppins (OFL) + license
helpers/
  check_deps.py     preflight doctor
  joel_fonts.py     font resolver (bundled first, OS fallbacks)
  make_glow_captions.py
  overlay_kit.py    reusable floating-card overlays
  make_music_bed.py synth lo-fi bed
  make_cta.py       FOLLOW-FOR-PART-2 end card
  vendor/           video-use helpers (transcribe/cut/render/grade/timeline)
```

## Credits & licenses
- Code: **MIT** (see `LICENSE`).
- `helpers/vendor/` is from the **video-use** skill — **MIT © Browser Use** (see `helpers/vendor/LICENSE-video-use`).
- Bundled font **Poppins** — SIL **Open Font License** (see `fonts/OFL.txt`).
