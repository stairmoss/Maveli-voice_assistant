# Maveli Voice Assistant (മാവേലി)

A professional-grade, multi-backend, hands-free Malayalam CLI Voice Assistant styled after **King Mahabali**. 

The assistant provides a grand, welcoming "Royal" experience, outputting logs in dual-mode (Malayalam script and Manglish) while generating deep, resonant synthesized Malayalam speech.

---

## Key Features

### 1. Multi-Provider LLM Routing & Failover
- **Primary Backend**: Configure your choice of API via `LLM_PROVIDER` in your `.env` file:
  - `HACKCLUB`: Hack Club AI Proxy (Default: Qwen-32B).
  - `GEMINI`: Google Gemini API (`gemini-2.5-flash`).
  - `ANTHROPIC`: Anthropic Claude API (`claude-3-5-sonnet-20241022`).
  - `OLLAMA`: Offline local LLM instance.
- **Sequential Local Fallbacks**: If the cloud API goes offline, the assistant instantly triggers sequential local fallbacks through your Ollama instance (`FALLBACK_MODELS`).

### 2. Intelligent Local Probing (Zero Latency Startup)
- On startup, the assistant queries the local Ollama API (`/api/tags`) to auto-detect downloaded models (e.g., `qwen2.5:3b`, `qwen2.5-coder:3b`).
- It automatically configures default fallbacks from your available local models, preventing long network timeout loops.

### 3. Local-Context RAG (Retrieval-Augmented Generation)
- **School & ATL Archives**: Integrated [school_data.json](school_data.json) (history of Vyasa Vidya Peethom since 1979, ATL Lab sanctioned in 2019) and [people.json](people.json) (leadership, committee officers, ATL student innovators, and staff).
- **Zero-Bloat System Prompt**: Facts are **not** hardcoded in the system prompt. Instead, the assistant performs lightweight keyword scanning on the user query.
- **Selective Injection**: If a name or school keyword is matched, the factual context is injected into the model's prompt. Otherwise, it stays blank, keeping casual chats fast and conversational.

### 4. Audio Processing & "Royal Resonance"
- **STT**: Capture through standard microphones using Google Speech Recognition tuned to `ml-IN` for instant translation.
- **Hardware Error Suppression**: All low-level ALSA, JACK, and PyAudio console logs are suppressed via a C-level stderr redirector context manager.
- **TTS**: High-end Malayalam synthesis via `edge-tts` (`ml-IN-MidhunNeural`) with speed rate and pitch tuning.
- **Low-Pass Filter**: Audio is processed through `pydub`'s low-pass filter at `2000Hz` to strip high-frequency noise and enrich the low-end bass resonance.

---

## Configuration & Setup

### 1. Requirements
Ensure your Linux system has `portaudio` and standard audio utilities installed:
```bash
sudo apt-get install portaudio19-dev libasound2-dev ffmpeg aplay paplay
```

### 2. Environment Variables (`.env`)
Create a `.env` file in the root directory (ignored by Git):
```env
# Choose provider: HACKCLUB, GEMINI, ANTHROPIC, or OLLAMA
LLM_PROVIDER=HACKCLUB

# API Keys (Configure the ones you use)
HACKCLUB_API_KEY=your_hackclub_key
GEMINI_API_KEY=your_gemini_key
ANTHROPIC_API_KEY=your_anthropic_key

# Local Ollama Configurations
OLLAMA_MODEL=qwen2.5:3b
FALLBACK_MODELS=qwen2.5:3b,qwen2.5-coder:3b,llama3.2
```

### 3. Global Executable
Use the executive wrapper script to launch the assistant from anywhere:
```bash
# Set up a symlink or execute directly
./maveli
```

---

## File Structure
```
├── app.py               # Main CLI app and orchestration logic
├── people.json          # RAG database of school committee, staff, and ATL team (Git ignored)
├── school_data.json     # RAG database of school history and ATL lab setup (Git ignored)
├── requirements.txt     # Python package dependencies
├── .env                 # API Keys and provider selection (Git ignored)
├── .gitignore           # Keeps databases, configs, and media caches local
└── README.md            # You are here!
```
