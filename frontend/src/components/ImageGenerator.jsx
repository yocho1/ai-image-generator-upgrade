import React, { useState } from "react";
import axios from "axios";

const BACKEND = "http://127.0.0.1:5000";

export default function ImageGenerator() {
  const [prompt, setPrompt] = useState("");
  const [busy, setBusy] = useState(false);
  const [imgBase64, setImgBase64] = useState(null);
  const [error, setError] = useState(null);

  const handleGenerate = async () => {
    if (!prompt.trim()) return alert("Type a prompt");
    setBusy(true);
    setError(null);
    setImgBase64(null);

    try {
      const res = await axios.post(`${BACKEND}/generate`, { prompt });
      if (res.data.image_base64) {
        setImgBase64(res.data.image_base64);
      } else if (res.data.image_url) {
        setImgBase64(null);
        // fallback: show image_url directly
        setImgBase64(res.data.image_url);
      } else {
        setError(res.data.error || "No image returned");
      }
    } catch (err) {
      setError(err.response?.data || err.message);
    } finally {
      setBusy(false);
    }
  };

  return (
    <div>
      <h3>Image Generator</h3>
      <input
        type="text"
        value={prompt}
        onChange={(e) => setPrompt(e.target.value)}
        placeholder="e.g. Moroccan baby on a colorful pouf, photorealistic"
      />
      <button onClick={handleGenerate} disabled={busy}>
        {busy ? "Generating..." : "Generate Image"}
      </button>

      {error && <pre className="result">{JSON.stringify(error, null, 2)}</pre>}

      {imgBase64 && (
        // if imgBase64 is actually a data string or base64
        <img
          className="generated"
          src={imgBase64.startsWith("http") ? imgBase64 : `data:image/png;base64,${imgBase64}`}
          alt="generated"
        />
      )}
    </div>
  );
}