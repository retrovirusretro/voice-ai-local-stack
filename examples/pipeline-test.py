"""
Voice AI Local Stack — Full Pipeline Test
Tests: FunASR (STT) → Ollama (LLM) → CosyVoice (TTS)

Usage:
    pip install requests
    python3 examples/pipeline-test.py
    python3 examples/pipeline-test.py --text "Tell me a joke"
    python3 examples/pipeline-test.py --audio path/to/audio.wav
"""

import argparse
import base64
import json
import os
import sys
import time

try:
    import requests
except ImportError:
    print("Install requests: pip install requests")
    sys.exit(1)

FUNASR_URL = "http://localhost:10096"
OLLAMA_URL = "http://localhost:11434"
COSYVOICE_URL = "http://localhost:50000"
OLLAMA_MODEL = "llama3"


def check_services():
    """Verify all services are reachable."""
    services = {
        "FunASR": f"{FUNASR_URL}/health",
        "Ollama": f"{OLLAMA_URL}/api/tags",
        "CosyVoice": f"{COSYVOICE_URL}/health",
    }
    print("Checking services...")
    for name, url in services.items():
        try:
            r = requests.get(url, timeout=5)
            print(f"  ✅ {name} — {r.status_code}")
        except Exception as e:
            print(f"  ❌ {name} — {e}")
            return False
    return True


def transcribe(audio_path: str) -> str:
    """Run FunASR speech-to-text."""
    print(f"\n[1/3] FunASR: transcribing {audio_path}...")
    with open(audio_path, "rb") as f:
        audio_b64 = base64.b64encode(f.read()).decode()

    t0 = time.time()
    r = requests.post(
        f"{FUNASR_URL}/api/transcribe",
        json={"audio_base64": audio_b64, "language": "auto"},
        timeout=30,
    )
    elapsed = time.time() - t0
    text = r.json().get("text", "")
    print(f"  Transcript ({elapsed:.1f}s): {text}")
    return text


def ask_llm(text: str) -> str:
    """Run Ollama LLM."""
    print(f"\n[2/3] Ollama ({OLLAMA_MODEL}): generating response...")
    t0 = time.time()
    r = requests.post(
        f"{OLLAMA_URL}/api/generate",
        json={"model": OLLAMA_MODEL, "prompt": text, "stream": False},
        timeout=60,
    )
    elapsed = time.time() - t0
    response = r.json().get("response", "")
    print(f"  Response ({elapsed:.1f}s): {response[:100]}{'...' if len(response) > 100 else ''}")
    return response


def synthesize(text: str, output_path: str = "output.wav") -> str:
    """Run CosyVoice TTS."""
    print(f"\n[3/3] CosyVoice: synthesizing speech...")
    t0 = time.time()
    r = requests.post(
        f"{COSYVOICE_URL}/api/tts",
        json={"text": text, "speed": 1.0, "format": "wav"},
        timeout=30,
    )
    elapsed = time.time() - t0

    if r.headers.get("content-type", "").startswith("application/json"):
        audio_b64 = r.json().get("audio_base64", "")
        with open(output_path, "wb") as f:
            f.write(base64.b64decode(audio_b64))
    else:
        with open(output_path, "wb") as f:
            f.write(r.content)

    print(f"  Saved to {output_path} ({elapsed:.1f}s)")
    return output_path


def main():
    parser = argparse.ArgumentParser(description="Voice AI Pipeline Test")
    parser.add_argument("--text", help="Text input (skip STT)")
    parser.add_argument("--audio", help="Audio file path (WAV/MP3)")
    parser.add_argument("--output", default="output.wav", help="Output audio path")
    parser.add_argument("--model", default="llama3", help="Ollama model name")
    args = parser.parse_args()

    global OLLAMA_MODEL
    OLLAMA_MODEL = args.model

    if not check_services():
        print("\nSome services are not running. Start them with:")
        print("  docker compose up -d  (extend mode)")
        print("  docker compose -f docker-compose.standalone.yml up -d  (standalone)")
        sys.exit(1)

    print("\n" + "="*50)

    t_total = time.time()

    # Step 1: Get text
    if args.audio:
        user_text = transcribe(args.audio)
    elif args.text:
        user_text = args.text
        print(f"\n[1/3] Input text: {user_text}")
    else:
        user_text = input("\nType your message (or press Enter for default): ").strip()
        if not user_text:
            user_text = "Hello! Please introduce yourself in one sentence."

    # Step 2: LLM
    llm_response = ask_llm(user_text)

    # Step 3: TTS
    output_path = synthesize(llm_response, args.output)

    total = time.time() - t_total
    print(f"\n{'='*50}")
    print(f"✅ Pipeline complete in {total:.1f}s")
    print(f"   Audio saved: {output_path}")
    print(f"\nPlay it:")
    print(f"  Windows: start {output_path}")
    print(f"  Mac:     afplay {output_path}")
    print(f"  Linux:   aplay {output_path}")


if __name__ == "__main__":
    main()
