from __future__ import annotations

from typing import List, Dict, Any

# Faster-Whisper = lightweight, local speech-to-text model (runs offline)
from faster_whisper import WhisperModel


#  MODEL SETUP 

# load the model once globally so doesn't reload every time a request comes in
# "tiny.en" = fastest but lower accuracy / "base.en" = slower but better quality
_MODEL_NAME = "tiny.en"

# device="cpu" = runs on CPU (safe for most laptops)
# compute_type="int8" = lower precision = faster and  less memory
_whisper_model = WhisperModel(
    _MODEL_NAME,
    device="cpu",
    compute_type="int8"
)



# TRANSCRIBE AUDIO


def generate_segments(audio_path: str) -> List[Dict[str, Any]]:
    """
    Takes an audio file path and returns a list of speech segments.

    Output format:
    [
        { "start": 0.0, "end": 2.1, "text": "Hello world." },
        { "start": 2.1, "end": 4.5, "text": "How are you?" },
        ...
    ]
    """

    # Run Whisper transcription on the audio file
    segments, _info = _whisper_model.transcribe(
        audio_path,
        language="en",      
        vad_filter=True,    # Voice Activity Detection = splits speech naturally
        beam_size=1         
    )

    out = []

    # Each segment : start time, end time, text spoken in that time window
    for s in segments:
        txt = (s.text or "").strip()

        # Skip empty segments 
        if not txt:
            continue

        out.append({
            "start": float(s.start), 
            "end": float(s.end),      
            "text": txt,              
        })

    # Return structured list of timestamped transcript segments
    return out
