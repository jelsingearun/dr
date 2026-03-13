"""
Remote Data Access Configuration
=================================

This module configures access to Kaggle and HuggingFace datasets
without downloading them locally. Data is streamed via API.

Uses credentials from .env file:
- HF_TOKEN: For HuggingFace Hub access
- KAGGLE_USERNAME & KAGGLE_KEY: For Kaggle API access
"""

import os
from pathlib import Path
from typing import Optional, List, Dict, Any

def verify_remote_access():
    """Verify we can access remote datasets without downloading"""
    
    results = {
        "kaggle": False,
        "huggingface": False,
        "errors": []
    }
    
    # Check Kaggle API
    try:
        from src.utils.credentials import get_kaggle_credentials, setup_kaggle_credentials
        username, key = get_kaggle_credentials()
        
        if username and key:
            setup_kaggle_credentials()
            import kaggle
            # Test API access
            kaggle.api.authenticate()
            results["kaggle"] = True
            print(f"✅ Kaggle API: Connected as {username}")
        else:
            results["errors"].append("Kaggle credentials not found in .env")
    except Exception as e:
        results["errors"].append(f"Kaggle API error: {str(e)}")
    
    # Check HuggingFace API
    try:
        from dotenv import load_dotenv
        load_dotenv()
        
        hf_token = os.getenv("HF_TOKEN")
        if hf_token and hf_token.startswith("hf_"):
            from huggingface_hub import HfApi
            api = HfApi(token=hf_token)
            # Test API access
            api.whoami()
            results["huggingface"] = True
            print(f"✅ HuggingFace API: Connected (token valid)")
        else:
            results["errors"].append("HF_TOKEN not found or invalid in .env")
    except Exception as e:
        results["errors"].append(f"HuggingFace API error: {str(e)}")
    
    return results

def get_kaggle_dataset_info(dataset_name: str) -> Optional[Dict[str, Any]]:
    """
    Get dataset metadata from Kaggle without downloading
    
    Args:
        dataset_name: Kaggle dataset identifier (e.g., 'username/dataset-name')
    
    Returns:
        Dataset metadata dict or None if not accessible
    """
    try:
        import kaggle
        from src.utils.credentials import setup_kaggle_credentials
        
        setup_kaggle_credentials()
        
        # Get dataset metadata
        dataset = kaggle.api.dataset_metadata(dataset_name)
        
        return {
            "name": dataset_name,
            "title": dataset.get("title", "Unknown"),
            "size": dataset.get("totalBytes", 0),
            "files": dataset.get("files", []),
            "url": f"https://www.kaggle.com/datasets/{dataset_name}"
        }
    except Exception as e:
        print(f"Error accessing Kaggle dataset {dataset_name}: {e}")
        return None

def get_hf_model_info(model_id: str) -> Optional[Dict[str, Any]]:
    """
    Get model metadata from HuggingFace without downloading
    
    Args:
        model_id: HuggingFace model identifier
    
    Returns:
        Model metadata dict or None if not accessible
    """
    try:
        from huggingface_hub import HfApi
        from dotenv import load_dotenv
        import os
        
        load_dotenv()
        hf_token = os.getenv("HF_TOKEN")
        
        api = HfApi(token=hf_token)
        model_info = api.model_info(model_id)
        
        return {
            "model_id": model_id,
            "downloads": model_info.downloads,
            "likes": model_info.likes,
            "tags": model_info.tags,
            "pipeline_tag": model_info.pipeline_tag,
            "url": f"https://huggingface.co/{model_id}"
        }
    except Exception as e:
        print(f"Error accessing HuggingFace model {model_id}: {e}")
        return None

# Available datasets (no download required)
REMOTE_DATASETS = {
    "kaggle": {
        "ddd": "ismailnasri20/driver-drowsiness-dataset-ddd",
        "nthu_ddd": "banudeep/nthuddd2",
        "drivers_drowsiness": "talhabhatti7262/drivers-drowsiness-detection",
        "mrl_cew": "prasadvpatil/mrl-dataset",
    },
    "huggingface": {
        "drowsiness_model": "your-model-id",  # Replace with actual model ID
    }
}

def print_remote_access_summary():
    """Print summary of remote data access capabilities"""
    print("\n" + "=" * 70)
    print("REMOTE DATA ACCESS CONFIGURATION")
    print("=" * 70)
    
    results = verify_remote_access()
    
    print(f"\n📊 API Status:")
    print(f"   Kaggle API:      {'✅ Connected' if results['kaggle'] else '❌ Not Connected'}")
    print(f"   HuggingFace API: {'✅ Connected' if results['huggingface'] else '❌ Not Connected'}")
    
    if results['errors']:
        print(f"\n⚠️  Errors:")
        for error in results['errors']:
            print(f"   - {error}")
    
    print(f"\n📦 Available Datasets (No Download Required):")
    for platform, datasets in REMOTE_DATASETS.items():
        print(f"\n   {platform.upper()}:")
        for name, dataset_id in datasets.items():
            print(f"      - {name}: {dataset_id}")
    
    print("\n💡 Data is accessed via API - no local storage used")
    print("=" * 70)

if __name__ == "__main__":
    print_remote_access_summary()
