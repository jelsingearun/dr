# Project Tech Stack Summary (February 2026)

## Backend Tech Stack

- **Programming Language:** Python
- **Frameworks & Servers:**
  - FastAPI (REST API backend)
  - Uvicorn (ASGI server for FastAPI)
- **Core Libraries:**
  - OpenCV (cv2) — image and video processing
  - MediaPipe — face and eye landmark detection
  - NumPy — numerical operations
  - PyYAML — configuration file parsing
  - python-dotenv — environment variable management
  - Requests — HTTP requests
  - Pillow (PIL) — image handling
  - Pymongo — MongoDB database integration
  - python-multipart — file upload support
  - playsound — play alert sounds
  - pyttsx3 — text-to-speech for voice alerts
- **Other Concepts/Utilities:**
  - Heuristic-based drowsiness detection (EAR, blink, PERCLOS, yawn, head pose)
  - Temporal buffer for sequence feature storage
  - Logging and configuration helpers
  - Telegram alert integration (via requests)
  - Modular code structure (src/alerts, src/detection, src/features, src/model, src/utils, etc.)

## Frontend Tech Stack

- **Programming Language:** JavaScript (ES6+)
- **Frameworks & Build Tools:**
  - React (SPA framework)
  - Vite (development/build tool)
  - TailwindCSS (utility-first CSS framework)
- **Core Libraries:**
  - Axios — HTTP client for API calls
  - React Router DOM — client-side routing
  - Framer Motion — animations
  - Lucide React — icon set
  - Recharts — data visualization (charts/graphs)
- **Other Concepts/Utilities:**
  - Protected routes (authentication)
  - Live monitoring dashboard (fetches backend stats)
  - Session history and statistics visualization
  - Voice and Telegram alert UI
  - Responsive, modern UI with TailwindCSS
  - Component-based structure (Header, pages, etc.)

## Other Project Elements

- **Configuration:** YAML files for camera, model, alert, and Hugging Face settings
- **Scripts:** Python scripts for system verification, dataset preparation, and training (placeholders only, not used in production)
- **No Deep Learning Models:** No trained CNN/LSTM/Hugging Face models are present or used in detection logic.

---

This list covers every actual technology, library, and concept used in your project, based on the current workspace.
