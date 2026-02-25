import cv2
import time
import os
import hashlib
import secrets
from pathlib import Path
from fastapi import FastAPI, Response, Request, HTTPException
from fastapi.responses import StreamingResponse, FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, EmailStr
import asyncio
from contextlib import asynccontextmanager


def _generate_token(email: str) -> str:
    """Generate a deterministic session token (HMAC-style, not full JWT for simplicity)."""
    secret = os.getenv("SECRET_KEY", secrets.token_hex(32))
    raw = f"{email}:{secret}:{int(time.time() // 3600)}"
    return hashlib.sha256(raw.encode()).hexdigest()

# Define Pydantic models for request bodies
class LoginRequest(BaseModel):
    email: str
    password: str

    class Config:
        # Strip whitespace from email
        str_strip_whitespace = True

class SignupRequest(BaseModel):
    email: str
    password: str
    name: str = "User"

class LocationRequest(BaseModel):
    lat: float
    lng: float

def create_app(state):
    # Frontend directory path
    frontend_dir = Path(__file__).parent.parent / "frontend" / "dist"
    frontend_dir = frontend_dir.resolve()

    # Lifecycle manager (startup/shutdown)
    @asynccontextmanager
    async def lifespan(app: FastAPI):
        # Startup logic
        print("FastAPI app starting...")
        yield
        # Shutdown logic
        print("FastAPI app shutting down...")

    app = FastAPI(lifespan=lifespan)

    # Register Telegram sent callback — sets a flag in state.stats that /stats exposes
    def _on_telegram_sent(message: str):
        # Strip HTML tags for the popup message
        import re
        clean = re.sub(r'<[^>]+>', '', message)
        state.stats['telegram_alert_pending'] = True
        state.stats['telegram_alert_message'] = clean

    state.frame_handler.alert_manager._telegram.on_sent = _on_telegram_sent

    # CORS Configuration — restrict to known dev origins
    allowed_origins = [
        "http://localhost:3000",
        "http://localhost:5173",
        "http://127.0.0.1:3000",
        "http://127.0.0.1:5173",
    ]
    app.add_middleware(
        CORSMiddleware,
        allow_origins=allowed_origins,
        allow_credentials=True,
        allow_methods=["GET", "POST", "OPTIONS"],
        allow_headers=["Content-Type", "Authorization", "Accept"],
    )

    # Video streaming generator
    def gen_frames():
        while True:
            # Using state.frame_handler which is thread-safe
            frame = state.frame_handler.latest_frame()
            if frame is None:
                time.sleep(0.03)
                continue
            
            ret, buf = cv2.imencode('.jpg', frame)
            if not ret:
                time.sleep(0.01)
                continue
                
            jpg = buf.tobytes()
            yield (b"--frame\r\n"
                   b"Content-Type: image/jpeg\r\n\r\n" + jpg + b"\r\n")

    @app.get("/video_feed")
    async def video_feed():
        return StreamingResponse(gen_frames(), media_type="multipart/x-mixed-replace; boundary=frame")

    @app.get("/frame")
    async def single_frame():
        """Return a single JPEG frame for polling-based display"""
        frame = state.frame_handler.latest_frame()
        if frame is None:
            raise HTTPException(status_code=503, detail="No frame available")
        
        ret, buf = cv2.imencode('.jpg', frame, [cv2.IMWRITE_JPEG_QUALITY, 85])
        if not ret:
            raise HTTPException(status_code=500, detail="Failed to encode frame")
            
        return Response(content=buf.tobytes(), media_type="image/jpeg")

    @app.get("/reset")
    async def reset_stats():
        """Reset detection statistics and all detector internal state"""
        # Set flag — the detection loop will reset all detector instances atomically
        state.reset_flag = True
        return {"status": "reset"}

    @app.get("/start-monitoring")
    async def start_monitoring():
        """Enable detection/monitoring"""
        state.monitoring_enabled = True
        return {"monitoring": True}

    @app.get("/stop-monitoring")
    async def stop_monitoring():
        """Disable detection/monitoring"""
        state.monitoring_enabled = False
        return {"monitoring": False}

    @app.get("/stats")
    async def get_stats():
        """Return current detection statistics"""
        status = state.stats.get('status', 'ALERT')
        prob = state.stats.get('drowsiness_prob', 0.0)
        perclos_val = state.stats.get('perclos', 0)
        blink_count = state.stats.get('blink_count', 0)
        yawn_count = state.stats.get('yawn_count', 0)
        
        # Determine driver state based on status and probability
        driver_state = 'normal'
        if status == 'DROWSY':
            driver_state = 'drowsy'
        elif prob > 0.5:
            driver_state = 'fatigued'
        
        # Extract telegram popup info (one-shot: cleared after read)
        telegram_pending = state.stats.get('telegram_alert_pending', False)
        telegram_message = state.stats.get('telegram_alert_message', '')
        if telegram_pending:
            state.stats['telegram_alert_pending'] = False
            state.stats['telegram_alert_message'] = ''

        return {
            'status': status,
            'eyesClosed': perclos_val > 0.3,
            'eyeClosureDuration': perclos_val * 10,
            'blinkCountPerMin': blink_count,
            'yawnCount': yawn_count,
            'isYawning': state.stats.get('is_yawning', False),
            'drowsinessProb': float(prob),
            'faceDetected': state.stats.get('face_detected', False),
            'driverState': driver_state,
            'perclosValue': float(perclos_val),
            'fatigueScore': float(state.stats.get('fatigue_score', 0.0)),
            'location': state.stats.get('location'),
            'telegramAlert': {
                'sent': telegram_pending,
                'message': telegram_message
            }
        }

    @app.get("/api/history")
    async def get_history():
        """Return historical detection data"""
        return state.history

    @app.post("/api/location")
    async def update_location(data: LocationRequest):
        """Update driver's current location"""
        state.stats['location'] = {"lat": data.lat, "lng": data.lng}
        return {"status": "location updated"}

    @app.post("/api/login")
    async def login(data: LoginRequest):
        """Login endpoint using MongoDB"""
        # Basic input validation
        if not data.email.strip() or not data.password:
            return JSONResponse(status_code=401,
                                content={"success": False, "message": "Invalid credentials"})
        from src.database.db import db_instance
        success, user = db_instance.verify_user(data.email.strip().lower(), data.password)
        if success:
            token = _generate_token(data.email)
            return {
                "success": True,
                "user": {
                    "name": user.get("name", "User"),
                    "email": user["email"],
                    "role": user.get("role", "user")
                },
                "token": token
            }
        return JSONResponse(status_code=401, content={"success": False, "message": "Invalid credentials"})

    @app.post("/api/signup")
    async def signup(data: SignupRequest):
        """Signup endpoint using MongoDB"""
        # Basic input validation
        if not data.email.strip() or not data.password:
            return JSONResponse(status_code=400,
                                content={"success": False, "message": "Email and password are required"})
        if len(data.password) < 6:
            return JSONResponse(status_code=400,
                                content={"success": False, "message": "Password must be at least 6 characters"})
        from src.database.db import db_instance
        success, msg = db_instance.create_user(data.email.strip().lower(), data.password, data.name)
        if success:
            return {"success": True, "message": "Account created!"}
        return JSONResponse(status_code=400, content={"success": False, "message": msg})

    # Serve static files (React Bundle)
    # Must be last to avoid catching API routes
    # Serve static files (React Bundle)
    # 1. Mount assets folder explicitly
    assets_dir = frontend_dir / "assets"
    if assets_dir.exists():
        app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="assets")

    # 2. Serve index.html for root and any other unknown routes (SPA fallback)
    #    Use a catch-all route that ignores /api, /doc, /redoc, /openapi.json which are handled by FastAPI
    if (frontend_dir / "index.html").exists():
        @app.get("/{full_path:path}")
        async def serve_spa(full_path: str, request: Request):
            # If it's an API route that wasn't caught above, return 404 instead of index.html
            if full_path.startswith("api/") or full_path in ["stats", "video_feed", "frame", "reset", "start-monitoring", "stop-monitoring"]:
                raise HTTPException(status_code=404, detail="API route not found")
            return FileResponse(frontend_dir / "index.html")

    return app
