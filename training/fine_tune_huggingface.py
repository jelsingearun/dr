"""
Fine-tune pretrained Hugging Face models for drowsiness detection.

Supported models:
- ViT (Vision Transformer)
- MobileViT v2 (lightweight)
- YOLOv11 (classification)

This script downloads models, trains on drowsiness datasets, and saves checkpoints.
"""

import os
from pathlib import Path
import numpy as np
import cv2
from PIL import Image
import torch
from torch.utils.data import Dataset, DataLoader
from transformers import (
    ViTImageProcessor,
    ViTForImageClassification,
    AutoImageProcessor,
    AutoModelForImageClassification,
    Trainer,
    TrainingArguments,
)
from datasets import Dataset as HFDataset
import json

# Model configurations
MODEL_CONFIGS = {
    "vit": {
        "pretrained": "chbh7051/vit-driver-drowsiness-detection",
        "description": "Vision Transformer fine-tuned for drowsiness",
    },
    "vit_alt": {
        "pretrained": "chbh7051/driver-drowsiness-detection",
        "description": "Alternative ViT fine-tuned model",
    },
    "mobilevit": {
        "pretrained": "mosesb/drowsiness-detection-mobileViT-v2",
        "description": "MobileViT v2 - lightweight model",
    },
    "yolo": {
        "pretrained": "mosesb/drowsiness-detection-yolo-cls",
        "description": "YOLOv11 classification model",
    },
}


class DrowsinessDataset(Dataset):
    """Load drowsiness dataset from local directory structure."""

    def __init__(self, data_dir, processor=None, img_size=224):
        self.data_dir = Path(data_dir)
        self.processor = processor
        self.img_size = img_size
        self.images = []
        self.labels = []

        # Expected structure: data_dir/Drowsy/*.jpg, data_dir/Alert/*.jpg
        drowsy_dir = self.data_dir / "Drowsy"
        alert_dir = self.data_dir / "Alert"

        if drowsy_dir.exists():
            for img_path in drowsy_dir.glob("*.jpg"):
                self.images.append(img_path)
                self.labels.append(1)  # Drowsy

        if alert_dir.exists():
            for img_path in alert_dir.glob("*.jpg"):
                self.images.append(img_path)
                self.labels.append(0)  # Alert

        print(f"Loaded {len(self.images)} images from {data_dir}")

    def __len__(self):
        return len(self.images)

    def __getitem__(self, idx):
        img_path = self.images[idx]
        label = self.labels[idx]

        try:
            img = Image.open(img_path).convert("RGB")
            img = img.resize((self.img_size, self.img_size))

            if self.processor:
                encoded = self.processor(img, return_tensors="pt")
                return {
                    "pixel_values": encoded["pixel_values"].squeeze(0),
                    "labels": torch.tensor(label),
                }
            else:
                return {"image": np.array(img), "label": label}
        except Exception as e:
            print(f"Error loading {img_path}: {e}")
            return None


def download_model(model_key):
    """Download pretrained model from Hugging Face."""
    config = MODEL_CONFIGS.get(model_key)
    if not config:
        raise ValueError(f"Unknown model: {model_key}")

    print(f"\nDownloading {model_key}: {config['description']}...")
    try:
        processor = AutoImageProcessor.from_pretrained(config["pretrained"])
        model = AutoModelForImageClassification.from_pretrained(
            config["pretrained"], num_labels=2
        )
        print(f"✓ Downloaded {model_key}")
        return processor, model
    except Exception as e:
        print(f"✗ Failed to download {model_key}: {e}")
        return None, None


def fine_tune_model(
    model_key, data_dir, output_dir="./models/fine_tuned", epochs=5, batch_size=8
):
    """Fine-tune a pretrained model on local drowsiness dataset."""
    print("=" * 60)
    print(f"Fine-tuning {model_key} on drowsiness dataset")
    print("=" * 60)

    # Download model
    processor, model = download_model(model_key)
    if model is None:
        return False

    # Load dataset
    print(f"\nLoading dataset from {data_dir}...")
    dataset = DrowsinessDataset(data_dir, processor=processor)
    if len(dataset) == 0:
        print(f"✗ No images found in {data_dir}")
        print("  Expected structure: data_dir/Drowsy/*.jpg and data_dir/Alert/*.jpg")
        return False

    # Split into train/val (80/20)
    indices = np.arange(len(dataset))
    np.random.shuffle(indices)
    split = int(0.8 * len(dataset))
    train_indices, val_indices = indices[:split], indices[split:]

    from torch.utils.data import Subset

    train_dataset = Subset(dataset, train_indices)
    val_dataset = Subset(dataset, val_indices)

    # Training arguments
    Path(output_dir).mkdir(parents=True, exist_ok=True)
    training_args = TrainingArguments(
        output_dir=output_dir,
        num_train_epochs=epochs,
        per_device_train_batch_size=batch_size,
        per_device_eval_batch_size=batch_size,
        save_steps=100,
        eval_steps=100,
        logging_steps=50,
        learning_rate=2e-5,
        save_total_limit=2,
        metric_for_best_model="accuracy",
        load_best_model_at_end=True,
    )

    # Trainer
    trainer = Trainer(
        model=model,
        args=training_args,
        train_dataset=train_dataset,
        eval_dataset=val_dataset,
    )

    # Train
    print("\nStarting training...")
    trainer.train()

    # Save
    model_save_path = Path(output_dir) / f"{model_key}_drowsiness_detection.pt"
    torch.save(model.state_dict(), model_save_path)
    print(f"✓ Model saved to {model_save_path}")

    # Save processor
    processor.save_pretrained(Path(output_dir) / f"{model_key}_processor")
    print(f"✓ Processor saved")

    return True


def main():
    print("Hugging Face Model Fine-Tuning for Drowsiness Detection")
    print("=" * 60)

    # Example: fine-tune ViT model
    data_dir = Path(__file__).parent.parent / "data" / "processed"

    print(f"\nAvailable pretrained models:")
    for key, config in MODEL_CONFIGS.items():
        print(f"  {key}: {config['description']}")

    # Fine-tune ViT (lightweight, good for this task)
    print("\nUsage: fine_tune_model('vit', 'path/to/data')")
    print("Example:")
    print(f"  fine_tune_model('vit', '{data_dir}')")

    # Uncomment to run fine-tuning
    # fine_tune_model('mobilevit', str(data_dir), epochs=3, batch_size=16)


if __name__ == "__main__":
    main()
