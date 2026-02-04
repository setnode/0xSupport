# 🤖 AI Customer Support

**AI-powered, multi-channel customer service automation system.**

Deploy your own intelligent customer support chatbot that works across Telegram, WhatsApp, Instagram, and Email - all powered by Google Gemini AI.

[![Python](https://img.shields.io/badge/Python-3.11+-blue.svg)](https://python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.100+-green.svg)](https://fastapi.tiangolo.com)
[![Docker](https://img.shields.io/badge/Docker-Ready-blue.svg)](https://docker.com)
[![License](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

---

## ✨ Features

- **🧠 RAG System** - Automatically scrapes your website and builds a knowledge base for accurate responses
- **📱 Multi-Channel** - Telegram, WhatsApp, Instagram DM, and Email support
- **🤖 Google Gemini AI** - Powered by Google's latest LLM for natural conversations
- **📊 Admin Dashboard** - Real-time analytics, conversation history, and lead tracking
- **📋 Lead Collection** - Automatically captures customer contact info and exports to Google Sheets
- **⚙️ Fully Configurable** - YAML-based configuration for business info, FAQs, and AI behavior
- **🐳 Docker Ready** - One-command deployment with Docker Compose

---

## 🚀 Quick Start

### 1. Clone and Configure

```bash
git clone https://github.com/yourusername/ai-customer-support.git
cd ai-customer-support

# Copy example configs
cp .env.example .env
cp config/business_config.example.yaml config/business_config.yaml
```

### 2. Configure Your Business

Edit `config/business_config.yaml` with your business details:

```yaml
business:
  name: "Your Business Name"
  website: "https://your-website.com"
  
contact:
  address: "Your address"
  phone: "+1 234 567 8900"
  
policies:
  shipping:
    carrier: "FedEx"
    free_shipping_limit: 100
```

### 3. Set Environment Variables

Edit `.env` file:

```bash
GEMINI_API_KEY=your_google_gemini_api_key
TELEGRAM_BOT_TOKEN=your_telegram_bot_token
ADMIN_PASSWORD=your_secure_admin_password
TARGET_WEBSITE_URL=https://your-website.com
```

### 4. Run with Docker

```bash
docker-compose up -d --build
```

Your API is now running at `http://localhost:8000`

---

## 📁 Project Structure

```
├── app/
│   ├── api/          # Channel endpoints (Telegram, WhatsApp, etc.)
│   ├── admin/        # Admin dashboard routes & auth
│   ├── core/         # Configuration & AI engine
│   ├── rag/          # RAG system (scraper, vector store, retriever)
│   └── static/       # Dashboard HTML/CSS/JS
├── config/           # Business configuration (YAML)
├── data/             # ChromaDB vector storage
├── docker-compose.yml
├── Dockerfile
└── requirements.txt
```

---

## ⚙️ Configuration

### Business Config (`config/business_config.yaml`)

This file contains all your business-specific settings:

| Section | Description |
|---------|-------------|
| `business` | Name, website, description |
| `contact` | Address, phone, email, social links |
| `products` | Categories and product types |
| `policies` | Shipping, returns, payment policies |
| `faq` | Pre-defined Q&A for instant responses |
| `ai_behavior` | Language, tone, restrictions |

### Environment Variables (`.env`)

| Variable | Description |
|----------|-------------|
| `GEMINI_API_KEY` | Google AI Studio API key |
| `TELEGRAM_BOT_TOKEN` | Telegram Bot Father token |
| `ADMIN_PASSWORD` | Dashboard login password |
| `TARGET_WEBSITE_URL` | Your website URL for scraping |

---

## 📡 API Endpoints

| Endpoint | Description |
|----------|-------------|
| `GET /` | API info |
| `GET /health` | Health check |
| `POST /api/chat` | Web chat endpoint |
| `GET /api/business-info` | Business information |
| `POST /api/knowledge-base/update` | Update knowledge base |
| `GET /api/knowledge-base/stats` | KB statistics |
| `POST /api/telegram/webhook` | Telegram webhook |
| `POST /api/whatsapp/webhook` | WhatsApp webhook |
| `GET /admin` | Admin dashboard |

---

## 🔧 Channel Setup

### Telegram Bot

1. Create a bot with [@BotFather](https://t.me/BotFather)
2. Add token to `.env`
3. Set webhook:

```bash
curl "https://api.telegram.org/bot<TOKEN>/setWebhook?url=https://yourdomain.com/api/telegram/webhook"
```

### WhatsApp Business API

1. Set up Meta Business account
2. Configure webhook URL: `https://yourdomain.com/api/whatsapp/webhook`
3. Add access token to `.env`

### Google Sheets Integration

1. Create Google Cloud project
2. Enable Sheets API
3. Create service account
4. Download JSON key to `credentials/google_sheets.json`

---

## 🖥️ Admin Dashboard

Access the admin panel at `/admin`:

- **Default username:** `admin`
- **Password:** Set in `ADMIN_PASSWORD` env variable

Features:
- Real-time message statistics
- Conversation history
- Customer lead management
- Knowledge base management

---

## 🛠️ Development

```bash
# Create virtual environment
python -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Run development server
uvicorn app.main:app --reload
```

---

## 🔒 Security

- All API keys stored in `.env` (never commit this file)
- Admin dashboard protected by session authentication
- Use HTTPS in production
- Enable rate limiting for production

---

## 📄 License

This project is licensed under the MIT License - see [LICENSE](LICENSE) for details.

---

## 🤝 Contributing

Contributions are welcome! Please read [CONTRIBUTING.md](CONTRIBUTING.md) for guidelines.

---

## 📞 Support

- **Issues:** [GitHub Issues](https://github.com/yourusername/ai-customer-support/issues)
- **Discussions:** [GitHub Discussions](https://github.com/yourusername/ai-customer-support/discussions)

---

**Made with ❤️ for businesses everywhere**
