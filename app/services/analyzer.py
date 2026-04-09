"""
Content Analyzer — orchestrates URL, text, and image models through the fusion engine.
"""

from app.models.url_model import analyze_url
from app.models.text_model import analyze_text
from app.models.image_model import analyze_image
from app.fusion.risk_engine import fuse_scores


def analyze_content(url: str, text: str = None, image_url: str = None) -> dict:
    """
    Run full analysis pipeline.

    Args:
        url: The URL to analyze (always required)
        text: Optional text content to analyze
        image_url: Optional image URL or path to analyze

    Returns:
        dict with individual scores, final score, and classification
    """
    # URL analysis (always available)
    url_score = analyze_url(url)

    # Text analysis
    text_content = text or "sample extracted text"
    text_score = analyze_text(text_content)

    # Image analysis — use image_url if provided, else use the main url
    img_source = image_url or url
    image_score = analyze_image(img_source)

    # Fuse scores (dynamic weights handle None values)
    final_score, classification = fuse_scores(
        url_score=url_score,
        text_score=text_score,
        image_score=image_score,
    )

    return {
        "url_score": url_score,
        "text_score": text_score,
        "image_score": image_score,
        "final_score": final_score,
        "classification": classification,
    }
