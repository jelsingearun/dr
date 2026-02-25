"""
Module to load and use Hugging Face pretrained models for inference.
Seamlessly integrates with the main drowsiness detection system.
"""

import torch
import os
from pathlib import Path
from transformers import AutoImageProcessor, AutoModelForImageClassification
import cv2
import numpy as np
from PIL import Image
from src.utils.credentials import setup_hf_credentials, get_hf_token
from src.utils.logger import get_logger

logger = get_logger()

# Setup Hugging Face credentials from .env
setup_hf_credentials()

class HFModelInference:
    """Wrapper for Hugging Face drowsiness detection models."""

    def __init__(self, model_name_or_path, device="cpu"):
        """
        Load a pretrained or fine-tuned HF model.

        Args:
            model_name_or_path: HF model ID or local path
            device: 'cpu' or 'cuda'
        """
        self.device = device
        self.model_name = model_name_or_path
        self.processor = None
        self.model = None
        self._load_model()

    def _load_model(self):
        """Load model and processor from HF or local path."""
        try:
            hf_token = get_hf_token()
            if not hf_token:
                logger.warning(
                    "HF_TOKEN not set. Using public models only. "
                    "For private models, set HF_TOKEN in .env"
                )

            logger.info(f"Loading Hugging Face model: {self.model_name}")
            self.processor = AutoImageProcessor.from_pretrained(self.model_name)
            self.model = AutoModelForImageClassification.from_pretrained(
                self.model_name, num_labels=2
            )
            self.model.to(self.device)
            self.model.eval()
            logger.info(f"✓ Model loaded on {self.device}")
        except Exception as e:
            logger.error(f"Failed to load model: {e}")
            logger.info("Ensure you have internet connection and valid HF_TOKEN in .env")

    def predict_frame(self, frame):
        """
        Predict drowsiness from a webcam frame.

        Args:
            frame: OpenCV frame (BGR)

        Returns:
            (label, confidence) where label is 0 (Alert) or 1 (Drowsy)
        """
        if self.model is None:
            return 0, 0.0

        try:
            # Convert BGR to RGB
            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            img = Image.fromarray(rgb)

            # Preprocess
            inputs = self.processor(img, return_tensors="pt").to(self.device)

            # Inference
            with torch.no_grad():
                outputs = self.model(**inputs)
                logits = outputs.logits
                probs = torch.softmax(logits, dim=-1)
                pred_class = torch.argmax(probs, dim=-1).item()
                confidence = float(probs[0, pred_class].cpu())

            return pred_class, confidence
        except Exception as e:
            print(f"Prediction error: {e}")
            return 0, 0.0

    def predict_face_crop(self, face_crop):
        """
        Predict on a cropped face image (extracted from detector).

        Args:
            face_crop: Cropped face as numpy array (BGR)

        Returns:
            (label, confidence)
        """
        if face_crop is None or face_crop.size == 0:
            return 0, 0.0
        return self.predict_frame(face_crop)


# Preloaded model instances (lazy load on demand)
_models_cache = {}


def get_hf_model(model_name="chbh7051/vit-driver-drowsiness-detection", device="cpu"):
    """
    Get or load a Hugging Face model (cached).

    Args:
        model_name: HF model ID
        device: 'cpu' or 'cuda'

    Returns:
        HFModelInference instance or None on error
    """
    key = (model_name, device)
    if key not in _models_cache:
        _models_cache[key] = HFModelInference(model_name, device=device)
    return _models_cache[key]


def clear_cache():
    """Clear cached models."""
    _models_cache.clear()
