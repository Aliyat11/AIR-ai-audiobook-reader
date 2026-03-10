AIR – AI Audiobook Reader

AIR (AI Audiobook Reader) is a web application that converts PDF documents into audiobooks using neural text-to-speech.
Users can upload a PDF file, automatically extract the text, generate spoken audio, and listen to the document while the transcript highlights in sync with the narration.

This project demonstrates the design of a document-to-audio processing pipeline, integrating AI speech synthesis with a full-stack web application.

-- Features --

Upload a PDF document

Extract text automatically from the PDF

Convert text into speech using neural text-to-speech

Generate a full audiobook WAV file

Create synchronised subtitles (WEBVTT)

Highlight transcript sentences in sync with the audio

Adjustable audio playback speed

Audio progress bar with seek functionality

Download audiobook after generation

Dark mode UI

-- System Architecture --

The system uses a client–server architecture:

- Frontend

React (Vite)

Axios for API communication

HTML5 audio player

Transcript highlighting with VTT timing

- Backend

Django REST API

PDF processing

Text-to-speech pipeline

Audio file generation

Subtitle timing generation

- AI Speech Engine

Coqui TTS

Tacotron2 speech synthesis model

-- Technology Stack --

- Frontend

React

Vite

Axios

HTML5 Audio API

- Backend

Django

Django REST Framework

Python

- AI / Data Processing

Coqui TTS

NumPy

SoundFile

PyPDF

-- Processing Pipeline -- 

The application follows a multi-stage pipeline:

PDF Upload - User uploads a PDF document.

Text Extraction - The backend extracts text from the PDF using PyPDF.

Sentence Segmentation - The text is split into sentences.

Chunk Processing - Long text is divided into manageable chunks.

Text-to-Speech Generation - Each chunk is converted into audio using the Coqui TTS model.

Audio Assembly - All generated audio segments are merged into a single WAV file.

Subtitle Generation - Sentence timings are estimated and converted into a WEBVTT file.

Frontend Playback - The audio and transcript are returned to the frontend for playback.
