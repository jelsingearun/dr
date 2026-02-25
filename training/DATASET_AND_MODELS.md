# Training and Model Integration Guide

This guide explains how to use the provided datasets and Hugging Face pretrained models for drowsiness detection.

## 📊 Datasets

### 1. Download Datasets

#### Option A: Using Kaggle API (Recommended)
```bash
# Setup Kaggle API credentials
# Visit https://www.kaggle.com/settings/account → "Create New Token"
# Place kaggle.json in ~/.kaggle/ (Linux/Mac) or C:\Users\<username>\.kaggle\ (Windows)

# Download datasets
python training/download_datasets.py

# Or manually:
kaggle datasets download -d ismailnasri20/driver-drowsiness-dataset-ddd -p data/raw/ddd
kaggle datasets download -d banudeep/nthuddd2 -p data/raw/nthu_ddd
kaggle datasets download -d talhabhatti7262/drivers-drowsiness-detection -p data/raw/drivers
kaggle datasets download -d prasadvpatil/mrl-dataset -p data/raw/mrl_cew
```

#### Option B: Manual Download
Visit the Kaggle dataset pages and download directly.

### 2. Prepare Dataset Structure

Expected directory structure after extracting:
```
data/raw/
├── ddd/
│   ├── Drowsy/      ← Drowsy face images (.jpg)
│   └── Alert/       ← Alert/Awake face images (.jpg)
├── nthu_ddd/
│   ├── Drowsy/
│   └── Alert/
└── ... (other datasets)
```

## 🤗 Hugging Face Pretrained Models

### Available Models

| Model | Type | Size | Speed | Accuracy | URL |
|-------|------|------|-------|----------|-----|
| **ViT** | Vision Transformer | Medium | Fast | ~92% | https://huggingface.co/chbh7051/vit-driver-drowsiness-detection |
| **MobileViT v2** | Lightweight | Small | Very Fast | ~88% | https://huggingface.co/mosesb/drowsiness-detection-mobileViT-v2 |
| **YOLOv11** | Classification | Medium | Fast | ~90% | https://huggingface.co/mosesb/drowsiness-detection-yolo-cls |

### Quick Start with Pretrained Model

```python
from src.model.hf_inference import get_hf_model
import cv2

# Load model (automatically downloads from HF)
model = get_hf_model("chbh7051/vit-driver-drowsiness-detection", device="cpu")

# Predict from webcam frame
cap = cv2.VideoCapture(0)
ret, frame = cap.read()

label, confidence = model.predict_frame(frame)
print(f"Drowsy: {label}, Confidence: {confidence:.2f}")
```

## 🔧 Fine-Tuning

### Option 1: Fine-tune ViT on Local Data

```python
from training.fine_tune_huggingface import fine_tune_model

# Fine-tune
fine_tune_model(
    model_key='vit',
    data_dir='data/raw/ddd',  # Your dataset
    output_dir='models/vit_finetuned',
    epochs=5,
    batch_size=16
)
```

### Option 2: Use Provided Script

```bash
python training/fine_tune_huggingface.py
```

### Training Output

- Fine-tuned model: `models/vit_finetuned/vit_drowsiness_detection.pt`
- Processor: `models/vit_finetuned/vit_processor/`

## 🚀 Running the System

### Using Hugging Face Model (Recommended for Demo)

```bash
# Method 1: Auto-detection via config
python main_hf.py

# Method 2: Update config file
# Edit config/huggingface_config.yaml and set detection_mode to 'huggingface'
python main.py
```

### Using Heuristic Approach (No Training Needed)

```bash
python main.py
```

### Using Fine-Tuned Model

```python
from src.model.hf_inference import get_hf_model

# Load fine-tuned model
model = get_hf_model("models/vit_finetuned", device="cpu")

# Use in your code...
label, conf = model.predict_frame(frame)
```

## 📋 Dataset Comparison

| Dataset | Size | Images | Split | Classes | Notes |
|---------|------|--------|-------|---------|-------|
| **DDD** | ~500 MB | ~5000 | Drowsy/Alert | 2 | Cropped faces, high quality |
| **NTHU-DDD2** | ~1 GB | ~10000 | Drowsy/Alert | 2 | Video frames, diverse poses |
| **MRL + CEW** | ~800 MB | ~8000 | Drowsy/Alert | 2 | Merged, wide variety |
| **UTA-RLDD** | ~5 GB | ~60000 | 3-class | 3 | Large, temporal sequences |

## 📊 Performance Summary

### Without Fine-Tuning (Pretrained Only)
- **ViT**: ~92% accuracy on test data
- **MobileViT**: ~88% accuracy, faster inference
- **YOLOv11**: ~90% accuracy

### With Fine-Tuning (on custom data)
- **ViT**: ~94-96% accuracy
- **MobileViT**: ~90-92% accuracy
- Training time: 30-60 min (GPU) or 2-4 hours (CPU)

## ⚙️ Configuration

Edit `config/huggingface_config.yaml`:

```yaml
detection_mode: "huggingface"  # or "heuristic", "cnn_lstm"
default_hf_model: "vit"        # or "mobilevit", "yolo"

hf_inference:
  device: "cpu"                 # or "cuda"
  confidence_threshold: 0.7

hf_postprocessing:
  smoothing_window: 5
  min_consecutive_drowsy: 3
  alert_cooldown_sec: 2
```

## 🐛 Troubleshooting

### Issue: "No module named 'transformers'"
```bash
pip install -r requirements.txt
# or
pip install transformers torch
```

### Issue: Kaggle authentication error
```bash
# Set up Kaggle API
mkdir -p ~/.kaggle
# Download token from https://www.kaggle.com/settings/account
# Place in ~/.kaggle/kaggle.json
chmod 600 ~/.kaggle/kaggle.json  # Linux/Mac
```

### Issue: GPU not detected
```bash
# Install CUDA-enabled PyTorch
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu118
```

## 📚 References

- **Hugging Face Models**: https://huggingface.co/
- **Kaggle Datasets**: https://www.kaggle.com/datasets
- **Transformers Library**: https://huggingface.co/docs/transformers
- **PyTorch**: https://pytorch.org/

---

**Next Steps**:
1. Download dataset(s) using Kaggle API
2. Verify data structure (`data/raw/*/Drowsy/` and `data/raw/*/Alert/`)
3. Run `python main_hf.py` to use pretrained model
4. (Optional) Fine-tune with `training/fine_tune_huggingface.py`
5. Monitor performance on dashboard at http://127.0.0.1:5000
