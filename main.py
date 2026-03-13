import threading
import time

from pathlib import Path
import yaml
import sys
import subprocess
from importlib.metadata import distributions, version, PackageNotFoundError
import os
from dotenv import load_dotenv


def _ensure_project_venv_python():
    """Re-launch with project .venv interpreter when started from global Python."""
    current_exe = Path(sys.executable).resolve()
    project_root = Path(__file__).resolve().parent
    venv_python = project_root / ".venv" / "Scripts" / "python.exe"

    # Already running in this project's venv interpreter.
    if current_exe == venv_python.resolve() if venv_python.exists() else False:
        return

    in_venv = (getattr(sys, "base_prefix", None) != sys.prefix) or hasattr(sys, "real_prefix")
    if in_venv and ".venv" in str(current_exe).lower():
        return

    if venv_python.exists():
        print(f"[INFO] Switching to project virtual environment: {venv_python}")
        result = subprocess.run([str(venv_python), *sys.argv])
        sys.exit(result.returncode)


_ensure_project_venv_python()

# Load environment variables from .env file
# Load environment variables from .env file
load_dotenv()

# Force CPU for TensorFlow/MediaPipe to avoid DLL conflicts/Hands
os.environ["CUDA_VISIBLE_DEVICES"] = "-1"
os.environ["TF_ENABLE_ONEDNN_OPTS"] = "0"

from src.utils.logger import get_logger
from src.utils.constants import DEFAULTS
from src.camera.video_stream import VideoStream
from src.camera.frame_handler import FrameHandler
from src.detection.face_detector import FaceDetector
from src.detection.eye_detector import EyeModule
from src.detection.head_pose import HeadPoseEstimator
from src.detection.mouth_detector import MouthDetector
from src.features.ear_calculator import EARCalculator
from src.features.blink_detector import BlinkDetector
from src.features.perclos import PERCLOS
from src.features.yawn_detector import YawnDetector
from src.model.temporal_buffer import TemporalBuffer
from src.model.model_loader import ModelLoader
from src.model.predictor import Predictor
from src.alerts.alert_manager import AlertManager

logger = get_logger()


def check_virtual_environment():
    """Check if running in a virtual environment"""
    # Check for standard venv indicators
    in_venv = (getattr(sys, "base_prefix", None) != sys.prefix) or (hasattr(sys, "real_prefix"))
    
    # Also check if we are running from a .venv folder (common in VSCode)
    if not in_venv and ".venv" in sys.executable:
        in_venv = True
        
    if in_venv:
        logger.info(f"✅ Running in virtual environment: {sys.prefix}")
        return True
    else:
        logger.error(f"❌ Running in global environment: {sys.executable}")
        logger.error("⛔ You must activate the virtual environment to run this application.")
        return False


def verify_requirements():
    """Verify all required packages are installed"""
    logger.info("🔍 Verifying installed packages...")
    
    requirements_file = Path(__file__).parent / "requirements.txt"
    if not requirements_file.exists():
        logger.error("❌ requirements.txt not found!")
        return False
    
    with open(requirements_file, 'r', encoding='utf-8-sig') as f:
        requirements = [line.strip() for line in f if line.strip() and not line.startswith('#')]
    
    missing_packages = []
    installed_packages = {
        dist.metadata['Name'].lower().replace('_', '-'): dist.version 
        for dist in distributions() 
        if dist.metadata.get('Name')
    }
    
    for requirement in requirements:
        # Parse package name (handle version specifiers and extras like [email])
        package_name = requirement.split('[')[0].split('==')[0].split('>=')[0].split('<=')[0].split('<')[0].strip()
        package_key = package_name.lower().replace('_', '-')
        
        if package_key not in installed_packages:
            missing_packages.append(requirement)
            logger.error(f"❌ Missing package: {requirement}")
        else:
            logger.info(f"✅ {package_name} ({installed_packages[package_key]})")
    
    if missing_packages:
        logger.error(f"\n❌ {len(missing_packages)} package(s) missing!")
        logger.info("\n💡 Install missing packages with:")
        logger.info(f"   pip install {' '.join(missing_packages)}")
        logger.info("   OR: pip install -r requirements.txt")
        return False
    
    logger.info(f"✅ All {len(requirements)} required packages are installed!")
    return True


def verify_configurations():
    """Verify all configuration files exist and are valid"""
    logger.info("🔍 Verifying configuration files...")
    
    config_dir = Path(__file__).parent / "config"
    required_configs = ["camera_config.yaml", "model_config.yaml", "alert_config.yaml"]
    
    for config_file in required_configs:
        config_path = config_dir / config_file
        if not config_path.exists():
            logger.error(f"❌ Missing config file: {config_file}")
            return False
        
        try:
            with open(config_path, 'r') as f:
                yaml.safe_load(f)
            logger.info(f"✅ {config_file} is valid")
        except Exception as e:
            logger.error(f"❌ Invalid YAML in {config_file}: {e}")
            return False
    
    logger.info("✅ All configuration files are valid!")
    return True


def verify_project_structure():
    """Verify essential project directories and files exist"""
    logger.info("🔍 Verifying project structure...")
    
    base_path = Path(__file__).parent
    required_dirs = ["src", "config", "web", "models", "data"]
    required_files = ["requirements.txt"]
    
    all_valid = True
    
    for dir_name in required_dirs:
        dir_path = base_path / dir_name
        if dir_path.exists():
            logger.info(f"✅ Directory: {dir_name}/")
        else:
            logger.error(f"❌ Missing directory: {dir_name}/")
            all_valid = False
    
    for file_name in required_files:
        file_path = base_path / file_name
        if file_path.exists():
            logger.info(f"✅ File: {file_name}")
        else:
            logger.error(f"❌ Missing file: {file_name}")
            all_valid = False
    
    if all_valid:
        logger.info("✅ Project structure is complete!")
    return all_valid


def run_system_checks():
    """Run all system verification checks"""
    logger.info("=" * 60)
    logger.info("🔧 SYSTEM VERIFICATION STARTED")
    logger.info("=" * 60)
    
    checks = [
        ("Virtual Environment", check_virtual_environment),
        ("Project Structure", verify_project_structure),
        ("Configuration Files", verify_configurations),
        ("Required Packages", verify_requirements),
    ]
    
    failed_checks = []
    
    for check_name, check_func in checks:
        logger.info(f"\n{'─' * 60}")
        logger.info(f"Running: {check_name}")
        logger.info('─' * 60)
        
        if not check_func():
            failed_checks.append(check_name)
    
    logger.info("\n" + "=" * 60)
    if failed_checks:
        logger.error(f"⚠️ VERIFICATION FAILED - {len(failed_checks)} check(s) failed:")
        for check in failed_checks:
            logger.error(f"   • {check}")
        
        # Strictly enforce Virtual Environment check
        if "Virtual Environment" in failed_checks:
             logger.error("\n⛔ CRITICAL: Virtual Environment check failed. Exiting...")
             return False

        logger.info("=" * 60)
        logger.info("\n💡 Some checks failed, but proceeding (except for critical venv check)...")
        return True 
    else:
        logger.info("✅ ALL VERIFICATION CHECKS PASSED!")
        logger.info("=" * 60)
        return True

class AppState:
    def __init__(self):
        self.frame_handler = FrameHandler()
        self.monitoring_enabled = False  # Only update stats when user clicks "Start Detection"
        self.reset_flag = False           # Set by /reset; detection loop clears after resetting detectors
        self.stats = {
            "status": "ALERT",
            "blink_count": 0,
            "yawn_count": 0,
            "perclos": 0.0,
            "drowsiness_prob": 0.0,
            "face_detected": False,
            "is_yawning": False,
            "updated_at": time.time(),
            "mar": 0.0,
        }
        self.history = []  # Store historical stats for dashboard
        self.blink_timestamps = []  # To calculate rolling BPM
        self.police_alert_logs = []  # Store recent police WhatsApp alert events


def load_configs():
    base = Path(__file__).parent / "config"
    with open(base / "camera_config.yaml", "r") as f:
        camera_cfg = yaml.safe_load(f)
    with open(base / "model_config.yaml", "r") as f:
        model_cfg = yaml.safe_load(f)
    with open(base / "alert_config.yaml", "r") as f:
        alert_cfg = yaml.safe_load(f)
    return camera_cfg, model_cfg, alert_cfg


def detection_loop(state: AppState, camera: VideoStream, cfg: dict):
    """Main detection loop with heuristic approach (EAR/PERCLOS/head pose/yawning)"""
    try:
        face_detector = FaceDetector()
        eye_module = EyeModule()
        head_pose = HeadPoseEstimator()
        ear_calc = EARCalculator()
        blink = BlinkDetector(
            threshold=cfg["ear_threshold"],
            min_frames=cfg["blink_min_frames"],
            min_open_frames=cfg.get("blink_min_open_frames", 2),
            cooldown_frames=cfg.get("blink_cooldown_frames", 5),
        )
        perclos = PERCLOS(window_sec=cfg["perclos_window_sec"], threshold=cfg["perclos_threshold"])
        buffer = TemporalBuffer(maxlen=cfg["buffer_size"])
        model = ModelLoader(models_dir=Path("models"), filename="drowsiness_model.h5")
        predictor = Predictor(model=model, cfg=cfg)
        
        # Initialize yawn detection with STRICT parameters and rate limiting
        mouth_detector = MouthDetector()
        yawn_detector = YawnDetector(
            mar_threshold=cfg.get("mar_threshold", 0.80),
            consec_frames=cfg.get("yawn_consec_frames", 8),
            min_mouth_width=cfg.get("min_mouth_width", 25),
            max_yawns_per_minute=cfg.get("max_yawns_per_minute", 6),
            min_inner_gap_px=cfg.get("min_inner_gap_px", 15),
            max_mar_variance=cfg.get("max_mar_variance", 0.035),
            hold_ratio=cfg.get("hold_ratio", 0.80),
            max_width_change_ratio=cfg.get("max_width_change_ratio", 0.70),
            max_drop_frames=cfg.get("yawn_max_drop_frames", 3),
        )

        logger.info("🔍 Detection loop started (heuristic mode)")
        state.stats["model_mode"] = "heuristic"
        
        frame_count = 0
        last_log = 0
        debug_log_interval = 50
        smoothed_ear = None
        missing_face_streak = 0

        while True:
            # --- Reset Handler: clears all detector state when user presses Reset ---
            if state.reset_flag:
                blink.blink_count = 0
                blink.frame_counter = 0
                perclos.reset() if hasattr(perclos, 'reset') else None
                yawn_detector.reset()
                buffer.__init__(maxlen=cfg["buffer_size"]) if hasattr(buffer, '__init__') else None
                smoothed_ear = None
                state.stats.update({
                    "status": "ALERT", "blink_count": 0, "yawn_count": 0,
                    "perclos": 0.0, "drowsiness_prob": 0.0, "fatigue_score": 0.0,
                    "is_yawning": False, "microsleep_frames": 0,
                    "blink_bpm": 0, "last_blink_count": 0,
                })
                state.history.clear()
                state.blink_timestamps.clear()
                from src.database.db import db_instance
                db_instance.clear_history()
                state.reset_flag = False
                logger.info("🔄 Session reset: all detector states and DB history cleared")

            # --- Camera Control Logic ---
            if state.monitoring_enabled:
                if not camera.is_opened():
                    logger.info("Attempting to start camera...")
                    if not camera.start():
                        logger.error("Failed to start camera")
                        state.monitoring_enabled = False
                        time.sleep(1.0)
                        continue
            else:
                if camera.is_opened():
                    logger.info("Stopping camera (monitoring disabled)")
                    try:
                        camera.release()
                    except Exception as e:
                        logger.error(f"Error releasing camera: {e}")
                    state.frame_handler.set_latest_frame(None) # Clear frame to stop feed
                # Sleep to avoid busy loop when idle
                time.sleep(0.5)
                continue

            frame = camera.read()
            if frame is None:
                if frame_count % debug_log_interval == 0:
                    logger.warning(f"[DEBUG] Frame {frame_count}: No frame received from camera. Check camera connection and device index.")
                time.sleep(0.01)
                continue

            if frame_count % debug_log_interval == 0:
                mean_brightness = frame.mean() if hasattr(frame, 'mean') else 'N/A'
                logger.info(f"[DEBUG] Frame {frame_count}: Frame shape: {frame.shape}, Mean brightness: {mean_brightness}")

            frame_count += 1
            
            landmarks = face_detector.detect(frame)
            if not landmarks:
                missing_face_streak += 1
                state.stats["face_detected"] = False
                # After brief face-loss, clear temporal state to avoid stale carry-over
                # causing false DROWSY predictions when tracking returns.
                if missing_face_streak >= 3:
                    smoothed_ear = None
                    perclos.reset()
                    if hasattr(blink, "invalidate_frame"):
                        blink.invalidate_frame()
                    yawn_detector.reset_transient_state()
                    predictor.reset_transient_state()
                    if hasattr(buffer, "buf"):
                        buffer.buf.clear()
                    state.stats["status"] = "ALERT"
                    state.stats["drowsiness_prob"] = 0.0
                    state.stats["perclos"] = 0.0
                    state.stats["is_yawning"] = False
                    state.stats["microsleep_frames"] = 0
                    state.stats["mar"] = 0.0
                annotated = state.frame_handler.overlay(frame, state.stats)
                state.frame_handler.set_latest_frame(annotated)
                if frame_count - last_log > 100:
                    logger.warning(f"⚠ No face detected for 100+ frames (Frame {frame_count}). Try adjusting lighting, camera angle, or device index.")
                    logger.info(f"[DEBUG] Last frame shape: {frame.shape}, Mean brightness: {mean_brightness}")
                    last_log = frame_count
                continue

            missing_face_streak = 0
            state.stats["face_detected"] = True
            if frame_count % debug_log_interval == 0:
                logger.info(f"[DEBUG] Face detected at frame {frame_count}. Landmarks count: {len(landmarks)}")

            # Only update detection features if monitoring is enabled
            if state.monitoring_enabled:
                ear_l, ear_r, eye_centers = eye_module.compute_ears(frame, landmarks, ear_calc)
                ear_threshold = float(cfg["ear_threshold"])
                eyes_valid = len(eye_centers) == 2 and ear_l > 0.0 and ear_r > 0.0
                if eyes_valid:
                    raw_ear = (ear_l + ear_r) / 2.0
                    alpha = float(cfg.get("ear_smoothing_alpha", 0.35))
                    if smoothed_ear is None:
                        smoothed_ear = raw_ear
                    else:
                        smoothed_ear = (alpha * raw_ear) + ((1.0 - alpha) * smoothed_ear)

                    # Require both eyes to be below threshold (with margin) and not too asymmetric.
                    ear_margin = float(cfg.get("ear_close_margin", 0.01))
                    asym_max = float(cfg.get("eye_symmetry_max_diff", 0.08))
                    both_closed = ear_l < (ear_threshold - ear_margin) and ear_r < (ear_threshold - ear_margin)
                    symmetric = abs(ear_l - ear_r) <= asym_max
                    closed = both_closed and symmetric and smoothed_ear < ear_threshold
                    ear = smoothed_ear
                else:
                    closed = False
                    ear = smoothed_ear if smoothed_ear is not None else 0.0

                blink.update(closed, valid=eyes_valid)
                state.stats["blink_count"] = blink.blink_count

                perclos.update(closed)
                state.stats["perclos"] = perclos.value()

                # --- FEATURE 3: Micro-Sleep Detection ---
                # Use smoothed_ear directly instead of the strict `closed` flag.
                # The strict flag resets on any noisy raw EAR frame (symmetry/margin).
                # Once smoothed_ear drops below threshold it stays low for the full
                # duration of genuine eye closure, giving a reliable sustained counter.
                microsleep_closed = (smoothed_ear is not None and smoothed_ear < ear_threshold)
                if microsleep_closed:
                    state.stats["microsleep_frames"] = state.stats.get("microsleep_frames", 0) + 1
                else:
                    state.stats["microsleep_frames"] = 0

                pitch_deg = head_pose.pitch(frame, landmarks)
                
                # Detect yawning
                mouth_points = mouth_detector.get_mouth_points(landmarks)
                is_yawning, yawn_count, mar = yawn_detector.detect_yawn(mouth_points, frame_count)
                state.stats["is_yawning"] = is_yawning
                state.stats["yawn_count"] = yawn_count
                state.stats["mar"] = float(mar)

                # --- NEW: Rolling Blink Rate (BPM) ---
                if blink.blink_count > state.stats.get("last_blink_count", 0):
                    state.blink_timestamps.append(time.time())
                state.stats["last_blink_count"] = blink.blink_count
                
                # Cleanup timestamps older than 60s
                now = time.time()
                state.blink_timestamps = [t for t in state.blink_timestamps if now - t < 60]
                blink_bpm = len(state.blink_timestamps)
                state.stats["blink_bpm"] = blink_bpm

                buffer.add([ear, pitch_deg, float(closed)])
                
                # --- TWO-STAGE PIPELINE CALL ---
                status, prob = predictor.predict(
                    buffer, 
                    perclos.value(),
                    is_yawning=is_yawning,
                    blink_bpm=blink_bpm,
                    head_pitch_deg=pitch_deg
                )

                # Strict rule enforcement requested by user:
                # 1) Detect only if eyes are closed continuously for >= 4 seconds.
                # 2) Detect only if mouth is fully open continuously for >= 3 seconds.
                # All other heuristic/model outcomes are ignored.
                microsleep_limit = int(cfg.get("microsleep_drowsy_frames", 120))
                strict_eye_drowsy = state.stats.get("microsleep_frames", 0) >= microsleep_limit
                strict_yawn_drowsy = bool(is_yawning)

                if strict_eye_drowsy:
                    status = "DROWSY"
                    prob = max(float(prob), float(cfg.get("microsleep_prob", 0.95)))
                elif strict_yawn_drowsy:
                    status = "DROWSY"
                    prob = max(float(prob), float(cfg.get("yawn_drowsy_prob", 0.85)))
                else:
                    status = "ALERT"
                    prob = 0.0
                
                state.stats["status"] = status
                state.stats["drowsiness_prob"] = float(prob)

                # --- FEATURE 1: Continuous Fatigue Score (0-100) ---
                # Weights: PERCLOS(40%) + Prob(30%) + Blink(20%) + Yawn(10%)
                
                # Normalize metrics
                score_perclos = min(state.stats["perclos"] / 0.4, 1.0) * 100  # 40% PERCLOS is 100% fatigue
                score_prob = prob * 100
                score_blink = min(state.stats.get("blink_bpm", 0) / 30.0, 1.0) * 100 # use rolling BPM, not cumulative count
                score_yawn = 100 if state.stats["is_yawning"] else 0
                
                fatigue_score = (
                    0.40 * score_perclos +
                    0.30 * score_prob +
                    0.20 * score_blink +
                    0.10 * score_yawn
                )
                state.stats["fatigue_score"] = min(max(fatigue_score, 0), 100)
                
                # Log stats every 150 frames (~5 seconds at 30fps)
                if frame_count - last_log > 150:
                    logger.info(
                        f"📊 Face={state.stats['face_detected']} | Blinks={state.stats['blink_count']} ({state.stats.get('blink_bpm', 0)}/min) | "
                        f"Yawns={state.stats['yawn_count']} | IsYawning={state.stats['is_yawning']} | MAR={mar:.3f} | "
                        f"PERCLOS={state.stats['perclos']:.3f} | Status={status} | Prob={prob:.3f}"
                    )
                    
                    # Add to history (enriched with all fields for CSV export)
                    try:
                        snapshot = {
                            "timestamp": time.time(),
                            "status": status,
                            "face_detected": state.stats["face_detected"],
                            "drowsiness_prob": float(prob),
                            "perclos": float(state.stats["perclos"]),
                            "ear": round(ear, 4),
                            "blink_count": state.stats["blink_count"],
                            "blink_bpm": state.stats.get("blink_bpm", 0),
                            "yawn_count": state.stats["yawn_count"],
                            "is_yawning": state.stats["is_yawning"],
                            "fatigue_score": round(state.stats.get("fatigue_score", 0.0), 2),
                            "head_pitch_deg": round(pitch_deg, 2),
                        }
                        state.history.append(snapshot)
                        
                        # Persist to MongoDB
                        from src.database.db import db_instance
                        db_instance.save_history(snapshot.copy())
                        
                        # Limit history to look back period (e.g. last 1 hour ~ 720 snapshots)
                        if len(state.history) > 720:
                            state.history.pop(0)
                    except Exception as e:
                        logger.error(f"Error updating history: {e}")
                        
                    last_log = frame_count
            else:
                # If monitoring disabled, keep face detected but don't update detection stats
                eye_centers = None
                state.stats["blink_count"] = 0
                state.stats["blink_bpm"] = 0
                state.stats["perclos"] = 0.0
                state.stats["drowsiness_prob"] = 0.0
                state.stats["status"] = "ALERT"
                state.stats["fatigue_score"] = 0.0
                state.stats["is_yawning"] = False
                state.stats["yawn_count"] = 0
                state.stats["microsleep_frames"] = 0
                state.stats["mar"] = 0.0

            state.stats["updated_at"] = time.time()

            annotated = state.frame_handler.overlay(frame, state.stats, eye_centers=eye_centers)
            state.frame_handler.set_latest_frame(annotated)

            state.frame_handler.alert_manager.update(
                state.stats["status"], 
                state.stats.get("fatigue_score", 0),
                location=state.stats.get("location")
            )
    except Exception as e:
        logger.error(f"Detection loop error: {e}")
        import traceback
        traceback.print_exc()



import datetime

def main():
    startup_times = {}
    t0 = time.time()
    # Run system verification checks first
    if not run_system_checks():
        logger.error("\n⛔ Application startup aborted due to failed verification checks.")
        logger.info("Please resolve the issues above and try again.\n")
        sys.exit(1)
    startup_times['system_checks'] = time.time() - t0

    logger.info(f"\n🚀 DriverGuard AI Backend Starting... [{datetime.datetime.now()}]")
    logger.info("=" * 60)

    t1 = time.time()
    camera_cfg, model_cfg, alert_cfg = load_configs()
    startup_times['load_configs'] = time.time() - t1
    logger.info(f"✅ Configs loaded [{startup_times['load_configs']:.2f}s]")

    # Initialize Database (timed)
    t2 = time.time()
    from src.database.db import db_instance
    db_connected = db_instance.connect()
    startup_times['db_connect'] = time.time() - t2
    if not db_connected:
        logger.warning("⚠️ Running without Database connection. Login/Signup will fail.")
    logger.info(f"✅ Database connection attempted [{startup_times['db_connect']:.2f}s]")

    # Parse arguments
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--mock-camera", type=str, help="Path to static image for mock camera", default=None)
    args = parser.parse_known_args()[0]

    # Initialize camera (timed)
    t3 = time.time()
    camera = VideoStream(
        device_index=camera_cfg.get("device_index", 0),
        width=camera_cfg.get("width", DEFAULTS["width"]),
        height=camera_cfg.get("height", DEFAULTS["height"]),
        fps=camera_cfg.get("fps", DEFAULTS["fps"]),
        mock_file=args.mock_camera
    )
    startup_times['camera_init'] = time.time() - t3
    logger.info(f"📷 Camera object created (waiting for monitoring to start) [{startup_times['camera_init']:.2f}s]")

    t4 = time.time()
    # Create application state
    app_state = AppState()
    app_state.frame_handler.init_alerts(alert_cfg)
    startup_times['app_state'] = time.time() - t4

    # Define HOST and PORT for the web server
    HOST = "0.0.0.0"
    PORT = 5000

    # Initialize and run Web Server (FastAPI)
    logger.info(f"🌐 Web server running at http://{HOST}:{PORT}")
    
    # Import factory here to avoid circular imports
    from web.fastapi_app import create_app
    app = create_app(app_state)
    
    import uvicorn
    # Run Uvicorn server directly
    # Note: We run it in a separate thread if we want to keep the main thread for something else,
    # but Uvicorn is best run as the main entry point. 
    # However, since we have other threads (detection), we can run uvicorn here.
    # standard uvicorn.run blocks, so we might need to wrap it or just let it block the main thread
    # while other threads run in background.
    
    # Starting detection thread before the web server blocks
    detection_thread = threading.Thread(target=detection_loop, args=(app_state, camera, model_cfg), daemon=True)
    detection_thread.start()
    logger.info(f"🧵 Detection thread started [{time.time() - t0:.2f}s]")

    try:
        uvicorn.run(app, host=HOST, port=PORT, log_level="info")
    except KeyboardInterrupt:
        logger.info("⛔ Shutting down via KeyboardInterrupt...")
    finally:
        app_state.monitoring_enabled = False
        camera.release()
        logger.info("👋 Goodnight!")
        # --- FEATURE 4: Session Analytics ---
        if app_state.history: # Changed state to app_state
            logger.info("📊 Saving session report to session_report.csv...")
            try:
                import csv
                with open('session_report.csv', 'w', newline='') as f:
                    writer = csv.writer(f)
                    writer.writerow(["Timestamp", "Status", "Fatigue Score", "Blink Count", "Yawn Count", "PERCLOS"])
                    for h in app_state.history:
                        writer.writerow([
                            time.strftime('%H:%M:%S', time.localtime(h["timestamp"])),
                            h["status"],
                            f"{h.get('fatigue_score', 0):.2f}",
                            h["blink_count"],
                            h["yawn_count"],
                            f"{h['perclos']:.3f}"
                        ])
                logger.info("✅ Session report saved.")
            except Exception as e:
                logger.error(f"Failed to save report: {e}")


if __name__ == "__main__":
    main()
