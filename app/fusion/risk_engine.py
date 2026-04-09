"""
Risk Fusion Engine — dynamic weight adjustment.

If any component score is None (unavailable), weights are redistributed
to the remaining components proportionally.
"""


# Default weights when all three components are available
DEFAULT_WEIGHTS = {
    "url": 0.4,
    "text": 0.3,
    "image": 0.3,
}


def fuse_scores(url_score=None, text_score=None, image_score=None):
    """
    Fuse component scores into a final risk score.

    Args:
        url_score: URL risk score (0-100) or None if unavailable
        text_score: Text bot probability (0-100) or None if unavailable
        image_score: Image synthetic score (0-100) or None if unavailable

    Returns:
        (final_score, classification) tuple
    """
    scores = {
        "url": url_score,
        "text": text_score,
        "image": image_score,
    }

    # Filter to only available scores
    available = {k: v for k, v in scores.items() if v is not None}

    if not available:
        return 0.0, "Unknown"

    # Redistribute weights proportionally
    total_weight = sum(DEFAULT_WEIGHTS[k] for k in available)
    weights = {k: DEFAULT_WEIGHTS[k] / total_weight for k in available}

    # Weighted sum
    final_score = sum(weights[k] * available[k] for k in available)

    # Classify
    if final_score > 75:
        classification = "High Risk"
    elif final_score > 40:
        classification = "Medium Risk"
    else:
        classification = "Low Risk"

    return round(final_score, 2), classification
