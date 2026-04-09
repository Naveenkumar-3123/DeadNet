"""
URL Risk Model — uses trained RandomForest if available, else heuristic fallback.
"""

import os
import re
import logging
from urllib.parse import urlparse

logger = logging.getLogger(__name__)

# Try loading trained model
_model_data = None
_MODEL_PATH = os.path.join(os.path.dirname(__file__), "url_model.pkl")

try:
    import joblib
    if os.path.exists(_MODEL_PATH):
        _model_data = joblib.load(_MODEL_PATH)
        logger.info("URL model loaded from %s", _MODEL_PATH)
except Exception as e:
    logger.warning("Could not load URL model: %s. Using heuristic.", e)


RISKY_TLDS = {"tk", "ml", "ga", "cf", "gq", "xyz", "top", "buzz", "club", "work", "info"}


def _extract_features(url: str) -> dict:
    """Extract the same features used during training."""
    try:
        parsed = urlparse(url if url.startswith("http") else f"http://{url}")
    except Exception:
        parsed = urlparse(f"http://{url}")

    hostname = parsed.hostname or ""
    path = parsed.path or ""
    full = str(url)

    return {
        "url_length": len(full),
        "hostname_length": len(hostname),
        "path_length": len(path),
        "num_dots": full.count("."),
        "num_hyphens": full.count("-"),
        "num_underscores": full.count("_"),
        "num_slashes": full.count("/"),
        "num_digits": sum(c.isdigit() for c in full),
        "num_special": sum(not c.isalnum() and c not in "./-_" for c in full),
        "has_at": int("@" in full),
        "has_https": int(full.startswith("https")),
        "has_ip": int(bool(re.match(r"https?://\d+\.\d+\.\d+\.\d+", full))),
        "num_subdomains": max(len(hostname.split(".")) - 2, 0),
        "tld_risk": int(hostname.split(".")[-1] in RISKY_TLDS) if "." in hostname else 0,
        "digit_ratio": sum(c.isdigit() for c in full) / max(len(full), 1),
        "query_length": len(parsed.query or ""),
    }


def analyze_url(url: str) -> int:
    """Return risk score 0-100. Uses ML model if available, else heuristic."""
    if _model_data is not None:
        try:
            import pandas as pd
            model = _model_data["model"]
            feature_names = _model_data["features"]
            feats = _extract_features(url)
            # Use DataFrame to avoid "UserWarning: X does not have valid feature names"
            X = pd.DataFrame([feats], columns=feature_names)
            proba = model.predict_proba(X)[0]
            # Index 1 = phishing probability
            phishing_idx = 1 if len(proba) > 1 else 0
            return int(round(proba[phishing_idx] * 100))
        except Exception as e:
            logger.warning("ML prediction failed: %s. Falling back to heuristic.", e)

    # Heuristic fallback
    risk_score = 0
    if "@" in url:
        risk_score += 30
    if len(url) > 75:
        risk_score += 20
    if "http" not in url:
        risk_score += 10
    return min(risk_score, 100)
