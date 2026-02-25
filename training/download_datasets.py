"""
Script to download and prepare drowsiness datasets from Kaggle.

Requires Kaggle API credentials in .env file:
- Copy .env.example to .env
- Fill in KAGGLE_USERNAME and KAGGLE_KEY
- Get them from: https://www.kaggle.com/settings/account
  (Click "Create New Token" to download kaggle.json)
- Run this script to auto-configure and download datasets
"""

import os
import shutil
from pathlib import Path
import sys

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))
from src.utils.credentials import setup_kaggle_credentials, get_kaggle_credentials

# Dataset information
DATASETS = {
    "ddd": {
        "kaggle_name": "ismailnasri20/driver-drowsiness-dataset-ddd",
        "description": "Cropped driver face images labeled Drowsy/Non-Drowsy",
        "type": "images"
    },
    "nthu_ddd": {
        "kaggle_name": "banudeep/nthuddd2",
        "description": "NTHU-DDD with frames from drowsiness videos",
        "type": "videos"
    },
    "drivers_drowsiness": {
        "kaggle_name": "talhabhatti7262/drivers-drowsiness-detection",
        "description": "Driver drowsiness classification dataset",
        "type": "images"
    },
    "mrl_cew": {
        "kaggle_name": "prasadvpatil/mrl-dataset",
        "description": "MRL + CEW merged drowsiness dataset",
        "type": "images"
    },
    "uta_rldd": {
        "kaggle_name": "dheerajperumandla/drowsiness-dataset",
        "description": "UTA Real-Life Drowsiness Dataset with videos",
        "type": "videos"
    },
}


def download_kaggle_dataset(dataset_name, output_dir):
    """Download dataset from Kaggle using kaggle-cli."""
    try:
        import kaggle
    except ImportError:
        print("kaggle-cli not installed. Install with: pip install kaggle")
        return False

    try:
        kaggle.api.dataset_download_files(dataset_name, path=output_dir, unzip=True)
        print(f"✓ Downloaded {dataset_name} to {output_dir}")
        return True
    except Exception as e:
        print(f"✗ Failed to download {dataset_name}: {e}")
        print("  Ensure Kaggle API credentials are configured: ~/.kaggle/kaggle.json")
        return False


def prepare_data_structure():
    """Create expected directory structure for datasets."""
    base_dir = Path(__file__).parent.parent / "data" / "raw"
    for ds_key in DATASETS.keys():
        dir_path = base_dir / ds_key
        dir_path.mkdir(parents=True, exist_ok=True)
    print(f"✓ Created data directories under {base_dir}")


def main():
    print("=" * 60)
    print("Driver Drowsiness Dataset Downloader")
    print("=" * 60)

    # Check credentials
    username, key = get_kaggle_credentials()
    if not username or not key:
        print("\n✗ Kaggle credentials not found in .env file")
        print("\nSetup Instructions:")
        print("1. Copy .env.example to .env")
        print("2. Visit: https://www.kaggle.com/settings/account")
        print("3. Click 'Create New Token' to download kaggle.json")
        print("4. Copy contents to .env file:")
        print("   KAGGLE_USERNAME=<your_username>")
        print("   KAGGLE_KEY=<your_api_key>")
        print("5. Run this script again")
        return

    # Setup Kaggle credentials
    if not setup_kaggle_credentials():
        print("✗ Failed to setup Kaggle credentials")
        return

    prepare_data_structure()
    base_dir = Path(__file__).parent.parent / "data" / "raw"

    print("\nAvailable datasets:")
    for key, info in DATASETS.items():
        print(f"  {key}: {info['description']}")
        print(f"    Kaggle: {info['kaggle_name']}")

    print("\n" + "=" * 60)
    print("Downloading datasets from Kaggle...")
    print("=" * 60)

    # Try to download datasets
    for key, info in DATASETS.items():
        output_dir = base_dir / key
        print(f"\nDownloading {key}...")
        download_kaggle_dataset(info["kaggle_name"], str(output_dir))


if __name__ == "__main__":
    main()
