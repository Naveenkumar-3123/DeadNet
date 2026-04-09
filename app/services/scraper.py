"""
Web Scraper — extracts text, images, links, and metadata from URLs.
"""

import re
import logging
import requests
from urllib.parse import urljoin, urlparse

logger = logging.getLogger(__name__)


def scrape_url(url: str, timeout: int = 30) -> dict:
    """
    Scrape a URL and return structured content breakdown.

    Returns:
        dict with keys: title, meta_description, text_blocks, paragraphs,
        word_count, images, links, external_links, domain_age_estimate,
        suspicious_keywords, raw_text
    """
    result = {
        "title": "",
        "meta_description": "",
        "text_blocks": [],
        "paragraph_count": 0,
        "word_count": 0,
        "images": [],
        "image_count": 0,
        "links": [],
        "link_count": 0,
        "external_link_count": 0,
        "suspicious_keywords": [],
        "raw_text": "",
        "success": False,
        "error": None,
    }

    try:
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        }
        # verify=False to handle sites with certificate issues
        import urllib3
        urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
        resp = requests.get(url, headers=headers, timeout=timeout, allow_redirects=True, verify=False)
        
        if resp.status_code == 403:
            result["error"] = "Access denied (403) — this site may be blocked by your network or requires authentication."
            return result
        elif resp.status_code >= 400:
            result["error"] = f"HTTP {resp.status_code} — could not access the page."
            return result

        from bs4 import BeautifulSoup
        soup = BeautifulSoup(resp.text, "lxml")

        # Title
        title_tag = soup.find("title")
        result["title"] = title_tag.get_text(strip=True) if title_tag else ""

        # Meta description
        meta = soup.find("meta", attrs={"name": "description"})
        result["meta_description"] = meta.get("content", "") if meta else ""

        # Text blocks (paragraphs)
        paragraphs = soup.find_all("p")
        text_blocks = [p.get_text(strip=True) for p in paragraphs if p.get_text(strip=True)]
        result["text_blocks"] = text_blocks
        result["paragraph_count"] = len(text_blocks)

        # Full text
        raw_text = soup.get_text(separator=" ", strip=True)
        result["raw_text"] = raw_text
        result["word_count"] = len(raw_text.split())

        # Images
        images = []
        for img in soup.find_all("img"):
            src = img.get("src", "")
            if src:
                images.append(urljoin(url, src))
        result["images"] = images
        result["image_count"] = len(images)

        # Links
        parsed_base = urlparse(url)
        links = []
        external = 0
        for a in soup.find_all("a", href=True):
            href = a["href"]
            full_url = urljoin(url, href)
            links.append(full_url)
            parsed_link = urlparse(full_url)
            if parsed_link.netloc and parsed_link.netloc != parsed_base.netloc:
                external += 1

        result["links"] = links
        result["link_count"] = len(links)
        result["external_link_count"] = external

        # Suspicious keywords
        suspicious = [
            "verify your account", "click here immediately", "act now",
            "limited time", "you have been selected", "congratulations",
            "free gift", "urgent", "suspended", "confirm your identity",
            "wire transfer", "social security", "password reset",
            "update your information", "unusual activity",
        ]
        text_lower = raw_text.lower()
        found = [kw for kw in suspicious if kw in text_lower]
        result["suspicious_keywords"] = found

        result["success"] = True

    except Exception as e:
        result["error"] = str(e)
        logger.warning("Scrape failed for %s: %s", url, e)

    return result


def format_content_breakdown(data: dict, content_type: str = "auto") -> str:
    """Format scraped data as a readable breakdown string."""
    if not data["success"]:
        return f"❌ Could not scrape: {data['error']}"

    lines = ["📋 *Content Breakdown:*", ""]

    if content_type in ("text", "urls", "auto"):
        lines.append(f"  📝 Title: {data['title'] or 'No title found'}")
        lines.append(f"  📄 Paragraphs: {data['paragraph_count']}")
        lines.append(f"  📊 Word Count: {data['word_count']:,}")

    if content_type in ("images", "mixed", "auto"):
        lines.append(f"  🖼️ Images Found: {data['image_count']}")
        unique_domains = len(set(urlparse(i).netloc for i in data["images"] if i.startswith("http")))
        lines.append(f"  🌐 Unique Image Sources: {unique_domains}")

    if content_type in ("urls", "auto"):
        lines.append(f"  🔗 Total Links: {data['link_count']}")
        lines.append(f"  🌍 External Links: {data['external_link_count']}")

    if data["suspicious_keywords"]:
        lines.append(f"  ⚠️ Suspicious Keywords: {len(data['suspicious_keywords'])}")

    return "\n".join(lines)
