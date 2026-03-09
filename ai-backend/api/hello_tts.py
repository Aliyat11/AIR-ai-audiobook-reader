from __future__ import annotations  # allows forward type references 

from typing import List
import re

import numpy as np
import soundfile as sf

from TTS.api import TTS


def _get_progress():
    # Tries to access shared progress tracking (if the API layer exists).
    # If it doesn’t exist, return None.
    try:
        from api.progress import TTS_PROGRESS 
        return TTS_PROGRESS
    except Exception:
        return None


MODEL_NAME = "tts_models/en/ljspeech/tacotron2-DDC"

# Load the Coqui TTS model once when the file is imported.
# GPU is disabled here (runs on CPU).
tts = TTS(
    model_name=MODEL_NAME,
    progress_bar=False,
    gpu=False,
)


def chunk_text_preserve_exact(text: str, max_chars: int = 1200) -> List[str]:
    # Breaks long text into smaller chunks so the TTS model doesn't struggle with huge inputs.
    # cut at natural boundaries (full stops, spaces, new lines).

    if text is None or len(text) == 0:
        return []

    n = len(text)
    chunks: List[str] = []
    i = 0

    # Looks for safe places to split (punctuation or whitespace)
    boundary_re = re.compile(r"[\n\r]|[.!?…]|\s")

    while i < n:
        j = min(i + max_chars, n)

        # If we've reached the end, just append what's left
        if j >= n:
            chunks.append(text[i:n])
            break

        cut = None
        k = j - 1

        # Walk backwards to find a clean split point
        while k > i and (j - k) < 300:
            if boundary_re.match(text[k]):
                cut = k + 1
                break
            k -= 1

        # nice boundary found= just hard cut at max length
        if cut is None:
            cut = j

        chunks.append(text[i:cut])
        i = cut

    # Remove any empty chunks
    return [c for c in chunks if len(c) > 0]


def text_to_speech(text: str, output_path: str) -> None:
    #  converts text into a single WAV file.

    if text is None or len(text) == 0:
        raise ValueError("Empty text received.")

    progress = _get_progress()  # optional progress tracker

    # Split text into manageable pieces
    chunks = chunk_text_preserve_exact(text, max_chars=1200)
    total = len(chunks)

    if total == 0:
        raise ValueError("No usable text to synthesise.")

    print(f"[TTS] Using Coqui model: {MODEL_NAME}")
    print(f"[TTS] Characters: {len(text)}")
    print(f"[TTS] Chunks: {total}")

    # Initialise progress tracking if available
    if progress is not None:
        progress["total"] = total
        progress["current"] = 0
        progress["done"] = False
        if "error" in progress:
            progress["error"] = None

    # Get model sample rate (fallback to 22050 if missing)
    sample_rate = int(getattr(tts.synthesizer, "output_sample_rate", 22050))

    # Open output WAV file for writing
    with sf.SoundFile(
        output_path,
        mode="w",
        samplerate=sample_rate,
        channels=1,
        subtype="PCM_16",
    ) as wav_file:

        for idx, chunk in enumerate(chunks, start=1):
            # Update progress for frontend if it exists
            if progress is not None:
                progress["current"] = idx

            # Skip empty or whitespace only chunks
            if chunk.strip() == "":
                continue

            print(f"[TTS] Chunk {idx}/{total} (len={len(chunk)})")

            # Generate audio from the chunk
            audio = tts.tts(chunk)

            # Ensure it's a clean numpy array
            audio = np.asarray(audio, dtype=np.float32).flatten()

            # Normalise audio if it's clipping (keeps it safe)
            peak = float(np.max(np.abs(audio))) if audio.size else 0.0
            if peak > 1.0:
                audio = audio / peak

            # Append this chunk's audio to the file
            wav_file.write(audio)

    # Mark as done when finished
    if progress is not None:
        progress["done"] = True

    print(f"[TTS] Completed → {output_path}")
