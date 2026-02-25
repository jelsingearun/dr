from pathlib import Path
from src.utils.logger import get_logger

logger = get_logger()

class ModelLoader:
    def __init__(self, models_dir: Path, filename: str):
        self.model = None
        self.path = models_dir / filename
        self._try_load()

    def _try_load(self):
        try:
            import os
            # Check if fallback is enabled via .env (default to True if not set, or specific logic)
            # Using string comparison for environment variable
            enable_fallback = os.getenv("ENABLE_CNN_LSTM_FALLBACK", "true").lower() == "true"
            
            if not enable_fallback:
                logger.info("CNN-LSTM fallback is disabled in configuration.")
                self.model = None
                return

            import tensorflow as tf
            # Allow overriding model path via .env
            env_model_path = os.getenv("CNN_LSTM_MODEL_PATH")
            if env_model_path:
                # If path is absolute, use it; otherwise treat relative to cwd (or handled by caller)
                # But here we stick to the provided logic if path is just a filename override?
                # The original code takes models_dir / filename. 
                # Let's see if we can just use the provided path if it exists.
                custom_path = Path(env_model_path)
                if custom_path.exists():
                     self.path = custom_path
                else:
                     # Fallback to default logic if custom path doesn't exist but let's log it
                     logger.warning(f"Custom model path {env_model_path} not found. Using default: {self.path}")

            if self.path.exists():
                self.model = tf.keras.models.load_model(str(self.path))
                logger.info(f"Model loaded successfully from {self.path}")
            else:
                logger.info(f"Model file not found at {self.path}; using heuristic fallback")
        except Exception as e:
            logger.info(f"Model load failed; using heuristic fallback: {e}")

    def predict(self, seq):
        if self.model is None:
            return None
        import numpy as np
        x = np.array([seq], dtype=float)
        try:
            y = self.model.predict(x, verbose=0)
            return y
        except Exception:
            return None
