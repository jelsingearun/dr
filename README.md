# Real-Time Driver Drowsiness Detection System 🚗💤

**Advanced AI-powered system for real-time monitoring of driver fatigue using behavioral heuristics and computer vision.**

![Status](https://img.shields.io/badge/Status-Production%20Ready-brightgreen)
![Python](https://img.shields.io/badge/Python-3.12+-blue)
![React](https://img.shields.io/badge/React-18+-blue)
![FastAPI](https://img.shields.io/badge/FastAPI-Latest-009688)
![MongoDB](https://img.shields.io/badge/MongoDB-Latest-green)
![License](https://img.shields.io/badge/License-MIT-green)

---

## 📋 Table of Contents

- [Quick Start](#quick-start)
- [Features](#features)
- [Project Structure](#project-structure)
- [Requirements & Dependencies](#requirements--dependencies)
- [Installation & Setup](#installation--setup)
- [Running the Project](#running-the-project)
- [API Documentation](#api-documentation)
- [Security & Privacy](#security--privacy)
- [Database Schema & ACID Compliance](#database-schema--acid-compliance)
- [Troubleshooting](#troubleshooting)

---

## 🚀 Quick Start

### Windows (PowerShell / Command Prompt)

**Option 1: Two Separate Terminals (Recommended)**

**Terminal 1 (Backend):**
```powershell
# Create and activate virtual environment
python -m venv venv
.\venv\Scripts\activate

# Install dependencies and run
pip install -r requirements.txt
python main.py
```

**Terminal 2 (Frontend):**
```powershell
cd frontend
npm install
npm run dev
```

### Access the Application
- **Frontend**: http://localhost:5173
- **API**: http://localhost:5000 (FastAPI Swagger Docs at `/docs`)

---

## ✨ Features

- ✅ **AI-Powered Monitoring** — Real-time detection of EAR (Eye Aspect Ratio), MAR (Mouth Aspect Ratio), and PERCLOS.
- ✅ **Secure Authentication** — User login and signup with secure password hashing and session management.
- ✅ **Interactive Dashboard** — Live visuals of blink counts, yawn frequency, and fatigue scores.
- ✅ **Session History** — Automatic generation of `session_report.csv` and history visualization.
- ✅ **Multi-Channel Alerts** — Voice alerts, UI notifications, and automated Telegram alerts.
- ✅ **Live Health Check** — Comprehensive system verification for venv, configs, and dependencies.
- ✅ **Responsive Design** — Modern dark-mode UI built with React and Tailwind CSS.

---

## 📁 Project Structure

```
RealTime_driver_drowsiness_detection/
│
├── src/                               # Core Source Code
│   ├── alerts/                       # Voice, Telegram & WhatsApp Alerts
│   ├── camera/                       # Video streaming & frame overlay
│   ├── database/                     # MongoDB connection & User Auth
│   ├── detection/                    # FaceMesh & Landmark Logic
│   ├── features/                     # EAR, MAR, PERCLOS & Blink Detectors
│   ├── model/                        # Predictor logic & Temporal Buffer
│   └── utils/                        # Police finder, Logger & Helpers
│
├── frontend/                          # React + Vite Frontend
│   ├── src/                          # React Components, Pages & Hooks
│   ├── public/                       # Static assets
│   └── vite.config.js                # Build configuration
│
├── config/                            # Global YAML Settings
│   ├── alert_config.yaml             # Thresholds for alerts
│   ├── camera_config.yaml            # Camera resolution & index
│   └── model_config.yaml             # EAR/MAR/PERCLOS thresholds
│
├── tests/                             # Comprehensive Audit Suite
│   ├── test_quality_audit.py         # 100% pass-rate quality tests
│   ├── test_backend_api.py           # FastAPI endpoint validation
│   └── test_selenium_e2e.py          # Selenium browser tests
│
├── training/                          # ML Research & Development
│   ├── train_cnn.py                  # CNN model training script
│   ├── train_lstm.py                 # LSTM sequence training
│   └── fine_tune_huggingface.py      # ViT fine-tuning utilities
│
├── models/                            # Pre-trained H5 & PT models
├── web/                               # FastAPI Web Server deployment
├── main.py                            # Main Production Application
├── train_model.py                     # Entry point for training
├── requirements.txt                   # Exhaustive dependency list
└── README.md                         # Project Documentation
```

---

## 📦 Requirements & Dependencies

### System Requirements

| Requirement | Minimum | Recommended |
|-------------|---------|-------------|
| **Python** | 3.10 | 3.12+ |
| **Node.js** | 18.x | 20.x+ |
| **RAM** | 4 GB | 8 GB |
| **GPU** | Not Required | Integrated GPU |

### Python Dependencies (Backend)
- **FastAPI**: 0.109.2 (Web Framework)
- **OpenCV**: 4.9.0 (Image Processing)
- **MediaPipe**: 0.10.18 (Facial Landmarks)
- **TensorFlow**: 2.16.1 (Fallback Model)
- **PyMongo**: 4.9.2 (Database Integration)
- **Pyttsx3**: Voice Alert Synthesis
- **python-dotenv**: Environment Management

### Node.js Dependencies (Frontend)
- **React**: 19.2.4
- **Vite**: 6.4.1
- **Tailwind CSS**: 4.1.18
- **Framer Motion**: Animations
- **Recharts**: Data Visualization

---

## 🛠️ Installation & Setup

### 1. Clone Repository
```bash
git clone https://github.com/btech-projects-org/RealTime_driver_drowsiness_detection.git
cd RealTime_driver_drowsiness_detection
```

### 2. Backend Setup
```bash
python -m venv venv
.\venv\Scripts\activate
pip install -r requirements.txt
```

### 3. Frontend Setup
```bash
cd frontend
npm install
```

---

## 🔌 API Documentation

### 1. Monitoring Control
- **Start**: `GET /start-monitoring` — Starts camera and detection.
- **Stop**: `GET /stop-monitoring` — Releases camera.
- **Reset**: `GET /reset` — Clears current session stats and history.

### 2. Live Data Feed
- **Stats**: `GET /stats` — Returns latest blink rate, yawn count, and fatigue score.
- **Video**: `GET /video_feed` — Returns MJPEG stream of processed frames.
- **History**: `GET /api/history` — Returns array of chronologically logged events.

### 3. User Authentication
- **Signup**: `POST /api/signup` — Register new user with name/email/password.
- **Login**: `POST /api/login` — Authenticate and receive session token.

---

## 🔐 Security & Privacy

- **Data Encryption**: Passwords are never stored in plain text. Passwords are securely hashed using **salted hashing** before storage.
- **Session Protection**: Deterministic session tokens are generated for authenticated routes.
- **CORS Protection**: Access is restricted to trusted local development origins (localhost/127.0.0.1).
- **Environment Management**: Secrets and API tokens (Telegram, HF) are isolated in `.env` and excluded from version control.

---

## 🗄️ Database Schema & ACID Compliance

### Schema Design

#### 1. Users Collection (`users`)
- **Fields**: `email` (Unique PK), `password` (Hashed), `name`, `role`, `created_at`.
- **Constraint**: MongoDB unique index on Email ensuring no duplicates.

#### 2. History & Stats
- **Fields**: `timestamp`, `status` (DROWSY/ALERT), `fatigue_score`, `blink_count`, `yawn_count`, `perclos`.
- **Persistence**: Sessions are automatically exported to `session_report.csv` upon server shutdown.

---

## 📊 Model Information

### Detection Pipeline
1. **Behavioral Heuristics**: Primary detection via EAR (Eye Aspect Ratio) and MAR (Mouth Aspect Ratio).
2. **Two-Stage Pipeline**: Uses a 60-frame temporal buffer to analyze blink patterns over time.
3. **ML Fallback (Optional)**: Can be enabled via `ENABLE_CNN_LSTM_FALLBACK` to use the trained `drowsiness_model.h5`.

---

## 🐛 Troubleshooting

### "You must activate the virtual environment"
The system strictly enforces running inside a `venv`. Run `.\venv\Scripts\activate` before starting `main.py`.

### "No frame received from camera"
Ensure no other application (Discord, Zoom) is using your webcam. You can change the `device_index` in `config/camera_config.yaml`.

---

## 📄 License

MIT License

---

**Built with ❤️ for road safety.**
