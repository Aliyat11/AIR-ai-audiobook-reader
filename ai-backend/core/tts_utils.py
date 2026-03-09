"""
Efficient PDF -> TTS helper script for long PDFs (e.g. 400+ pages).

- Uses HuggingFace SpeechT5 for TTS (assignment requirement: HuggingFace tool).
- Streams audio chunk-by-chunk into a single WAV file so memory usage stays low.
- Splits the input text into smaller chunks so very long books don’t crash the model.

Used by Django:
- Django view uploads PDF
- Convert PDF → Markdown using MarkItDown (in views.py)
- Pass the Markdown text into text_to_speech()
"""

from markitdown import MarkItDown
import os
import uuid
from django.conf import settings

md_converter = MarkItDown()  # initialise once

def pdf_to_markdown(pdf_path: str) -> str:
    """
    Convert a PDF to Markdown using MarkItDown, for assignment requirements.
    """
    result = md_converter.convert(pdf_path)
    return result.markdown

def process_pdf_to_audio(pdf_path: str) -> tuple[str, str]:
    """
    1. PDF -> Markdown (MarkItDown)
    2. Markdown -> WAV (chunked SpeechT5)
    Returns: (audio_url_for_frontend, transcript_markdown)
    """
    transcript_md = pdf_to_markdown(pdf_path)

    if not transcript_md.strip():
        raise RuntimeError("No text extracted from PDF via MarkItDown.")

    # Use a unique filename in MEDIA_ROOT
    filename = f"audiobook_{uuid.uuid4().hex}.wav"
    media_root = getattr(settings, "MEDIA_ROOT", "media")
    os.makedirs(media_root, exist_ok=True)
    output_path = os.path.join(media_root, filename)

    # Reuse your efficient TTS
    text_to_speech(transcript_md, output_path)

    audio_url = getattr(settings, "MEDIA_URL", "/media/") + filename
    return audio_url, transcript_md


from transformers import SpeechT5Processor, SpeechT5ForTextToSpeech, SpeechT5HifiGan
from datasets import load_dataset
import torch
import soundfile as sf
from pypdf import PdfReader
from typing import List

# -----------------------------
# 1. Global model initialisation
# -----------------------------
DEVICE = "cuda" if torch.cuda.is_available() else "cpu"
SAMPLE_RATE = 16000

print(f"[TTS] Initialising SpeechT5 on {DEVICE}...")

processor = SpeechT5Processor.from_pretrained("microsoft/speecht5_tts")
model = SpeechT5ForTextToSpeech.from_pretrained("microsoft/speecht5_tts").to(DEVICE)
vocoder = SpeechT5HifiGan.from_pretrained("microsoft/speecht5_hifigan").to(DEVICE)

print("[TTS] Loading speaker embedding...")
_emb_ds = load_dataset("Matthijs/cmu-arctic-xvectors", split="validation")
SPEAKER_EMBEDDINGS = torch.tensor(_emb_ds[0]["xvector"]).unsqueeze(0).to(DEVICE)

print("[TTS] Ready.")


# -----------------------------
# 2. Helper: extract text from PDF
# -----------------------------
def extract_text_from_pdf(pdf_path: str) -> str:
    """
    Extract text using pypdf.
    (Django will normally use MarkItDown and pass text directly.)
    """
    reader = PdfReader(pdf_path)
    pages = []
    for page in reader.pages:
        page_text = page.extract_text() or ""
        pages.append(page_text)
    return "\n".join(pages).strip()


# -----------------------------
# 3. Helper: split long text
# -----------------------------
def chunk_text(text: str, max_chars: int = 1800) -> List[str]:
    """
    Split long text into chunks (≈1800 characters), cutting at sentences where possible.
    """
    text = text.replace("\r", " ")
    sentences = text.split(". ")
    chunks = []
    current = []
    current_len = 0

    for s in sentences:
        s = s.strip()
        if not s:
            continue
        extra = len(s) + 2  # for ". "
        if current_len + extra > max_chars and current:
            chunks.append(". ".join(current).strip())
            current = [s]
            current_len = len(s)
        else:
            current.append(s)
            current_len += extra

    if current:
        chunks.append(". ".join(current).strip())

    return [c.strip() for c in chunks if c.strip()]


# -----------------------------
# 4. Core TTS: text -> WAV
# -----------------------------
def text_to_speech(text: str, output_wav_path: str) -> None:
    """
    Convert long text to WAV using chunked inference.
    Streams audio directly to disk to avoid RAM issues.
    """
    if not text.strip():
        raise ValueError("Input text is empty – nothing to synthesise.")

    chunks = chunk_text(text)
    print(f"[TTS] Total characters: {len(text)}")
    print(f"[TTS] Number of chunks: {len(chunks)}")

    with sf.SoundFile(
        output_wav_path,
        mode="w",
        samplerate=SAMPLE_RATE,
        channels=1,
        subtype="PCM_16",
    ) as wav_file:

        for i, chunk in enumerate(chunks, start=1):
            print(f"[TTS] Synthesising chunk {i}/{len(chunks)} (len={len(chunk)} chars)...")

            inputs = processor(text=chunk, return_tensors="pt")
            input_ids = inputs["input_ids"].to(DEVICE)

            with torch.inference_mode():
                speech = model.generate_speech(
                    input_ids,
                    SPEAKER_EMBEDDINGS,
                    vocoder=vocoder,
                )

            audio_np = speech.cpu().numpy()
            wav_file.write(audio_np)

    print(f"[TTS] Finished. Audio saved to: {output_wav_path}")


# -----------------------------
# 5. Convenience: PDF -> WAV
# -----------------------------
def convert_pdf_to_speech(pdf_path: str, output_wav_path: str) -> None:
    """
    End-to-end text extraction + TTS.
    In Django you'll replace step 1 with MarkItDown conversion.
    """
    print(f"[PDF] Reading: {pdf_path}")
    text = extract_text_from_pdf(pdf_path)
    if not text:
        raise RuntimeError("No text could be extracted from the PDF.")
    text_to_speech(text, output_wav_path)
