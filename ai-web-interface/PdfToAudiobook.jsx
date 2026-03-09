// src/components/PdfToAudiobook.jsx

import React, { useState } from "react";
import axios from "axios";

const PdfToAudiobook = () => {
  const [file, setFile] = useState(null);
  const [loading, setLoading] = useState(false);
  const [audioUrl, setAudioUrl] = useState("");
  const [transcript, setTranscript] = useState("");
  const [error, setError] = useState("");

  const handleFileChange = (e) => {
    setFile(e.target.files[0] || null);
    setAudioUrl("");
    setTranscript("");
    setError("");
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!file) {
      setError("Please select a PDF file first.");
      return;
    }

    setLoading(true);
    setError("");
    setAudioUrl("");
    setTranscript("");

    const formData = new FormData();
    formData.append("file", file);

    try {
      const res = await axios.post("/api/upload-pdf/", formData, {
        headers: { "Content-Type": "multipart/form-data" },
      });

      setAudioUrl(res.data.audio_url);
      setTranscript(res.data.transcript);
    } catch (err) {
      console.error(err);
      setError(
        err.response?.data?.error ||
          "Something went wrong while processing the PDF."
      );
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-slate-950 text-slate-50 flex items-center justify-center px-4">
      <div className="w-full max-w-4xl bg-slate-900/70 rounded-2xl shadow-xl border border-slate-800 p-6 md:p-8 space-y-6">
        <h1 className="text-2xl md:text-3xl font-semibold tracking-tight">
          PDF to Audiobook Converter
        </h1>
        <p className="text-sm text-slate-300">
          Upload a PDF book and generate an audiobook. The transcript and audio
          will appear below.
        </p>

        <form
          onSubmit={handleSubmit}
          className="flex flex-col md:flex-row items-center gap-4"
        >
          <input
            type="file"
            accept="application/pdf"
            onChange={handleFileChange}
            className="w-full md:w-auto text-sm text-slate-200 file:mr-4 file:py-2 file:px-4
                       file:rounded-full file:border-0 file:text-sm file:font-semibold
                       file:bg-pink-500 file:text-white hover:file:bg-pink-600
                       cursor-pointer"
          />

          <button
            type="submit"
            disabled={loading || !file}
            className="inline-flex items-center justify-center rounded-full px-6 py-2
                       text-sm font-medium bg-gradient-to-r from-pink-500 to-purple-500
                       hover:from-pink-600 hover:to-purple-600 disabled:opacity-50
                       disabled:cursor-not-allowed transition"
          >
            {loading ? "Generating audio..." : "Convert to Audio"}
          </button>
        </form>

        {error && (
          <div className="rounded-lg border border-red-500/60 bg-red-500/10 p-3 text-sm text-red-200">
            {error}
          </div>
        )}

        {audioUrl && (
          <div className="space-y-3">
            <h2 className="text-lg font-semibold">Generated Audio</h2>
            <audio
              controls
              src={audioUrl}
              className="w-full rounded-lg border border-slate-700 bg-slate-900"
            />
          </div>
        )}

        {transcript && (
          <div className="space-y-3">
            <h2 className="text-lg font-semibold">Transcript (Markdown)</h2>
            <div className="max-h-80 overflow-y-auto rounded-lg border border-slate-700 bg-slate-950/60 p-4 text-sm font-mono whitespace-pre-wrap">
              {transcript}
            </div>
          </div>
        )}
      </div>
    </div>
  );
};

export default PdfToAudiobook;
