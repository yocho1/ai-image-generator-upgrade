# backend/app.py
from flask import Flask, request, jsonify
from flask_cors import CORS
from dotenv import load_dotenv
import os
import base64
import pandas as pd
import numpy as np

# Third-party Gemini SDK (google-generativeai)
from google import genai

# Load env
load_dotenv()
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
IMAGE_MODEL = os.getenv("IMAGE_MODEL", "models/gemini-2.5-flash-image")
TEXT_MODEL = os.getenv("TEXT_MODEL", "models/gemini-2.5-pro")

if not GEMINI_API_KEY:
    raise RuntimeError("GEMINI_API_KEY not set in .env. Copy .env.example -> .env and set your key.")

# Initialize
client = genai.Client(api_key=GEMINI_API_KEY)

app = Flask(__name__)
CORS(app, origins="*")  # during dev allow all; tighten in prod

@app.get("/")
def health():
    return jsonify({"status": "ok", "message": "Flask backend is running."})

# ===== Image generation endpoint =====
@app.post("/generate")
def generate_image():
    """
    Request JSON: { "prompt": "a baby wearing a Moroccan-style hat, sitting on a pouf" }
    Response: { "image_base64": "...", "format": "png" }  OR { "error": "..." }
    """
    try:
        data = request.json or {}
        prompt = data.get("prompt", "").strip()
        if not prompt:
            return jsonify({"error": "prompt is required"}), 400

        # NOTE: SDK and response shape may vary with version. Adjust according to your genai package.
        # We attempt to generate an image using a model that supports image generation.
        response = client.models.generate_content(
            model=IMAGE_MODEL,
            contents=prompt
        )

        # The SDK may return a field with image bytes, a URI, or base64 already.
        # We'll handle common possibilities.
        image_base64 = None
        # Option 1: response has `images` or `image` attribute
        if hasattr(response, "images") and response.images:
            # e.g., response.images[0].image_bytes (binary)
            img = response.images[0]
            # try common attribute names:
            if hasattr(img, "image_bytes"):
                image_base64 = base64.b64encode(img.image_bytes).decode("utf-8")
        # Option 2: response.text may include a data URI or base64
        if not image_base64:
            text = getattr(response, "text", None)
            if text and "data:image" in text:
                # extract after comma
                try:
                    base = text.split(",", 1)[1]
                    image_base64 = base.strip()
                except Exception:
                    image_base64 = None

        # Option 3: maybe the SDK returns a URI in response (image_url)
        if not image_base64 and hasattr(response, "image_uri"):
            # fetch remote image and return base64 (requires requests)
            import requests
            r = requests.get(response.image_uri)
            r.raise_for_status()
            image_base64 = base64.b64encode(r.content).decode("utf-8")

        if not image_base64:
            # best-effort: return raw response for debugging
            return jsonify({"error": "No image found in response", "debug": str(response)}), 500

        return jsonify({"image_base64": image_base64, "format": "png"})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

# ===== Simple chat endpoint (text) =====
@app.post("/chat")
def chat():
    try:
        data = request.json or {}
        message = data.get("message", "").strip()
        if not message:
            return jsonify({"error": "message required"}), 400

        response = client.models.generate_content(
            model=TEXT_MODEL,
            contents=message
        )
        # response.text typically contains the generated text
        reply = getattr(response, "text", str(response))
        return jsonify({"reply": reply})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

# ===== CSV analyze endpoint (optional reuse) =====
@app.post("/analyze")
def analyze():
    try:
        # Accept multipart file or JSON list
        if "file" in request.files:
            df = pd.read_csv(request.files["file"])
        else:
            json_data = request.get_json(force=True, silent=True)
            if not json_data:
                return jsonify({"error": "No file or JSON provided"}), 400
            df = pd.DataFrame(json_data)

        # Minimal validation
        if "sales" not in df.columns or "product" not in df.columns:
            return jsonify({"error": "CSV must have 'product' and 'sales' columns"}), 400
        if not np.issubdtype(df["sales"].dtype, np.number):
            try:
                df["sales"] = pd.to_numeric(df["sales"])
            except Exception:
                return jsonify({"error": "'sales' column must be numeric"}), 400

        total = float(df["sales"].sum())
        avg = float(df["sales"].mean())
        highest = df.loc[df["sales"].idxmax()].to_dict()
        lowest = df.loc[df["sales"].idxmin()].to_dict()

        # Example: ask the LLM for a short insight (optional)
        summary_prompt = f"Summarize these sales results in 2 sentences. Total: {total}, avg: {avg:.2f}, top: {highest['product']} ({highest['sales']})."
        ai_resp = client.models.generate_content(model=TEXT_MODEL, contents=summary_prompt)
        insight = getattr(ai_resp, "text", "")

        return jsonify({
            "total_sales": total,
            "average_sales": round(avg, 2),
            "highest": highest,
            "lowest": lowest,
            "insight": insight
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500


if __name__ == "__main__":
    app.run(debug=True, port=5000)
