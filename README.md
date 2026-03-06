# 🔮 0xSupport

**AI-powered, multi-channel customer support system with Shelby Protocol decentralized storage.**

An intelligent customer support chatbot built on the Shelby Protocol ecosystem. Leverages Google Gemini AI for natural conversations, RAG (Retrieval-Augmented Generation) for accurate responses, and Shelby's decentralized blob storage on the Aptos blockchain for data persistence and backup.

[![Python](https://img.shields.io/badge/Python-3.11+-blue.svg)](https://python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.109+-green.svg)](https://fastapi.tiangolo.com)
[![Shelby](https://img.shields.io/badge/Shelby-Protocol-purple.svg)](https://docs.shelby.xyz)
[![Aptos](https://img.shields.io/badge/Aptos-Blockchain-teal.svg)](https://aptos.dev)
[![Docker](https://img.shields.io/badge/Docker-Ready-blue.svg)](https://docker.com)
[![License](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

---

## 🌟 Why 0xSupport?

0xSupport combines the power of modern AI with blockchain-based decentralized storage:

- **AI Intelligence** — Google Gemini processes customer queries with context-aware responses
- **Data Sovereignty** — Conversation logs, knowledge bases, and configs stored on Shelby's decentralized network
- **Multi-Channel** — One system serves Telegram, WhatsApp, Instagram, and Email simultaneously
- **Always Available** — Data persisted on Aptos blockchain cannot be lost or censored

---

## ✨ Features

| Feature | Description |
|---------|-------------|
| 🧠 **RAG System** | Scrapes your website to build a knowledge base for accurate AI responses |
| 📱 **Multi-Channel** | Telegram, WhatsApp, Instagram DM, and Email support |
| 🤖 **Google Gemini AI** | Powered by Google's latest LLM for natural conversations |
| 🔮 **Shelby Protocol** | Decentralized blob storage on Aptos for data backup & persistence |
| 📊 **Admin Dashboard** | Real-time analytics, conversation history, and lead tracking |
| 📋 **Lead Collection** | Auto-captures customer contacts and exports to Google Sheets |
| ⚙️ **YAML Config** | Fully configurable business info, FAQs, and AI behavior |
| 🐳 **Docker Ready** | One-command deployment with Docker Compose |

---

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────┐
│                    0xSupport                           │
├──────────────┬──────────────┬───────────────────────────┤
│   Channels   │   AI Core    │   Storage Layer           │
│              │              │                           │
│  Telegram    │  Gemini AI   │  ChromaDB (Vector DB)     │
│  WhatsApp    │  RAG System  │  Shelby Protocol (Blobs)  │
│  Instagram   │  FAQ Engine  │  Redis (Cache)            │
│  Email       │  Lead Extrc  │                           │
│  Web Chat    │              │                           │
├──────────────┴──────────────┴───────────────────────────┤
│  FastAPI Backend (:8000)  │  Shelby Service (:3001)     │
│  Python + Uvicorn         │  Node.js + Express + SDK    │
└───────────────────────────┴─────────────────────────────┘
                                      │
                              ┌───────┴───────┐
                              │ Aptos Network │
                              │ (Blockchain)  │
                              └───────────────┘
```

---

## 🚀 Quick Start

### Prerequisites

- Python 3.11+
- Node.js 22+ (for Shelby service)
- Docker & Docker Compose (optional)

### 1. Clone & Configure

```bash
git clone https://github.com/setnode/0xSupport.git
cd 0xSupport

cp .env.example .env
cp config/business_config.example.yaml config/business_config.yaml
```

### 2. Configure Environment

Edit `.env` with your API keys:

```bash
# AI Engine
GEMINI_API_KEY=your_google_gemini_api_key

# Channels
TELEGRAM_BOT_TOKEN=your_telegram_bot_token

# Shelby Protocol
SHELBY_PRIVATE_KEY=ed25519-priv-...
SHELBY_API_KEY=aptoslabs_***
SHELBY_NETWORK=testnet

# Admin
ADMIN_PASSWORD=your_secure_password
```

### 3. Configure Business

Edit `config/business_config.yaml`:

```yaml
business:
  name: "Your Business"
  website: "https://your-website.com"

contact:
  phone: "+90 555 123 4567"
  email: "info@example.com"

ai_behavior:
  language: "tr"
  tone: "friendly_professional"
```

### 4. Run with Docker

```bash
docker-compose up -d --build
```

Or run manually:

```bash
# Terminal 1 — Shelby Service
cd shelby && npm install && npm start

# Terminal 2 — API Server
pip install -r requirements.txt
uvicorn app.main:app --reload
```

🌐 **API**: `http://localhost:8000`
🔮 **Shelby**: `http://localhost:3001`
📊 **Admin**: `http://localhost:8000/admin`

---

## 📁 Project Structure

```
0xSupport/
├── app/
│   ├── api/              # Channel endpoints
│   │   ├── telegram.py   # Telegram bot webhook
│   │   ├── whatsapp.py   # WhatsApp Business API
│   │   ├── instagram.py  # Instagram DM webhook
│   │   ├── email.py      # Email handler (SMTP/IMAP)
│   │   └── shelby.py     # Shelby storage API
│   ├── admin/            # Admin dashboard
│   │   ├── routes.py     # Dashboard routes
│   │   ├── auth.py       # Session authentication
│   │   └── stats.py      # Analytics collector
│   ├── core/             # Core modules
│   │   ├── ai_engine.py  # Gemini AI + prompt builder
│   │   └── config.py     # Settings management
│   ├── integrations/     # External services
│   │   ├── shelby_client.py  # Shelby HTTP bridge
│   │   └── google_sheets.py  # Sheets export
│   ├── rag/              # RAG System
│   │   ├── retriever.py  # Context retriever
│   │   ├── vector_store.py   # ChromaDB interface
│   │   └── web_scraper.py    # Website scraper
│   └── static/admin/     # Dashboard UI
├── shelby/               # Shelby Protocol microservice
│   ├── src/index.ts      # Express + Shelby SDK
│   ├── package.json
│   ├── tsconfig.json
│   └── Dockerfile
├── config/               # Business configuration
├── docker-compose.yml
├── Dockerfile
├── requirements.txt
└── README.md
```

---

## 📡 API Reference

### Core Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/` | API info |
| `GET` | `/health` | Health check |
| `POST` | `/api/chat` | Web chat |
| `GET` | `/api/business-info` | Business info |

### Knowledge Base

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/api/knowledge-base/update` | Scrape & update KB |
| `GET` | `/api/knowledge-base/stats` | KB statistics |
| `POST` | `/api/knowledge-base/search` | Semantic search |

### Shelby Storage

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/api/shelby/status` | Shelby service status |
| `POST` | `/api/shelby/upload` | Upload data blob |
| `POST` | `/api/shelby/upload-file` | Upload file |
| `GET` | `/api/shelby/download/{name}` | Download blob |
| `GET` | `/api/shelby/blobs` | List all blobs |
| `POST` | `/api/shelby/backup/conversations` | Backup conversations |
| `POST` | `/api/shelby/backup/knowledge-base` | Backup KB |
| `POST` | `/api/shelby/backup/config` | Backup config |
| `POST` | `/api/shelby/backup/all` | Full backup |

### Webhooks

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/api/telegram/webhook` | Telegram webhook |
| `POST` | `/api/whatsapp/webhook` | WhatsApp webhook |
| `POST` | `/api/instagram/webhook` | Instagram webhook |

### Admin

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/admin` | Admin dashboard |
| `GET` | `/admin/shelby` | Shelby storage panel |

---

## 🔮 Shelby Protocol Integration

0xSupport uses the [Shelby Protocol](https://docs.shelby.xyz) for decentralized data storage on the Aptos blockchain.

### Setup

1. **Create Account**: Follow the [Shelby Quickstart](https://docs.shelby.xyz/protocol/quickstart)
2. **Fund Account**: 
   - [ShelbyUSD Faucet](https://docs.shelby.xyz/apis/faucet/shelbyusd) — for storage payments
   - [APT Faucet](https://docs.shelby.xyz/apis/faucet/aptos) — for gas fees
3. **Configure**: Add `SHELBY_PRIVATE_KEY` and `SHELBY_API_KEY` to `.env`

### What Gets Stored on Shelby

| Data | Blob Path | Retention |
|------|-----------|-----------|
| Conversations | `backups/conversations/{timestamp}.json` | 90 days |
| Knowledge Base | `backups/knowledge-base/{timestamp}.json` | 90 days |
| Business Config | `config/business_config.json` | 365 days |
| User Uploads | `uploads/{filename}` | Configurable |

### Tech Stack

- **Shelby SDK**: `@shelby-protocol/sdk` (TypeScript)
- **Blockchain**: Aptos (Ed25519 accounts)
- **Network**: Shelbynet (testnet)
- **Bridge**: Node.js Express → Python FastAPI via HTTP

---

## 🔧 Channel Setup

### Telegram Bot

1. Create bot with [@BotFather](https://t.me/BotFather)
2. Add `TELEGRAM_BOT_TOKEN` to `.env`
3. Set webhook: `curl "https://api.telegram.org/bot<TOKEN>/setWebhook?url=https://yourdomain.com/api/telegram/webhook"`

### WhatsApp Business API

1. Setup [Meta Business](https://business.facebook.com) account
2. Configure webhook: `https://yourdomain.com/api/whatsapp/webhook`
3. Add tokens to `.env`

### Google Sheets

1. Create [Google Cloud](https://console.cloud.google.com) project
2. Enable Sheets API → Create service account
3. Download JSON key to `credentials/google_sheets.json`

---

## 🖥️ Admin Dashboard

Access at `/admin`:

- **Login**: `admin` / `ADMIN_PASSWORD`
- **Dashboard**: Real-time stats, messages, leads
- **Shelby Panel** (`/admin/shelby`): Blob management, backups, storage analytics

---

## 🛠️ Development

```bash
# Python backend
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload

# Shelby service
cd shelby && npm install && npm run dev
```

---

## 🔒 Security

- All API keys stored in `.env` (gitignored)
- Shelby private keys never exposed to frontend
- Admin dashboard protected by session auth
- HTTPS required in production

---

## 📄 License

MIT License — see [LICENSE](LICENSE) for details.

---

## 🤝 Contributing

Contributions welcome! See [CONTRIBUTING.md](CONTRIBUTING.md) for guidelines.

---

<div align="center">

**Built with 🔮 on [Shelby Protocol](https://shelby.xyz) + [Aptos](https://aptos.dev)**

*Decentralized AI Customer Support for the Web3 Era*

</div>
