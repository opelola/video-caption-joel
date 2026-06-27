---
name: video-caption-joel
description: >-
  Edit a talking-head/short-form video in "Joel style": transcribe, discuss the
  clip with the user, re-order the audio into a hook (bold claim -> pattern
  interrupt -> method), clean fillers/gaps, then add the signature GLOW keyword
  captions (white stacked 2-3 words, soft dark halo, gold keyword pop), floating
  b-roll overlays that sit ON TOP of the talking head (never cutaways), a lo-fi
  music bed, and an optional "FOLLOW FOR PART 2" end card. Use whenever the user
  says "Joel style", "video-caption-joel", "caption this like Joel", or wants a
  vertical talking-head clip turned into a captioned, hooked short.
---

# video-caption-joel

A repeatable recipe for turning a raw vertical talking-head clip into a hooked,
captioned short. **Self-contained**: the mechanical parts (transcription,
per-segment cut/concat, fades, loudnorm, waveform views) are **vendored from the
`video-use` skill (MIT © Browser Use)** in `helpers/vendor/`; this skill adds the
Joel-specific creative decisions + the custom caption/overlay/music renderers.

> Base pipeline + Hard Rules (from the vendored video-use, see
> `helpers/vendor/`): word-boundary cuts, pad every edge, 30ms audio fades at
> segment boundaries, subtitles/overlays composited LAST, all outputs in
> `<videos_dir>/edit/`. Never re-transcribe an unchanged source.

## Setup (run this FIRST, every fresh machine)

```
python helpers/check_deps.py
```
The doctor **auto-installs the pip packages** (Pillow, numpy, openai-whisper) and
**reports** on the heavier bits it won't silently pull: **ffmpeg/ffprobe** (system
install) and a **cached Whisper model** (~150MB–1.5GB; may be blocked on locked-down
networks — pre-place a `.pt` in `~/.cache/whisper/` if so). It also confirms the
bundled font resolves and that the vendored helpers are present. Don't render
until it says `READY ✅`.

- **No Node.js / HyperFrames / Remotion / API keys** — this skill is pure
  Python (PIL) + ffmpeg + Whisper, so it's portable and give-able.
- Fonts ship **bundled** (`fonts/Poppins-*.ttf`, free OFL) via `helpers/joel_fonts.py`
  — no hardcoded OS font paths. Drop a different `.ttf` in `fonts/` to re-skin.
- `pip install -r requirements.txt` is the manual equivalent of the pip step.

## The workflow (always in this order)

1. **Transcribe.** `python helpers/vendor/transcribe.py <video> --model medium.en --language en`
   (local Whisper, cached). Then `helpers/vendor/pack_transcripts.py` for a readable view.
2. **Talk about the clip FIRST.** Read the transcript. In plain English: what is
   the video, where's the strongest claim, what's the natural hook, what's
   filler, where does it cut off. Propose the plan. **Wait for the user.** Never
   cut before they confirm (video-use Hard Rule 11).
3. **Re-order into a hook + clean (join if needed).** This is the "Approach A"
   move: pull the boldest line to frame 1, then a pattern-interrupt, then the
   method. Reassemble the speaker's OWN audio on word boundaries (paper edit) and
   drop fillers + dead air in the same EDL. Render the base with
   `helpers/vendor/render.py <edl> -o base.mp4 --no-subtitles`.
   - Hook structure: **BOLD CLAIM -> PATTERN INTERRUPT -> METHOD -> CLOSE/cliffhanger.**
   - Prefer reordered chunks that already sit near each other in the source
     (prosody stays natural). Keep a ~150ms breath between reordered blocks.
4. **Glow keyword captions.** `helpers/make_glow_captions.py` -> PNG sequence.
   Composite with `overlay` (this is mandatory — see gotchas).
5. **Talking-head overlays.** `helpers/overlay_kit.py` -> PNG sequence. Floating
   cards in the TOP band only; the head stays full-frame the whole time.
6. **Music bed.** `helpers/make_music_bed.py` -> wav, mixed ~14 dB under the VO.
7. **Optional CTA.** `helpers/make_cta.py` -> "FOLLOW FOR PART 2" end card.
8. **Composite + self-eval.** base -> overlays -> captions LAST; then append CTA +
   mix music in one ffmpeg pass. Verify frames at every overlay/caption moment.

## LOCKED style spec (this is "Joel style" — keep these unless the user changes them)

### Captions (the signature)
- Font **bundled Poppins Bold** (resolved via `joel_fonts.py`; free OFL), pure
  white `#FFFFFF`, **2-3 words per screen, stacked up to 2 lines, centered**,
  vertical center ~`0.575 * H`.
- **Soft DARK glow halo** = text drawn black, Gaussian-blurred (~14px), composited
  TWICE for density, crisp text on top. Reads on any background.
- **Quick pop-in**: scale 0.86->1.0 (ease-out) + alpha fade, ~0.13s.
- **Keyword per phrase** gets emphasis: accent gold `#FFD60A`, **+16% size**, a
  brighter (tighter-blur, coloured) glow. Pick the salient power-word; if a phrase
  is all stopwords, no highlight.
- Sync caption times to the **ACTUAL** rendered segment durations
  (`clips_graded/seg_*.mp4`), not nominal EDL values, or they drift.

### Overlays (b-roll = floating, never a cutaway)
- The **talking head is full-frame the entire video.** Overlays float in the
  **TOP band only** (y ~80-470, above the head, clear of the face) and compose
  **UNDER the captions**.
- **Clean white rounded cards**, soft drop shadow, **gold accents** matching the
  captions, dark text on white. Pop-in/out (scale+fade).
- Sync overlay beats to the audio (e.g. a tool tab that flips on the spoken word,
  a list item that lands on the cut-off).
- Reusable patterns in `overlay_kit.py`: progress/timeline card, "noise" chips +
  red strike (for "ignore the noise"), chat-bar mockup (ChatGPT/Claude tabs +
  typing prompt), checklist/roadmap card. Adapt content per clip.

### Music + CTA
- **Lo-fi bed** (synthesized, royalty-free): mixed at `volume≈0.18`, **~14 dB
  under the voice**, whole mix `loudnorm I=-14:TP=-1:LRA=11` (social standard).
- **CTA end card** (~2.5s): darkened+blurred last frame + glow "FOLLOW / FOR
  **PART 2**" (PART 2 gold) + pulsing gold follow button.

## Helpers
- `helpers/check_deps.py` — preflight doctor (run first; auto-installs pip deps).
- `helpers/joel_fonts.py` — font resolver (bundled Poppins first, OS fallbacks).
- `helpers/make_glow_captions.py --edit-dir <edit>` — EDL + transcript -> `caps_frames/`.
- `helpers/overlay_kit.py --edit-dir <edit>` — edit the `OVERLAYS` list per clip -> `overlays_frames/`.
- `helpers/make_music_bed.py <out.wav> <seconds>` — synth lo-fi bed.
- `helpers/make_cta.py --edit-dir <edit>` — needs `cta_bg.png` (a late frame) -> `cta_frames/`.
- `helpers/vendor/` — vendored video-use (MIT © Browser Use): `transcribe.py`,
  `pack_transcripts.py`, `render.py`, `grade.py`, `timeline_view.py`.

Final composite pattern (no libass in this ffmpeg — overlay PNG seqs):
```
ffmpeg -y -i base.mp4 \
  -framerate 24 -i overlays_frames/f_%05d.png \
  -framerate 24 -i caps_frames/f_%05d.png \
  -filter_complex "[0:v][1:v]overlay=0:0[t];[t][2:v]overlay=0:0[v]" \
  -map "[v]" -map 0:a -c:v libx264 -crf 18 -pix_fmt yuv420p -c:a copy final.mp4
# then append CTA + mix music (see make_cta.py header for the one-pass command)
```

## Gotchas (learned the hard way — check these every time)
- **No libass / subtitles / ass / drawtext in this ffmpeg build.** Captions AND
  overlays MUST be rendered as **PIL RGBA PNG sequences** and composited with the
  `overlay` filter. Do not try `subtitles=` / `drawtext=`.
- **Whisper mistimes some words** (numbers, drawn-out connectors like "and").
  Verify cut/caption-critical words with `helpers/vendor/timeline_view.py`
  (waveform). Apply per-clip corrections via the `TIME_FIX` dict in the caption
  script. Symptom: a caption lands early/late or a word leaks across a cut.
- **A long word token often hides dead air** — the audible word is at the END of
  the token; the start is silence. Cut the silence, keep the word.
- **zsh `nomatch`**: don't use unquoted globs (`rm foo*`, `ls foo*`) in the Bash
  tool — they error when nothing matches. Loop instead.
- **Color emoji / special glyphs (✦, ✓) don't render in Poppins/Arial** — draw
  them as polygons/lines, not text.
- Output everything to `<videos_dir>/edit/` (video-use Hard Rule 12). Cache
  transcripts; never re-transcribe an unchanged source.

## Decisions to confirm with the user (don't assume)
- Hook: which line becomes the cold open; is reordering OK (most creators love it).
- Overlay density (lean ~4 vs full menu) + whether they record their own
  app-screen or I build a clean mockup.
- Accent colour (default gold `#FFD60A`), music level, CTA wording, and whether a
  real Part-2 clip exists (splice it) or use the FOLLOW CTA / loop.
