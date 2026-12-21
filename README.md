# ⛩️ KUSABOT-APP (草ボット)

> **Self-hosted LLM chat platform for Linux.**
> Run open-source LLMs on your own hardware: no cloud, no API keys, no data leaving your machine.

![Stack](https://img.shields.io/badge/Next.js-16-black?style=flat-square&logo=next.js)
![Stack](https://img.shields.io/badge/FastAPI-Python-009688?style=flat-square&logo=fastapi)
![Stack](https://img.shields.io/badge/Ollama-inference-orange?style=flat-square)
![Stack](https://img.shields.io/badge/Docker-compose-2496ED?style=flat-square&logo=docker)
![License](https://img.shields.io/badge/license-MIT-green?style=flat-square)

![KUSABOT chat with llama3.2:1b](docs/screenshot.png)

---

## 🧠 What is KUSABOT?

A local AI chat app that runs entirely in Docker: an **Ollama** inference engine, a **FastAPI** backend and a **Next.js** UI.

**Features**
- 🔒 100% local: prompts and chat history stay on your machine
- 🐳 One command deploy: `docker compose up` starts inference, backend and UI
- 🧵 Multi-turn chat: the model sees the conversation, and replies stream token by token
- 🔀 Model picker with every model pulled into Ollama
- 💬 Chat UI with Markdown rendering, syntax-highlighted code blocks and copy buttons
- 🗂️ Chat history saved locally as JSON and listed in the sidebar
- 📊 Live CPU / RAM monitoring for the whole system and for the backend process
- 🎮 GPU inference on NVIDIA cards; can also run on CPU (see Quick Start)

---

## 🛠️ Tech Stack

| Layer | Technology |
|---|---|
| Frontend | Next.js 16 (App Router), React, TypeScript, Tailwind CSS, react-markdown, highlight.js |
| Backend | Python, FastAPI, httpx, psutil |
| Inference | Ollama (default model: `llama3.2:1b`) |
| Deployment | Docker, Docker Compose |

---

## 🔄 From vLLM to Ollama

The first version ran inference on **vLLM** (Llama-3.2-1B on an RTX 4070 Super, with GPU memory utilization and KV-cache limits tuned to leave headroom for other workloads).

I moved to **Ollama** because it fits a desktop app better:
- Models can be pulled and swapped without restarting the stack
- It runs on CPU too, so the app works without an NVIDIA GPU
- Lighter to run next to other services

vLLM is still the better choice for high-throughput serving; it may come back as an optional backend.

---

## 🚀 Quick Start

### Prerequisites
- Docker and Docker Compose
- NVIDIA GPU with the NVIDIA Container Toolkit (default setup)
- No GPU? Remove the `deploy:` block from the `ollama-engine` service in `docker-compose.yml` and Ollama will run on CPU

### 1. Clone
```bash
git clone https://github.com/kkaktusenok/KUSABOT-APP.git
cd KUSABOT-APP
```

### 2. Launch
```bash
docker compose up
```
On first start the Ollama container pulls `llama3.2:1b`.

### 3. Open the UI
Go to `http://localhost:3000`.

---

## 🏗️ Architecture

```
┌──────────────────────────────────────┐
│ Browser: Next.js UI (port 3000)      │
└──────────────┬───────────────────────┘
               │ HTTP (JSON, NDJSON stream)
┌──────────────▼───────────────────────┐
│ FastAPI backend (port 8001)          │
│ /generate  /models  /system_stats    │
│ /get_chats /save_chat /delete_chat   │
└──────────────┬───────────────────────┘
               │ Ollama REST API
┌──────────────▼───────────────────────┐
│ Ollama engine (Docker network only)  │
└──────────────────────────────────────┘
         all services in Docker
```

`/generate` takes the conversation and streams the reply as NDJSON: `{"token": "..."}` lines, then `{"done": true}` or `{"error": "..."}`. The last 20 messages are sent to the model.

The API has no authentication, so Docker Compose publishes the UI and the backend on `127.0.0.1` only. Ollama is not published at all, so it does not conflict with one running on the host.

---

## 📁 Project Structure

```
KUSABOT-APP/
├── frontend/              # Next.js app
│   └── src/
│       ├── app/           # App Router pages (chat UI)
│       ├── components/    # Sidebar, code block
│       └── lib/api.ts     # API client and types
├── backend/
│   ├── main.py            # FastAPI routes, Ollama client, chat storage
│   ├── tests/             # API tests (Ollama is mocked)
│   └── requirements.txt
├── docker-compose.yml     # Ollama + backend + frontend
└── README.md
```

---

## 🔧 Configuration

Set in a `.env` file next to `docker-compose.yml`:

| Variable | Service | Default | Description |
|---|---|---|---|
| `DEFAULT_MODEL` | ollama, backend | `llama3.2:1b` | Model pulled on start and selected by default |
| `NEXT_PUBLIC_API_URL` | frontend | `http://localhost:8001` | Backend URL, applied at build time |

When the backend runs outside Docker it also reads `OLLAMA_BASE_URL`, `CORS_ORIGINS`, `MAX_HISTORY` and `DATA_DIR`.

To add another model, pull it and pick it in the header:
```bash
docker exec kusabot-ollama ollama pull qwen2.5-coder:1.5b
```

---

## 🧪 Development

```bash
cd backend
pip install -r requirements-dev.txt
pytest
ruff check .
```

---

## 🗺️ Roadmap

- Chat with your documents (RAG)
- Tool calling
- Optional vLLM backend for high-throughput use

---

## 🧹 Cleanup

```bash
docker compose down        # stop
docker compose down -v     # stop and delete downloaded model weights
```

---

## 📄 License

MIT

*Built by [kkaktusenok](https://github.com/kkaktusenok)*
