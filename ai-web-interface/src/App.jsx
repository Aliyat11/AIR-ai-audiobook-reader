// import tools from React 
import { useEffect, useMemo, useRef, useState } from "react";

//  send requests to our backend server
import axios from "axios";


import "./App.css";


//  backend address
// If deploy later = can change it in .env files.
// If nothing is set= it defaults to localhost.
const API_BASE = (import.meta.env.VITE_API_BASE || "http://127.0.0.1:8000").replace(/\/$/, "");


//  converts seconds into mm:ss format (like 1:30)
function formatTime(sec) {
  if (!Number.isFinite(sec)) return "0:00";
  const m = Math.floor(sec / 60);
  const s = Math.floor(sec % 60);
  return `${m}:${String(s).padStart(2, "0")}`;
}


// converts VTT time (00:00:01.000) into seconds
function vttTimeToSeconds(t) {
  const m = t.match(/(\d+):(\d+):(\d+)\.(\d+)/);
  if (!m) return 0;
  const hh = Number(m[1]);
  const mm = Number(m[2]);
  const ss = Number(m[3]);
  const ms = Number(m[4]);
  return hh * 3600 + mm * 60 + ss + ms / 1000;
}


// reads a VTT subtitle file and extracts timing
// returns array of {start: seconds, end: seconds}

function parseVttCues(vttText) {
  const lines = vttText.split(/\r?\n/);
  const cues = [];

  for (let i = 0; i < lines.length; i++) {
    const line = lines[i].trim();

    if (line.includes("-->")) {
      const [a, b] = line.split("-->").map((x) => x.trim());
      cues.push({
        start: vttTimeToSeconds(a),
        end: vttTimeToSeconds(b),
      });
    }
  }
  return cues;
}


export default function App() {

  //  pieces of memory for the app
  const [file, setFile] = useState(null);          // Stores uploaded PDF
  const [error, setError] = useState("");          // Stores error messages
  const [result, setResult] = useState(null);      // Stores backend response
  const [text, setText] = useState("");            // Stores transcript text
  const [progress, setProgress] = useState(0);     // Upload progress %

  // Which sentence should be highlighted
  const [activeLineIndex, setActiveLineIndex] = useState(-1);

  // Audio speed control
  const [playbackRate, setPlaybackRate] = useState(1);

  const SPEED_OPTIONS = [
    { label: "0.25x", value: 0.25 },
    { label: "0.5x", value: 0.5 },
    { label: "Normal", value: 1 },
    { label: "1.25x", value: 1.25 },
    { label: "1.5x", value: 1.5 },
  ];

  // Dark mode toggle 
  const [darkMode, setDarkMode] = useState(() => {
    const saved = localStorage.getItem("darkMode");
    return saved === "true";
  });

  // Audio player state
  const [isPlaying, setIsPlaying] = useState(false);
  const [duration, setDuration] = useState(0);
  const [currentTime, setCurrentTime] = useState(0);

  // Tdirect access to HTML elements
  const audioRef = useRef(null);
  const activeLineRef = useRef(null);

  // Stores subtitle timing
  const cueTimesRef = useRef([]);
  const [cuesReady, setCuesReady] = useState(false);

  const MAX_MB = 25; // Max upload size

  // Split transcript into lines
  const transcriptLines = useMemo(() => {
    return text ? text.split("\n").map((l) => l.trim()).filter(Boolean) : [];
  }, [text]);


  // Turn dark mode on/off
  useEffect(() => {
    document.body.classList.toggle("dark", darkMode);
    localStorage.setItem("darkMode", String(darkMode));
  }, [darkMode]);


  // When a file is selected
  const onSelectFile = (f) => {

    // Reset everything
    setError("");
    setResult(null);
    setText("");
    setActiveLineIndex(-1);
    setIsPlaying(false);
    setDuration(0);
    setCurrentTime(0);
    cueTimesRef.current = [];
    setCuesReady(false);

    if (!f) return;

    // Only allow PDFs
    if (f.type !== "application/pdf") {
      setError("Please upload a PDF file.");
      setFile(null);
      return;
    }

    // Check size
    if (f.size > MAX_MB * 1024 * 1024) {
      setError(`File is too large. Max ${MAX_MB} MB.`);
      setFile(null);
      return;
    }

    setFile(f);
  };


  // Send PDF to backend
  async function upload() {

    if (!file) {
      setError("Please upload a PDF first.");
      return;
    }

    // Reset before upload
    setError("");
    setProgress(0);
    setText("");
    setActiveLineIndex(-1);
    setIsPlaying(false);
    setDuration(0);
    setCurrentTime(0);
    cueTimesRef.current = [];
    setCuesReady(false);

    const formData = new FormData();
    formData.append("file", file);

    try {

      // Send file to backend
      const res = await axios.post(`${API_BASE}/api/convert/`, formData, {

        // Show progress bar
        onUploadProgress: (p) => {
          const percent = Math.round((p.loaded / p.total) * 100);
          setProgress(percent);
        },
      });

      setResult(res.data);
      setText(res.data.transcript || "");

      // Load subtitle file (VTT)
      if (res.data.vtt_url) {
        try {

          const vttUrl = res.data.vtt_url.startsWith("http")
            ? res.data.vtt_url
            : `${API_BASE}${res.data.vtt_url.startsWith("/") ? "" : "/"}${res.data.vtt_url}`;

          const vttRes = await fetch(vttUrl, { mode: "cors" });
          const vttText = await vttRes.text();

          const cues = parseVttCues(vttText);

          cueTimesRef.current = cues;
          setCuesReady(cues.length > 0);

        } catch (e) {
          console.warn("Failed to fetch/parse VTT:", e);
          cueTimesRef.current = [];
          setCuesReady(false);
        }
      }

      // Page flip animation
      const rightPage = document.querySelector(".page.right");
      if (rightPage) rightPage.classList.add("turn-page");

    } catch (err) {
      setError("Upload failed. Check backend.");
      console.error(err);
    }
  }


  // Keep audio speed updated
  useEffect(() => {
    const audio = audioRef.current;
    if (!audio) return;
    audio.playbackRate = playbackRate;
  }, [playbackRate]);


  // Listen to audio events
  useEffect(() => {
    const audio = audioRef.current;
    if (!audio) return;

    const onLoaded = () => setDuration(audio.duration || 0);
    const onTime = () => setCurrentTime(audio.currentTime || 0);
    const onPlay = () => setIsPlaying(true);
    const onPause = () => setIsPlaying(false);
    const onEnded = () => setIsPlaying(false);

    audio.addEventListener("loadedmetadata", onLoaded);
    audio.addEventListener("timeupdate", onTime);
    audio.addEventListener("play", onPlay);
    audio.addEventListener("pause", onPause);
    audio.addEventListener("ended", onEnded);

    return () => {
      audio.removeEventListener("loadedmetadata", onLoaded);
      audio.removeEventListener("timeupdate", onTime);
      audio.removeEventListener("play", onPlay);
      audio.removeEventListener("pause", onPause);
      audio.removeEventListener("ended", onEnded);
    };
  }, [result?.audio_url]);


  // Play or pause button
  const togglePlay = async () => {
    const audio = audioRef.current;
    if (!audio) return;

    try {
      if (audio.paused) await audio.play();
      else audio.pause();
    } catch (e) {
      console.error("Audio play failed:", e);
    }
  };


  // When user moves slider
  const onSeek = (val) => {
    const audio = audioRef.current;
    if (!audio) return;
    const t = Number(val);
    audio.currentTime = t;
    setCurrentTime(t);
  };


  // moves the pink highlight with the audio
  useEffect(() => {
    const audio = audioRef.current;
    if (!audio || !result?.audio_url) return;

    let rafId = null;
    let last = 0;

    const tick = () => {
      const cues = cueTimesRef.current;

      if (!cues || cues.length === 0) {
        setActiveLineIndex(-1);
        rafId = requestAnimationFrame(tick);
        return;
      }

      const BASE_LEAD = 1.05;
      const BASE_END_SNAP = 0.20;

      const rate = Math.max(0.75, audio.playbackRate || 1);
      const LEAD_SECONDS = BASE_LEAD / rate;
      const END_SNAP = BASE_END_SNAP / rate;

      const t = audio.currentTime + LEAD_SECONDS;

      if (last < 0) last = 0;
      if (last >= cues.length) last = cues.length - 1;

      while (last < cues.length - 1 && t >= cues[last].end - END_SNAP) last++;
      while (last > 0 && t < cues[last].start) last--;

      const c = cues[last];
      const isActive = c && t >= c.start && t < c.end - END_SNAP;
      const idx = isActive ? last : -1;

      setActiveLineIndex((prev) => (prev === idx ? prev : idx));
      rafId = requestAnimationFrame(tick);
    };

    rafId = requestAnimationFrame(tick);
    return () => {
      if (rafId) cancelAnimationFrame(rafId);
    };
  }, [result?.audio_url, playbackRate, cuesReady]);


  // Scroll highlighted sentence into view
  useEffect(() => {
    if (activeLineRef.current) {
      activeLineRef.current.scrollIntoView({ behavior: "smooth", block: "center" });
    }
  }, [activeLineIndex]);


  // What the user sees
  return (
    <div className="app-container">
      <div className="top-row">
        <h2 className="main-title" style={{ fontSize: 32, marginLeft: 330 }}>
          Audiobook App
        </h2>

        <button className="pill-btn" onClick={() => setDarkMode((v) => !v)}>
          {darkMode ? "Light Mode" : "Dark Mode"}
        </button>
      </div>

      <div className="book-container">
        <div className="page left">
          <h1 style={{ fontSize: 32, marginLeft: 24, marginTop: 2 }}>Upload PDF</h1>

          <div className="upload-area">
            <label className="file-btn">
              Choose File
              <input
                type="file"
                accept="application/pdf"
                style={{ display: "none" }}
                onChange={(e) => onSelectFile(e.target.files[0])}
              />
            </label>

            <div
              className="drop-zone"
              onDrop={(e) => {
                e.preventDefault();
                const f = e.dataTransfer.files[0];
                if (f) onSelectFile(f);
              }}
              onDragOver={(e) => e.preventDefault()}
            >
              {file ? <span className="file-name">{file.name}</span> : <span>Drag & drop PDF here</span>}
            </div>

            <button className="convert-btn" onClick={upload}>
              Upload & Convert
            </button>

            {error && <p className="error">{error}</p>}

            {progress > 0 && (
              <>
                <p className="process-text">Generating audiobook…</p>
                <div className="progress-bar">
                  <div className="progress-fill" style={{ width: `${progress}%` }} />
                </div>
              </>
            )}
          </div>
        </div>

        <div className="page right">
          <h3>Extracted Text</h3>

          <div className="text-display">
            {!transcriptLines.length && "Your text will appear here after upload."}

            {transcriptLines.map((line, idx) => {
              const isActive = idx === activeLineIndex;

              return (
                <div
                  key={idx}
                  ref={isActive ? activeLineRef : null}
                  className={`line ${isActive ? "line-active" : ""}`}
                  style={{ cursor: "default" }}
                >
                  {line}
                </div>
              );
            })}
          </div>

          <p className="hint-text">{cuesReady ? "Transcript is synced to audio." : "Generating timing cues..."}</p>
        </div>
      </div>

      <div className="audio-section">
        {result?.audio_url && (
          <>
            <h2>Audiobook</h2>

            <audio ref={audioRef} preload="metadata" crossOrigin="anonymous" src={result.audio_url} />

            <div className="audio-row">
              <div className="audio-bar">
                <button className="audio-btn" onClick={togglePlay}>
                  {isPlaying ? "Pause" : "Play"}
                </button>

                <span className="audio-time">{formatTime(currentTime)}</span>

                <input
                  className="audio-slider"
                  type="range"
                  min="0"
                  max={Math.max(0, duration)}
                  step="0.01"
                  value={Math.min(currentTime, duration || 0)}
                  onChange={(e) => onSeek(e.target.value)}
                />

                <span className="audio-time">{formatTime(duration)}</span>
              </div>

              <div className="speed-pill">
                <span className="speed-label">Speed</span>
                <select
                  className="speed-select"
                  value={playbackRate}
                  onChange={(e) => setPlaybackRate(Number(e.target.value))}
                >
                  {SPEED_OPTIONS.map((opt) => (
                    <option key={opt.value} value={opt.value}>
                      {opt.label}
                    </option>
                  ))}
                </select>
              </div>

              <a className="download-btn" href={result.audio_url} download>
                Download Audio
              </a>
            </div>
          </>
        )}
      </div>
    </div>
  );
}
