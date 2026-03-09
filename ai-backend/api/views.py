# These are tools we need to make everything work
import os              
import uuid            
import traceback       
import mimetypes       
import re              

from django.conf import settings
from django.core.files.storage import default_storage
from django.http import FileResponse, Http404, HttpResponse
from django.views.decorators.csrf import csrf_exempt

from rest_framework.decorators import api_view
from rest_framework.response import Response

from pypdf import PdfReader  # reads text from PDFs

from api.progress import TTS_PROGRESS, reset_progress, set_error
from .hello_tts import text_to_speech  #  local AI voice generator

import soundfile as sf  #  how long an audio file is


# Tell the browser what a .vtt file is (for subtitles / timing)
mimetypes.add_type("text/vtt", ".vtt")

#  frontend website allowed to talk to this backend
FRONTEND_ORIGIN = "http://localhost:5173"


def add_cors_headers(resp):
    """
    This lets the frontend:
    - talk to the backend
    - stream audio
    - skip forward/backward in audio
    """
    resp["Access-Control-Allow-Origin"] = FRONTEND_ORIGIN
    resp["Access-Control-Allow-Credentials"] = "true"
    resp["Access-Control-Allow-Methods"] = "GET, OPTIONS"
    resp["Access-Control-Allow-Headers"] = "Range, Content-Type, Authorization"
    resp["Access-Control-Expose-Headers"] = "Content-Range, Accept-Ranges, Content-Length, Content-Type"
    resp["Vary"] = "Origin"
    return resp


def extract_pdf_text_pypdf(pdf_path: str) -> str:
    """
    Open a PDF file and pull all the text out of it.
    Then return it as one big string.
    """
    reader = PdfReader(pdf_path)
    parts = []

    for page in reader.pages:
        parts.append(page.extract_text() or "")

    return "\n".join(parts)


def audio_duration_seconds(audio_path: str) -> float:
    """
    Find how long the audio file is (in seconds).
    We use this to time the transcript highlighting.
    """
    try:
        info = sf.info(audio_path)

        if info.samplerate and info.frames:
            return float(info.frames) / float(info.samplerate)

    except Exception:
        pass

    return 0.0


def seconds_to_vtt_time(t: float) -> str:
    """
    Turn seconds like 65.4 into this format:
    00:01:05.400
    (This is the format WEBVTT needs.)
    """
    if t < 0:
        t = 0.0

    hours = int(t // 3600)
    minutes = int((t % 3600) // 60)
    seconds = int(t % 60)
    millis = int(round((t - int(t)) * 1000))

    # Fix rare rounding issue
    if millis == 1000:
        millis = 0
        seconds += 1

    return f"{hours:02d}:{minutes:02d}:{seconds:02d}.{millis:03d}"


def split_sentences(text: str) -> list[str]:
    """
    Break big text into smaller sentence chunks.
    But:
    - Only split on "."
    - Do NOT split on "?" or "!"
    - Keep things like "Mr." together
    """

    if not text:
        return []

    # Remove extra spaces and newlines
    cleaned = re.sub(r"(\r\n|\r|\n)+", " ", text)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()

    if not cleaned:
        return []

    #  temporarily replace dots in abbreviations
    ABBR = "<DOT>"

    abbrev_patterns = [
        r"\bMr\.", r"\bMrs\.", r"\bMs\.", r"\bDr\.", r"\bProf\.", r"\bSr\.", r"\bJr\.",
        r"\be\.g\.", r"\bi\.e\.", r"\betc\.", r"\bvs\.",
    ]

    for pat in abbrev_patterns:
        cleaned = re.sub(pat, lambda m: m.group(0)[:-1] + ABBR, cleaned)

    # Protect initials like "J. K."
    cleaned = re.sub(r"\b([A-Z])\.(?=\s+[A-Z])", r"\1" + ABBR, cleaned)

    # Split only on full stop
    parts = re.findall(r'[^.]+(?:\.(?:["\')\]]+)?)?|[^.]+$', cleaned)

    sentences = []

    for part in parts:
        part = part.replace(ABBR, ".").strip()
        if part:
            sentences.append(part)

    return sentences


def make_vtt_from_lines(lines: list[str], total_duration: float) -> str:
    """
    Create a WEBVTT file.
    This tells the browser:
    - when each sentence starts
    - when it ends
    So we can highlight text while audio plays.
    """

    if total_duration <= 0:
        total_duration = max(1.0, len(lines) * 1.2)

    # Longer sentences get more time
    weights = [max(1, len(ln.split())) for ln in lines]
    total_w = sum(weights) if weights else 1

    out = ["WEBVTT", ""]
    t = 0.0

    for i, (ln, w) in enumerate(zip(lines, weights)):
        dur = max(0.25, total_duration * (w / total_w))

        t0 = t
        t1 = t + dur

        out.append(str(i))
        out.append(f"{seconds_to_vtt_time(t0)} --> {seconds_to_vtt_time(t1)}")
        out.append(ln)
        out.append("")

        t = t1

    return "\n".join(out)


@api_view(["GET"])
def hello_world(request):
    """
    Simple test endpoint.
    If this works, the backend is alive.
    """
    return Response({"message": "Hello World"})


@csrf_exempt
@api_view(["GET", "OPTIONS"])
def get_audio(request, filename: str):
    """
    Sends the generated audio file to the frontend.
    Supports:
    - streaming
    - skipping forward/backward
    """

    if request.method == "OPTIONS":
        return add_cors_headers(HttpResponse(status=204))

    audio_path = os.path.join(settings.MEDIA_ROOT, filename)

    if not os.path.exists(audio_path):
        raise Http404("Not found")

    resp = FileResponse(open(audio_path, "rb"), content_type="audio/wav")
    return add_cors_headers(resp)


@csrf_exempt
@api_view(["GET", "OPTIONS"])
def get_vtt(request, filename: str):
    """
    Sends the VTT timing file to the frontend.
    """
    if request.method == "OPTIONS":
        return add_cors_headers(HttpResponse(status=204))

    vtt_path = os.path.join(settings.MEDIA_ROOT, filename)

    if not os.path.exists(vtt_path):
        raise Http404("Not found")

    resp = FileResponse(open(vtt_path, "rb"), content_type="text/vtt")
    return add_cors_headers(resp)


@api_view(["POST"])
def convert_pdf(request):
    """
    This is the main feature of your app.

    It:
    1. Receives a PDF
    2. Extracts text
    3. Converts text to speech (AI voice)
    4. Creates timing file
    5. Sends everything back to frontend
    """

    pdf_file = request.FILES.get("file")

    if pdf_file is None:
        return Response({"error": "No PDF uploaded."}, status=400)

    saved_filename = default_storage.save(pdf_file.name, pdf_file)
    saved_path = default_storage.path(saved_filename)

    try:
        transcript_text = extract_pdf_text_pypdf(saved_path)
    except Exception as e:
        traceback.print_exc()
        return Response({"error": "PDF extraction error"}, status=500)

    lines = split_sentences(transcript_text)

    try:
        os.makedirs(settings.MEDIA_ROOT, exist_ok=True)

        out_name = f"audiobook_{uuid.uuid4().hex}.wav"
        out_path = os.path.join(settings.MEDIA_ROOT, out_name)

        reset_progress()
        text_to_speech(transcript_text, out_path)

        audio_url = request.build_absolute_uri(f"/api/audio/{out_name}/")

    except Exception as e:
        set_error(str(e))
        traceback.print_exc()
        return Response({"error": "TTS error"}, status=500)

    # Create timing file
    vtt_url = None

    try:
        dur = audio_duration_seconds(out_path)
        vtt_content = make_vtt_from_lines(lines, dur)

        vtt_name = f"audiobook_{uuid.uuid4().hex}.vtt"
        vtt_path = os.path.join(settings.MEDIA_ROOT, vtt_name)

        with open(vtt_path, "w", encoding="utf-8") as f:
            f.write(vtt_content)

        vtt_url = request.build_absolute_uri(f"/api/vtt/{vtt_name}/")

    except Exception:
        traceback.print_exc()

    return Response(
        {
            "message": "PDF successfully converted to audio.",
            "audio_url": audio_url,
            "vtt_url": vtt_url,
            "transcript": "\n".join(lines),
        },
        status=200,
    )


@api_view(["GET"])
def tts_progress(request):
    """
    The frontend checks this to see how much of the
    text-to-speech process is finished.
    """
    return Response(TTS_PROGRESS)
