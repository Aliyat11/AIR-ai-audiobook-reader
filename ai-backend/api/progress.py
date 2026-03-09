

"""
Simple in-memory progress tracker for TTS generation.
Used by hello_tts.py and exposed via the /api/progress/ endpoint.
"""

TTS_PROGRESS = {
    "total": 0,
    "current": 0,
    "done": False,
    "error": None,
}

def reset_progress():
    TTS_PROGRESS["total"] = 0
    TTS_PROGRESS["current"] = 0
    TTS_PROGRESS["done"] = False
    TTS_PROGRESS["error"] = None

def set_error(msg: str):
    TTS_PROGRESS["error"] = msg
    TTS_PROGRESS["done"] = True





