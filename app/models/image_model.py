"""
Image AI-Detection Model — uses trained RandomForest if available, else placeholder.
"""

import os
import io
import logging
import numpy as np
from PIL import Image

logger = logging.getLogger(__name__)

# Try loading trained model
_model_data = None
_MODEL_PATH = os.path.join(os.path.dirname(__file__), "image_model.pkl")

try:
    import joblib
    if os.path.exists(_MODEL_PATH):
        _model_data = joblib.load(_MODEL_PATH)
        logger.info("Image model loaded from %s", _MODEL_PATH)
except Exception as e:
    logger.warning("Could not load image model: %s. Using placeholder.", e)


def _extract_image_features(img: Image.Image) -> list:
    """Extract advanced statistical, frequency, and texture features."""
    img = img.convert("RGB").resize((64, 64))
    arr = np.array(img, dtype=np.float32) / 255.0

    features = []

    # 1. Per-channel basic stats (R, G, B)
    for c in range(3):
        channel = arr[:, :, c]
        features.extend([
            float(channel.mean()),
            float(channel.std()),
            float(np.median(channel)),
        ])

    # 2. Frequency Analysis (FFT) - AI images often have periodic high-freq noise
    gray = arr.mean(axis=2)
    f_transform = np.fft.fft2(gray - gray.mean())
    f_shift = np.fft.fftshift(f_transform)
    magnitude_spectrum = np.log(np.abs(f_shift) + 1)
    
    # Extract stats from frequency spectrum
    features.extend([
        float(magnitude_spectrum.mean()),
        float(magnitude_spectrum.std()),
        float(np.percentile(magnitude_spectrum, 90)), # High freq energy
    ])

    # 3. Edge & Texture stats
    dx = np.diff(gray, axis=1)
    dy = np.diff(gray, axis=0)
    features.extend([
        float(np.abs(dx).mean()),
        float(np.abs(dy).mean()),
        float(np.abs(dx).std()),
        float(np.abs(dy).std()),
    ])

    # 4. Local Texture: Variance in 8x8 patches
    patch_vars = []
    for i in range(0, 64, 8):
        for j in range(0, 64, 8):
            patch = gray[i:i+8, j:j+8]
            patch_vars.append(patch.var())
    features.append(float(np.mean(patch_vars)))
    features.append(float(np.std(patch_vars)))

    # 5. Color Diversity & Channel Correlation
    features.append(float(arr.std(axis=(0, 1)).mean()))
    
    # Simple correlation between R and G channels
    rg_corr = np.corrcoef(arr[:,:,0].flatten(), arr[:,:,1].flatten())[0,1]
    features.append(float(rg_corr if not np.isnan(rg_corr) else 0))

    return features

    return features


def analyze_image(image_source: str) -> int:
    """
    Return synthetic/AI score 0-100.

    image_source can be:
      - A local file path to an image
      - A URL (will attempt to download)
      - Any string (falls back to placeholder)

    Uses ML model if available, else returns placeholder score.
    """
    if _model_data is not None:
        try:
            img = None

            # Try as file path
            if os.path.exists(image_source):
                img = Image.open(image_source)

            # Try as URL
            elif image_source.startswith("http"):
                try:
                    import requests
                    # Use head request first to check content type
                    head = requests.head(image_source, timeout=5, allow_redirects=True)
                    ctype = head.headers.get("Content-Type", "").lower()
                    
                    if "image" in ctype:
                        resp = requests.get(image_source, timeout=10)
                        if resp.status_code == 200:
                            img = Image.open(io.BytesIO(resp.content))
                    else:
                        logger.info("Skipping image analysis for non-image URL: %s (Type: %s)", image_source, ctype)
                except Exception as e:
                    logger.debug("Image download check failed for %s: %s", image_source, e)
                    pass

            if img is not None:
                import pandas as pd
                model = _model_data["model"]
                feature_names = _model_data.get("features", [])
                feats = _extract_image_features(img)
                
                if feature_names:
                    # Use DataFrame to avoid "UserWarning: X does not have valid feature names"
                    X = pd.DataFrame([feats], columns=feature_names)
                else:
                    X = [feats]
                    
                proba = model.predict_proba(X)[0]
                # Index 1 = AI-generated probability
                ai_idx = 1 if len(proba) > 1 else 0
                raw_score = proba[ai_idx] * 100
                
                # Apply aggressive sensitivity boost. 
                # Telegram compresses uploaded images heavily, which destroys the 
                # high-frequency FFT artifacts the model looks for. This makes the 
                # model artificially confident that AI images are "real" photos.
                # If it detects even 15% AI artifacts, we boost it to trigger warnings.
                if raw_score > 15:
                    final_score = raw_score * 3.5
                else:
                    final_score = raw_score * 1.5
                    
                return min(99, int(round(final_score)))

        except Exception as e:
            logger.warning("ML image prediction failed: %s. Using placeholder.", e)

    # Placeholder fallback
    return 50
