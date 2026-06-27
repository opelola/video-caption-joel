"""Transcribe a video with local OpenAI Whisper (no API key required).

Extracts mono 16kHz audio via ffmpeg, runs Whisper with word-level timestamps,
and writes a Scribe-compatible JSON to <edit_dir>/transcripts/<video_stem>.json.

Cached: if the output file already exists, transcription is skipped.

Usage:
    python helpers/transcribe.py <video_path>
    python helpers/transcribe.py <video_path> --edit-dir /custom/edit
    python helpers/transcribe.py <video_path> --language en
    python helpers/transcribe.py <video_path> --model medium
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import tempfile
import time
from pathlib import Path


def extract_audio(video_path: Path, dest: Path) -> None:
    cmd = [
        "ffmpeg", "-y", "-i", str(video_path),
        "-vn", "-ac", "1", "-ar", "16000", "-c:a", "pcm_s16le",
        str(dest),
    ]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def whisper_to_scribe(result: dict) -> dict:
    """Convert Whisper word-timestamp output to Scribe-compatible word list.

    Output shape matches what pack_transcripts.py expects:
      {"words": [{"type": "word"|"spacing", "start": float, "end": float,
                  "text": str, "speaker_id": str}, ...]}
    """
    words_out: list[dict] = []
    prev_end: float | None = None

    for seg_idx, seg in enumerate(result.get("segments", [])):
        speaker_id = f"speaker_{seg_idx}"  # Whisper has no diarization; use segment as proxy
        seg_words = seg.get("words", [])

        for w in seg_words:
            start = w.get("start", 0.0)
            end = w.get("end", start)
            text = w.get("word", "").strip()
            if not text:
                continue

            # Insert a spacing entry if there is a gap from the previous word
            if prev_end is not None and start > prev_end + 0.01:
                words_out.append({
                    "type": "spacing",
                    "start": prev_end,
                    "end": start,
                    "text": "",
                    "speaker_id": speaker_id,
                })

            words_out.append({
                "type": "word",
                "start": start,
                "end": end,
                "text": text,
                "speaker_id": speaker_id,
            })
            prev_end = end

    return {"words": words_out, "text": result.get("text", "")}


def transcribe_one(
    video: Path,
    edit_dir: Path,
    language: str | None = None,
    model_name: str = "base",
    verbose: bool = True,
) -> Path:
    transcripts_dir = edit_dir / "transcripts"
    transcripts_dir.mkdir(parents=True, exist_ok=True)
    out_path = transcripts_dir / f"{video.stem}.json"

    if out_path.exists():
        if verbose:
            print(f"cached: {out_path.name}")
        return out_path

    import whisper  # imported lazily so CLI starts fast if cached

    if verbose:
        print(f"  loading Whisper model '{model_name}'…", flush=True)
    model = whisper.load_model(model_name)

    t0 = time.time()
    with tempfile.TemporaryDirectory() as tmp:
        audio = Path(tmp) / f"{video.stem}.wav"
        if verbose:
            print(f"  extracting audio from {video.name}…", flush=True)
        extract_audio(video, audio)

        if verbose:
            print(f"  transcribing (word_timestamps=True)…", flush=True)
        options: dict = {"word_timestamps": True}
        if language:
            options["language"] = language
        result = model.transcribe(str(audio), **options)

    payload = whisper_to_scribe(result)
    out_path.write_text(json.dumps(payload, indent=2))
    dt = time.time() - t0

    if verbose:
        kb = out_path.stat().st_size / 1024
        word_count = sum(1 for w in payload["words"] if w["type"] == "word")
        print(f"  saved: {out_path.name} ({kb:.1f} KB, {word_count} words) in {dt:.1f}s")

    return out_path


def main() -> None:
    ap = argparse.ArgumentParser(description="Transcribe a video with local Whisper")
    ap.add_argument("video", type=Path, help="Path to video file")
    ap.add_argument("--edit-dir", type=Path, default=None,
                    help="Edit output directory (default: <video_parent>/edit)")
    ap.add_argument("--language", type=str, default=None,
                    help="ISO language code (e.g. 'en'). Omit to auto-detect.")
    ap.add_argument("--model", type=str, default="base",
                    help="Whisper model size: tiny/base/small/medium/large (default: base)")
    # kept for CLI compatibility with Scribe version — ignored silently
    ap.add_argument("--num-speakers", type=int, default=None)
    args = ap.parse_args()

    video = args.video.resolve()
    if not video.exists():
        sys.exit(f"video not found: {video}")

    edit_dir = (args.edit_dir or (video.parent / "edit")).resolve()
    transcribe_one(video=video, edit_dir=edit_dir, language=args.language, model_name=args.model)


if __name__ == "__main__":
    main()
