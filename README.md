# Voice AI Local Stack

> **Full local voice pipeline: speak → transcribe → think → respond.**
> FunASR (STT) + Ollama (LLM) + CosyVoice 3 (TTS) + n8n (orchestration).
> Zero cloud. Zero cost. ~150ms latency end-to-end.

## Pipeline

```
🎤 You speak
    ↓
FunASR (Speech → Text, runs locally, port 10095)
    ↓
Ollama / llama3 (Text → Response, runs locally, port 11434)
    ↓
CosyVoice 3 (Text → Speech, 150ms latency, port 50000)
    ↓
🔊 You hear the response
```

Optional: n8n orchestrates the pipeline via HTTP requests (port 5678).

---

## Why This Stack?

| Component | Why This Choice |
|-----------|----------------|
| **FunASR** | Best open-source Chinese/multilingual STT. Also excellent for English. Real-time streaming support. |
| **Ollama** | Local LLM inference, no API key, works with llama3/phi3/qwen2 |
| **CosyVoice 3** | State-of-the-art TTS from Alibaba. 150ms latency. Voice cloning support. Natural prosody. |
| **n8n** | Visual pipeline orchestration. Pre-built workflow included. |

---

## Prerequisites

- Docker Desktop
- 8 GB RAM (16 GB recommended for GPU acceleration)
- Microphone (for live voice input)

---

## Quickstart

### Option A: Extend existing agent-stack (recommended)

If you already have Ollama + n8n running:

```bash
git clone https://github.com/retrovirusretro/voice-ai-local-stack
cd voice-ai-local-stack
cp .env.example .env
docker compose up -d
```

This adds FunASR + CosyVoice 3 to your network. Ollama and n8n are already there.

### Option B: Standalone (includes everything)

```bash
docker compose -f docker-compose.standalone.yml up -d
```

### Pull a language model (first time):

```bash
docker exec -it ollama ollama pull llama3
```

---

## Test the Pipeline

### Test FunASR (Speech → Text)

```bash
# WebSocket test (Python)
python3 examples/test-funasr.py --audio examples/sample.wav
# Expected output: {"text": "hello world"}
```

### Test Ollama (Text → Response)

```bash
curl http://localhost:11434/api/generate \
  -d '{"model":"llama3","prompt":"Say hello in one sentence.","stream":false}'
```

### Test CosyVoice 3 (Text → Speech)

```bash
curl -X POST http://localhost:50000/api/tts \
  -H "Content-Type: application/json" \
  -d '{"text": "Hello! I am your local AI assistant.", "speed": 1.0}' \
  --output output.wav

# Play it:
# Windows: start output.wav
# Mac: afplay output.wav
# Linux: aplay output.wav
```

### Full Pipeline Test

```bash
python3 examples/pipeline-test.py
# Records 5 seconds of audio → transcribes → LLM responds → TTS plays response
```

---

## n8n Workflow

Import the pre-built workflow: `n8n-workflows/voice-pipeline.json`

```
n8n UI (localhost:5678) → Workflows → Import from file → voice-pipeline.json
```

**What the workflow does:**
1. Webhook trigger: receives audio file (base64) or text
2. If audio: HTTP → FunASR → transcribed text
3. HTTP → Ollama → LLM response
4. HTTP → CosyVoice 3 → audio (base64)
5. Returns: `{text_response, audio_base64, transcript}`

**Webhook endpoint:**
```bash
# Send audio file:
curl -X POST http://localhost:5678/webhook/voice-pipeline \
  -H "Content-Type: application/json" \
  -d "{\"audio_base64\": \"$(base64 -w0 input.wav)\"}"

# Or send text directly (skip STT):
curl -X POST http://localhost:5678/webhook/voice-pipeline \
  -H "Content-Type: application/json" \
  -d '{"text": "What is the weather like today?"}'
```

---

## CosyVoice 3 Features

CosyVoice 3 supports advanced TTS features:

```python
# Standard TTS
{"text": "Hello world", "speed": 1.0}

# Voice cloning (3-second reference audio)
{"text": "Hello world", "reference_audio_base64": "...", "reference_text": "reference words"}

# Emotion control
{"text": "That's amazing!", "emotion": "happy"}
{"text": "I'm sorry to hear that.", "emotion": "sad"}

# Multilingual
{"text": "Merhaba, nasılsın?", "language": "tr"}
{"text": "Bonjour tout le monde", "language": "fr"}
```

---

## Language Support

| Language | FunASR | CosyVoice 3 | Ollama model |
|----------|--------|-------------|-------------|
| English | ✅ Excellent | ✅ | llama3 |
| Chinese | ✅ Best-in-class | ✅ Native | qwen2 |
| Turkish | ✅ Good | ✅ | qwen2 |
| German | ✅ Good | ✅ | llama3 |
| French | ✅ Good | ✅ | llama3 |
| Japanese | ✅ Good | ✅ | qwen2 |

---

## Container Reference

| Service | Port | Purpose |
|---------|------|---------|
| funasr | 10095 | Speech-to-Text (WebSocket) |
| cosyvoice | 50000 | Text-to-Speech (HTTP) |
| ollama* | 11434 | LLM inference |
| n8n* | 5678 | Pipeline orchestration |

*Standalone mode includes these. Extend mode reuses existing containers.

---

## Troubleshooting

**FunASR not connecting**
```bash
docker logs funasr --tail 30
# Check: model download complete? (first start downloads ~1.5GB)
```

**CosyVoice slow first response**
```bash
# First request loads models into memory (~10s). Subsequent requests are fast.
docker logs cosyvoice --tail 20
```

**Audio quality issues**
- Input: use 16kHz mono WAV for best FunASR results
- Output: CosyVoice returns 22kHz WAV

---

## Use Cases

- **Local voice assistant** — private Siri/Alexa with your own LLM
- **Voice-controlled smart home** — combine with Home Assistant via n8n
- **Language learning** — speak → AI corrects → reads correct version aloud
- **Accessibility tool** — voice interface for any text-based application
- **Customer service demo** — voice-enabled chatbot over your knowledge base

---

*FunASR: MIT | CosyVoice 3: Apache 2.0 | This guide: MIT*
