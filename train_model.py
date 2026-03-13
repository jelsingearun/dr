# =========================================================
# CLEAN SLATE → KAGGLE → AUTO DISCOVERY → CNN+LSTM
# =========================================================

# -----------------------------
# 0. HARD RESET FILE SYSTEM
# -----------------------------
import os
import shutil

WORK_DIR = "/content"

for item in os.listdir(WORK_DIR):
    path = os.path.join(WORK_DIR, item)
    if item in ["sample_data"]:  # keep Colab default if you want
        continue
    if os.path.isfile(path) or os.path.islink(path):
        os.unlink(path)
    elif os.path.isdir(path):
        shutil.rmtree(path)

print("✅ Workspace cleaned completely")

# -----------------------------
# 1. INSTALL DEPENDENCIES
# -----------------------------
!pip install -q kaggle

# -----------------------------
# 2. KAGGLE AUTH (OPTION 2)
# -----------------------------
import json


kaggle_creds = {
    "username": "BtechProjectsA2",
    "key": "KGAT_53e343385979c94840979436e3fc54d4"
}

os.makedirs("/root/.kaggle", exist_ok=True)
with open("/root/.kaggle/kaggle.json", "w") as f:
    json.dump(kaggle_creds, f)

os.chmod("/root/.kaggle/kaggle.json", 0o600)
print("✅ Kaggle authentication configured")

# -----------------------------
# 3. DOWNLOAD DATASET
# -----------------------------
!kaggle datasets download -d rakibuleceruet/drowsiness-prediction-dataset
!unzip -q drowsiness-prediction-dataset.zip -d Dataset

BASE_DATASET_DIR = "./Dataset"

# -----------------------------
# 4. AUTO DATASET DISCOVERY
# -----------------------------
def find_dataset_root(base_dir):
    for root, dirs, _ in os.walk(base_dir):
        if "Fatigue Subjects" in dirs and "Active Subjects" in dirs:
            return root
    raise RuntimeError(
        "❌ Could not locate required class folders "
        "('Fatigue Subjects', 'Active Subjects')"
    )

DATASET_DIR = find_dataset_root(BASE_DATASET_DIR)
print("✅ Dataset discovered at:", DATASET_DIR)

# -----------------------------
# 5. IMPORTS
# -----------------------------
import cv2
import numpy as np
import tensorflow as tf
import matplotlib.pyplot as plt

from tensorflow.keras.models import Sequential
from tensorflow.keras.layers import (
    Conv2D, MaxPooling2D, Flatten,
    Dense, Dropout, BatchNormalization,
    LSTM, TimeDistributed
)
from tensorflow.keras.preprocessing.image import ImageDataGenerator
from tensorflow.keras.callbacks import ModelCheckpoint, EarlyStopping
from tensorflow.keras.utils import Sequence
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder

# -----------------------------
# 6. CONFIG
# -----------------------------
IMG_SIZE = 128
SEQUENCE_LENGTH = 10
BATCH_SIZE = 16
EPOCHS = 50

# -----------------------------
# 7. LOAD DATA (ROBUST)
# -----------------------------
def load_dataset(dataset_dir):
    X, y = [], []
    class_map = {
        "Active Subjects": 0,
        "Fatigue Subjects": 1
    }

    for class_name, label in class_map.items():
        class_path = os.path.join(dataset_dir, class_name)
        print(f"Loading {class_name} ...")

        for img_name in os.listdir(class_path):
            img_path = os.path.join(class_path, img_name)
            img = cv2.imread(img_path)
            if img is None:
                continue
            img = cv2.resize(img, (IMG_SIZE, IMG_SIZE))
            X.append(img)
            y.append(label)

    return np.array(X), np.array(y)

X, y = load_dataset(DATASET_DIR)
print("Total samples:", len(X))

# -----------------------------
# 8. PREPROCESS
# -----------------------------
X = X.astype("float32") / 255.0
y = LabelEncoder().fit_transform(y)

# -----------------------------
# 9. TRAIN / TEST SPLIT
# -----------------------------
X_train, X_test, y_train, y_test = train_test_split(
    X, y,
    test_size=0.2,
    random_state=42,
    stratify=y
)

# -----------------------------
# 10. SEQUENCE CREATION
# -----------------------------
def create_sequences(X, y, seq_len):
    n_seq = len(X) // seq_len
    X = X[:n_seq * seq_len]
    y = y[:n_seq * seq_len]

    X_seq = X.reshape(n_seq, seq_len, IMG_SIZE, IMG_SIZE, 3)
    y_seq = y.reshape(n_seq, seq_len)[:, -1]
    return X_seq, y_seq

X_train_seq, y_train_seq = create_sequences(X_train, y_train, SEQUENCE_LENGTH)
X_test_seq, y_test_seq = create_sequences(X_test, y_test, SEQUENCE_LENGTH)

# -----------------------------
# 11. DATA GENERATOR
# -----------------------------
class SequenceGenerator(Sequence):
    def __init__(self, X, y, batch_size, augment=False):
        self.X = X
        self.y = y
        self.batch_size = batch_size
        self.augment = augment
        self.datagen = ImageDataGenerator(
            rotation_range=15,
            zoom_range=0.1,
            horizontal_flip=True
        )

    def __len__(self):
        return int(np.ceil(len(self.X) / self.batch_size))

    def __getitem__(self, idx):
        bx = self.X[idx*self.batch_size:(idx+1)*self.batch_size].copy()
        by = self.y[idx*self.batch_size:(idx+1)*self.batch_size]

        if self.augment:
            for i in range(bx.shape[0]):
                for t in range(bx.shape[1]):
                    bx[i, t] = self.datagen.random_transform(bx[i, t])

        return bx, by

train_gen = SequenceGenerator(X_train_seq, y_train_seq, BATCH_SIZE, augment=True)
test_gen  = SequenceGenerator(X_test_seq, y_test_seq, BATCH_SIZE, augment=False)

# -----------------------------
# 12. MODEL
# -----------------------------
model = Sequential([
    TimeDistributed(
        Conv2D(32, (3,3), activation="relu", padding="same"),
        input_shape=(SEQUENCE_LENGTH, IMG_SIZE, IMG_SIZE, 3)
    ),
    TimeDistributed(BatchNormalization()),
    TimeDistributed(MaxPooling2D()),

    TimeDistributed(Conv2D(64, (3,3), activation="relu", padding="same")),
    TimeDistributed(BatchNormalization()),
    TimeDistributed(MaxPooling2D()),

    TimeDistributed(Conv2D(128, (3,3), activation="relu", padding="same")),
    TimeDistributed(BatchNormalization()),
    TimeDistributed(MaxPooling2D()),

    TimeDistributed(Flatten()),

    LSTM(64),
    Dropout(0.3),

    Dense(64, activation="relu"),
    Dropout(0.2),

    Dense(1, activation="sigmoid")
])

model.compile(
    optimizer="adam",
    loss="binary_crossentropy",
    metrics=[
        "accuracy",
        tf.keras.metrics.Precision(name="precision"),
        tf.keras.metrics.Recall(name="recall")
    ]
)

model.summary()

# -----------------------------
# 13. TRAIN
# -----------------------------
callbacks = [
    ModelCheckpoint(
        "best_drowsiness_model.h5",
        monitor="val_accuracy",
        save_best_only=True,
        mode="max"
    ),
    EarlyStopping(
        monitor="val_loss",
        patience=8,
        restore_best_weights=True
    )
]

history = model.fit(
    train_gen,
    validation_data=test_gen,
    epochs=EPOCHS,
    callbacks=callbacks
)

# -----------------------------
# 14. EVALUATE
# -----------------------------
loss, acc, prec, rec = model.evaluate(test_gen)
print(f"Loss      : {loss:.4f}")
print(f"Accuracy  : {acc:.4f}")
print(f"Precision : {prec:.4f}")
print(f"Recall    : {rec:.4f}")

# -----------------------------
# 15. SAVE MODEL
# -----------------------------
model.save("final_drowsiness_model.h5")
print("✅ Model saved successfully")