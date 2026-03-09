
import os
import tempfile
from rest_framework.decorators import api_view, parser_classes
from rest_framework.response import Response
from rest_framework import status
from rest_framework.parsers import MultiPartParser, FormParser

from .tts_utils import process_pdf_to_audio

# GLOBAL PROGRESS STATE
TTS_PROGRESS = {
    "total": 0,
    "current": 0,
    "done": False,
}


@api_view(["POST"])
@parser_classes([MultiPartParser, FormParser])
def upload_pdf_view(request):
    """
    POST /api/upload-pdf/
    Body: multipart/form-data with 'file' = PDF
    Returns: { audio_url: string, transcript: string }
    """
    pdf_file = request.FILES.get("file")
    if pdf_file is None:
        return Response(
            {"error": "No file uploaded. Use 'file' form field named 'file'."},
            status=status.HTTP_400_BAD_REQUEST,
        )

    # Save uploaded PDF to a temp file
    with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as tmp:
        for chunk in pdf_file.chunks():
            tmp.write(chunk)
        tmp_path = tmp.name

    try:
        audio_url, transcript_md = process_pdf_to_audio(tmp_path)
    except Exception as e:
        return Response(
            {"error": f"Failed to process PDF: {e}"},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )
    finally:
        if os.path.exists(tmp_path):
            os.remove(tmp_path)

    return Response(
        {
            "audio_url": audio_url,
            "transcript": transcript_md,
        },
        status=status.HTTP_200_OK,
    )

@api_view(["GET"])
def tts_progress(request):
    return Response(TTS_PROGRESS)
