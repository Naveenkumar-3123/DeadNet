"""
Text Bot-Detection Model — uses trained RandomForest if available, else heuristic fallback.
"""

import os
import logging

logger = logging.getLogger(__name__)

# Try loading trained model
_model_data = None
_MODEL_PATH = os.path.join(os.path.dirname(__file__), "text_model.pkl")

try:
    import joblib
    if os.path.exists(_MODEL_PATH):
        _model_data = joblib.load(_MODEL_PATH)
        logger.info("Text model loaded from %s", _MODEL_PATH)
except Exception as e:
    logger.warning("Could not load text model: %s. Using heuristic.", e)


def analyze_text(text: str, metadata: dict = None) -> int:
    """
    Return bot probability score 0-100.

    If metadata dict is provided with keys matching training features
    (account_age_days, user_karma, reply_delay_seconds, sentiment_score,
     avg_word_length, contains_links), uses the ML model.

    Otherwise falls back to heuristic based on text content.
    """
    if _model_data is not None and metadata is not None:
        try:
            import pandas as pd
            model = _model_data["model"]
            feature_names = _model_data["features"]
            # Use DataFrame to avoid "UserWarning: X does not have valid feature names"
            X = pd.DataFrame([metadata], columns=feature_names)
            X = X.fillna(0)
            proba = model.predict_proba(X)[0]
            bot_idx = 1 if len(proba) > 1 else 0
            return int(round(proba[bot_idx] * 100))
        except Exception as e:
            logger.warning("ML prediction failed: %s. Falling back to heuristic.", e)

    # Heuristic fallback — estimate from text properties
    score = 0
    words = text.split()
    avg_word_len = sum(len(w) for w in words) / max(len(words), 1)

    # Very uniform word length → suspicious
    if 4.0 < avg_word_len < 5.5:
        score += 20

    # Very short or very long → suspicious
    if len(text) < 10 or len(text) > 2000:
        score += 15

    # Contains links
    if "http" in text or "www." in text:
        score += 15

    # Repetitive patterns
    unique_words = len(set(w.lower() for w in words))
    if len(words) > 5 and unique_words / len(words) < 0.5:
        score += 25

    return min(score, 100)
