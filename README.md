# ⛩️ KUSABOT-APP (草ボット)

> **Self-hosted LLM chat platform for Linux.**
> Run open-source LLMs on your own hardware: no cloud, no API keys, no data leaving your machine.

![Stack](https://img.shields.io/badge/Next.js-16-black?style=flat-square&logo=next.js)
![Stack](https://img.shields.io/badge/FastAPI-Python-009688?style=flat-square&logo=fastapi)
![Stack](https://img.shields.io/badge/Ollama-inference-orange?style=flat-square)
![Stack](https://img.shields.io/badge/Docker-compose-2496ED?style=flat-square&logo=docker)
![License](https://img.shields.io/badge/license-MIT-green?style=flat-square)

---

## 🧠 What is KUSABOT?

A local AI chat app that runs entirely in Docker: an **Ollama** inference engine, a **FastAPI** backend and a **Next.js** UI.

**Features**
- 🔒 100% local: prompts and chat history stay on your machine
- 🐳 One command deploy: `docker compose up` starts inference, backend and UI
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
               │ HTTP (JSON)
┌──────────────▼───────────────────────┐
│ FastAPI backend (port 8001)          │
│ /generate  /models  /system_stats    │
│ /get_chats /save_chat /delete_chat   │
└──────────────┬───────────────────────┘
               │ Ollama REST API
┌──────────────▼───────────────────────┐
│ Ollama engine (port 11434)           │
└──────────────────────────────────────┘
         all services in Docker
```

Responses are returned as a single JSON reply (no token streaming yet).

---

## 📁 Project Structure

```
KUSABOT-APP/
├── frontend/              # Next.js app
│   └── src/
│       ├── app/           # App Router pages (chat UI)
│       └── components/    # Sidebar
├── backend/
│   ├── main.py            # FastAPI routes, Ollama client, chat storage
│   └── requirements.txt
├── docker-compose.yml     # Ollama + backend + frontend
└── README.md
```

---

## 🔧 Configuration

Set in `docker-compose.yml`:

| Variable | Service | Default | Description |
|---|---|---|---|
| `DEFAULT_MODEL` | backend | `llama3.2:1b` | Ollama model used for chat |
| `NEXT_PUBLIC_API_URL` | frontend | `http://localhost:8001` | Backend URL |

To use another model, change `DEFAULT_MODEL` and the `ollama pull` command in the `ollama-engine` entrypoint.

---

## 🗺️ Roadmap

- Token streaming (SSE) from backend to UI
- Model picker that lists all locally pulled Ollama models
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
