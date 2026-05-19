# 🎯 SmartPrice AI — E-Commerce Price Tracker & Alert System

> A production-ready, AI-powered price monitoring system for Amazon & Flipkart with automated WhatsApp/Email alerts, price prediction, and a modern Streamlit dashboard.

![Python](https://img.shields.io/badge/Python-3.11-blue?logo=python)
![Streamlit](https://img.shields.io/badge/Streamlit-1.35-red?logo=streamlit)
![SQLite](https://img.shields.io/badge/Database-SQLite-green?logo=sqlite)
![Docker](https://img.shields.io/badge/Docker-Ready-blue?logo=docker)
![License](https://img.shields.io/badge/License-MIT-yellow)

---

## 📸 Features

| Feature | Description |
|---|---|
| 🔐 **User Auth** | Signup/Login with bcrypt password hashing |
| 🛒 **Multi-Platform** | Track Amazon.in & Flipkart.com products |
| 🤖 **AI Prediction** | Linear Regression price forecasting with confidence score |
| 📊 **Interactive Charts** | Plotly price history, gauges, comparison charts |
| 🔔 **Smart Alerts** | WhatsApp (Twilio) + Email (SMTP) when price drops |
| ⏰ **Auto Scheduler** | Background price scraping every 30 min (configurable) |
| 🔄 **Selenium Fallback** | Chrome headless backup when requests get blocked |
| 📥 **Export Reports** | CSV & professional PDF reports |
| 🌙 **Dark Mode** | Full dark/light theme toggle |
| 🛡️ **Admin Dashboard** | System stats, alert history, manual trigger |

---

## 🚀 Quick Start

### 1. Clone & Setup

```bash
git clone https://github.com/yourusername/smartprice-ai.git
cd smartprice-ai

python -m venv venv
source venv/bin/activate   # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Configure Environment

```bash
cp .env.example .env
# Edit .env with your Twilio and SMTP credentials
```

### 3. Run

```bash
streamlit run app.py
```

Open: **http://localhost:8501**

---

## 🐳 Docker Deployment

```bash
docker-compose up --build
```

Or manually:

```bash
docker build -t smartprice-ai .
docker run -p 8501:8501 --env-file .env smartprice-ai
```

---

## 📱 WhatsApp Setup (Twilio)

1. Create a free account at [twilio.com](https://twilio.com)
2. Enable the **WhatsApp Sandbox** in Twilio Console
3. Copy your **Account SID** and **Auth Token** to `.env`
4. Users send `join <your-sandbox-code>` to `+14155238886` to join

---

## 📧 Email Setup (Gmail)

1. Enable **2-Factor Authentication** on your Gmail
2. Go to **Google Account → Security → App Passwords**
3. Generate an App Password for "Mail"
4. Add to `.env` as `SMTP_PASSWORD`

---

## 🤖 AI Price Prediction

SmartPrice AI uses **Scikit-learn Linear Regression** on your product's historical price data to:
- **Forecast prices** for the next 7 days
- **Calculate drop probability** to your target price
- **Classify trend** as Increasing / Decreasing / Stable
- **Show R² confidence score** of the model

> Accuracy improves as more price history accumulates (minimum 3 data points)

---

## 🗂️ Project Structure

```
smartprice_ai/
├── app.py                  # Main Streamlit app (UI + routing)
├── utils/
│   ├── database.py         # SQLite schema + all CRUD helpers
│   ├── scraper.py          # Amazon & Flipkart scraper + Selenium fallback
│   ├── notifications.py    # WhatsApp (Twilio) + Email (SMTP) alerts
│   ├── ai_predictor.py     # ML price prediction (Linear Regression)
│   ├── scheduler.py        # APScheduler background job
│   ├── charts.py           # Plotly chart builders
│   └── exporter.py         # CSV + PDF report generation
├── data/                   # SQLite database (auto-created)
├── exports/                # Generated report files
├── .streamlit/
│   └── config.toml         # Streamlit theme config
├── requirements.txt
├── Dockerfile
├── docker-compose.yml
└── .env.example
```

---

## 🛠️ Tech Stack

| Layer | Technology |
|---|---|
| Frontend | Streamlit 1.35 |
| Backend | Python 3.11 |
| Database | SQLite + custom ORM |
| Scraping | BeautifulSoup4, Requests, Fake-UserAgent |
| Fallback | Selenium + ChromeDriver |
| Scheduler | APScheduler |
| Notifications | Twilio WhatsApp API, SMTP |
| ML/AI | Scikit-learn (Linear Regression) |
| Charts | Plotly |
| Auth | bcrypt |
| Reports | ReportLab (PDF), csv (CSV) |
| Deployment | Docker, Docker Compose |

---

## ⚙️ Configuration

| Variable | Description |
|---|---|
| `TWILIO_ACCOUNT_SID` | Twilio Account SID |
| `TWILIO_AUTH_TOKEN` | Twilio Auth Token |
| `TWILIO_WHATSAPP_FROM` | Twilio WhatsApp number |
| `SMTP_HOST` | SMTP server (default: smtp.gmail.com) |
| `SMTP_PORT` | SMTP port (default: 587) |
| `SMTP_USER` | Your Gmail address |
| `SMTP_PASSWORD` | Gmail App Password |
| `SCRAPE_INTERVAL_MINUTES` | How often to scrape (default: 30) |
| `DB_PATH` | SQLite DB file path |

---

## 🔧 Error Handling

- ✅ Invalid URLs → User-friendly error message
- ✅ CAPTCHA / Bot block → Selenium headless fallback
- ✅ Network timeout → Graceful retry message
- ✅ Missing product data → Partial data saved, logged
- ✅ Twilio/SMTP failures → Logged, app continues running

---

## 📊 Database Schema

```
users          → id, username, email, password (bcrypt), phone
products       → id, user_id, nickname, url, platform, target_price,
                 current_price, original_price, title, image_url,
                 rating, availability, is_active, alert_sent
price_history  → id, product_id, price, scraped_at
alerts         → id, user_id, product_id, channel, message, sent_at
```

---

## 🎓 Academic / Interview Notes

This project demonstrates:
- **Full-stack development** with Python + Streamlit
- **Web scraping** with anti-bot techniques (user-agent rotation, delays)
- **Machine Learning** applied to a real business problem
- **API integration** (Twilio, SMTP)
- **Background job scheduling** with APScheduler
- **Database design** with SQLite
- **Authentication** with bcrypt
- **Docker containerization** for deployment
- **PDF report generation** with ReportLab

---

## 📄 License

MIT License — free to use for academic and personal projects.

---

*Built with ❤️ using Python, Streamlit, and open-source tools.*
