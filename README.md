# Real-Time Driver Drowsiness Detection System 🚗💤

**An advanced, deterministic AI system for real-time monitoring of driver fatigue using computer vision and behavioral heuristics.**

![Status](https://img.shields.io/badge/Status-Production%20Ready-brightgreen)
![Python](https://img.shields.io/badge/Python-3.12+-blue)
![React](https://img.shields.io/badge/React-18+-blue)
![FastAPI](https://img.shields.io/badge/FastAPI-Latest-009688)
![MediaPipe](https://img.shields.io/badge/MediaPipe-Latest-blue)
![License](https://img.shields.io/badge/License-MIT-green)

---

## 📋 Table of Contents

- [Quick Start](#quick-start)
- [Features](#features)
- [Project Structure](#project-structure)
- [Requirements & Dependencies](#requirements--dependencies)
- [Installation & Setup](#installation--setup)
- [Running the Project](#running-the-project)
- [Core Detection Logic](#core-detection-logic)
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
- **API**: http://localhost:8000 (FastAPI Swagger Docs at `/docs`)

---

## ✨ Features

- ✅ **Real-Time Landmark Detection** — Precise eye and mouth tracking using MediaPipe.
- ✅ **Deterministic Heuristics** — Advanced algorithms for EAR (Eye Aspect Ratio), MAR (Mouth Aspect Ratio), PERCLOS, and Blink Rate.
- ✅ **Yawn & Fatigue Detection** — Specialized logic to distinguish between talking and yawning.
- ✅ **Live Monitoring Dashboard** — Real-time visual feedback and state management.
- ✅ **Multi-Channel Alerts** — Instant feedback via Voice synthesis, UI notifications, and Telegram integration.
- ✅ **Session History** — Detailed logging of drowsiness incidents and statistics.
- ✅ **Responsive Design** — Modern, dark-themed UI built with React and Tailwind CSS.

---

## 📁 Project Structure

```
RealTime_driver_drowsiness_detection/
│
├── src/                               # Backend Source Code
│   ├── alerts/                       # Alert Management (Voice, Telegram)
│   ├── detection/                    # Core Vision Logic
│   ├── features/                     # Feature Extraction (EAR, MAR, etc.)
│   ├── utils/                        # Helpers & Config Loaders
│   └── ...
│
├── frontend/                          # React + Vite Frontend
│   ├── src/                          # JSX Components & Hooks
│   ├── public/                       # Static Assets
│   └── ...
│
├── config/                            # YAML Configuration Files
├── models/                            # External Model Configs
├── tests/                             # Quality Audit & Unit Tests
├── main.py                            # FastAPI Application Entry
├── requirements.txt                   # Python Dependencies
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
| **Camera** | 720p WebCam | 1080p WebCam |

### Core Technologies
- **Backend**: FastAPI, OpenCV, MediaPipe, NumPy, PyYAML.
- **Frontend**: React 18, Vite, Tailwind CSS, Recharts, Framer Motion.
- **Database**: MongoDB (Optional for history persistence).

---

## 🛠️ Installation & Setup

### 1. Clone Repository
```bash
git clone https://github.com/btech-projects-org/RealTime_driver_drowsiness_detection.git
cd RealTime_driver_drowsiness_detection
```

### 2. Environment Configuration
Create a `.env` file in the root directory:
```env
TELEGRAM_BOT_TOKEN=your_token_here
TELEGRAM_CHAT_ID=your_id_here
MONGODB_URI=your_mongodb_uri
```

---

## 🔍 Core Detection Logic

The system utilizes a 100% deterministic heuristic pipeline:
1. **EAR (Eye Aspect Ratio)**: Calculates eye closure state to detect blinks and micro-sleeps.
2. **PERCLOS**: Measures the percentage of time eyes are closed over a sliding window.
3. **MAR (Mouth Aspect Ratio)**: Detects yawning while filtering out talking activity.
4. **Head Pose**: Monitors pitch and yaw to detect if the driver is nodding off or looking away.

---

## 📄 License

MIT License

---

**Built with ❤️ for road safety.**
