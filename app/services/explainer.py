"""
Explainable AI Module — Cloud AI Architecture.

Powered by Groq (LLaMA 3.3 70B Versatile) for intelligent
risk analysis, content summarization, and podcast generation.

Falls back to rule-based explanations if Groq API is unavailable.
"""

import re
import json
import logging
from urllib.parse import urlparse

import requests

from app.config import GROQ_API_KEY

logger = logging.getLogger(__name__)

GROQ_API_URL = "https://api.groq.com/openai/v1/chat/completions"
GROQ_MODEL = "llama-3.3-70b-versatile"  # Fast & capable


# ═══════════════════════════════════════════════════════════════════
# GROQ AI CLIENT
# ═══════════════════════════════════════════════════════════════════

def call_groq_ai(system_prompt: str, user_prompt: str, max_tokens: int = 1024) -> str:
    """Call Groq Cloud API and return the assistant's reply text."""
    if not GROQ_API_KEY:
        logger.warning("GROQ_API_KEY not set — falling back to rule-based analysis")
        return ""

    headers = {
        "Authorization": f"Bearer {GROQ_API_KEY}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": GROQ_MODEL,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        "max_tokens": max_tokens,
        "temperature": 0.4,
    }

    try:
        resp = requests.post(GROQ_API_URL, headers=headers, json=payload, timeout=30)
        resp.raise_for_status()
        data = resp.json()
        return data["choices"][0]["message"]["content"].strip()
    except Exception as e:
        logger.error("Groq API call failed: %s", e)
        return ""


def call_ai(system_prompt: str, user_prompt: str, max_tokens: int = 1024) -> str:
    """Single entry point for all AI calls — routes to Groq Cloud."""
    return call_groq_ai(system_prompt, user_prompt, max_tokens)


# ═══════════════════════════════════════════════════════════════════
# AI-POWERED ANALYSIS
# ═══════════════════════════════════════════════════════════════════

def generate_podcast_script(url: str, text: str, language: str = "english") -> str:
    """Generate a conversational podcast script for text-to-speech."""
    if language.lower() == "tamil":
        system = (
            "You are DeadNet AI Podcast Host. "
            "Generate a natural Tamil podcast script in conversational style. "
            "Avoid English words as much as possible. "
            "Make it sound like a Tamil news anchor speaking. "
            "Speak naturally without using emojis, markdown formatting, asterisks, or bullet points. "
            "Just write pure natural Tamil text as it would be read aloud. "
            "Discuss what the content is about and if there are any cybersecurity risks or red flags. "
            "Keep it concise (around 150-200 words max)."
        )
    else:
        system = (
            "You are DeadNet AI Podcast Host. Summarize the following content in English. "
            "Keep it conversational, engaging, and suitable for an audio listener. "
            "Speak naturally without using emojis, markdown formatting, asterisks, or bullet points. "
            "Just write pure natural text as it would be read aloud. "
            "Discuss what the content is about and if there are any cybersecurity risks or red flags. "
            "Keep it concise (around 150-200 words max)."
        )
    user = f"URL: {url}\n\nContent:\n{text[:3000]}"
    return call_ai(system, user, max_tokens=400)

def generate_ai_summary(url: str, scraped_text: str) -> str:
    """Use Groq to summarize scraped webpage content."""
    system = (
        "You are DeadNet AI, a cybersecurity content analyst. "
        "Summarize the given webpage content clearly and concisely. "
        "Do NOT use any emojis anywhere. Use plain text only. "
        "Structure your response as follows:\n\n"
        "1. OVERVIEW: What this page is about (2-3 sentences).\n"
        "2. KEY INFORMATION: Important topics or facts (bullet points using - dash).\n"
        "3. RED FLAGS: Any phishing, scam, or misinformation indicators. If none, say 'No red flags detected.'\n"
        "4. RELATED RESOURCES: Provide exactly 5 relevant resource links. "
        "These MUST be specific to the actual content on the page, NOT generic news sites. "
        "For example, if the page discusses a specific person, link to their official profile or Wikipedia page. "
        "If it discusses a technology, link to the official documentation or a tutorial. "
        "If it discusses an event, link to the event's official site or a detailed coverage page. "
        "Each link should be from a DIFFERENT website/domain. "
        "Do NOT default to BBC, Reuters, or AP News unless the content is specifically about those organizations. "
        "Pick the top results a Google search for the page's main topics would return. "
        "Format as:\n"
        "   - [Descriptive Title](full URL)\n\n"
        "Keep total response under 400 words."
    )
    user = (
        f"URL: {url}\n\n"
        f"Scraped Content (first 3000 chars):\n{scraped_text[:3000]}"
    )

    result = call_ai(system, user)
    if result:
        return f"*AI Content Summary:*\n{'─' * 25}\n\n{result}"
    return ""


def generate_ai_explanation(url: str, result: dict, scraped_text: str = "") -> str:
    """Use Groq to generate intelligent risk analysis."""
    url_score = result.get("url_score", 0)
    text_score = result.get("text_score", 0)
    image_score = result.get("image_score", 0)
    final_score = result.get("final_score", 0)

    system = (
        "You are DeadNet AI, a cybersecurity threat analyst. "
        "You receive ML model scores and scraped content from a URL. "
        "Provide a detailed, intelligent risk analysis explaining:\n"
        "1. What the URL/website is and whether it looks legitimate\n"
        "2. Why the ML models scored it the way they did\n"
        "3. Specific threats detected (phishing, bot content, AI images)\n"
        "4. Your overall risk assessment and recommendations\n\n"
        "Use emoji indicators: 🔴 high risk, 🟡 medium, 🟢 low risk.\n"
        "Be specific and actionable. Keep under 400 words.\n"
        "Format with markdown bold (*text*) for section headers."
    )
    user = (
        f"URL: {url}\n\n"
        f"ML Model Scores:\n"
        f"  - URL Phishing Score: {url_score}/100\n"
        f"  - Text Bot Score: {text_score}/100\n"
        f"  - Image Synthetic Score: {image_score}/100\n"
        f"  - Final Risk Score: {final_score}/100\n\n"
        f"Scraped Text (first 2000 chars):\n{scraped_text[:2000] if scraped_text else 'No text available'}"
    )

    return call_ai(system, user, max_tokens=1500)


# ═══════════════════════════════════════════════════════════════════
# RULE-BASED FALLBACKS (used when Groq is unavailable)
# ═══════════════════════════════════════════════════════════════════

def explain_url_risk(url: str, score: int) -> list:
    """Generate explanations for URL risk score."""
    reasons = []

    if "@" in url:
        reasons.append("🔴 Contains `@` symbol — common in phishing URLs to disguise real destination")
    if len(url) > 75:
        reasons.append(f"🟡 Unusually long URL ({len(url)} chars) — may hide malicious path")

    try:
        parsed = urlparse(url if url.startswith("http") else f"http://{url}")
        hostname = parsed.hostname or ""

        if re.search(r"\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}", url):
            reasons.append("🔴 Uses IP address instead of domain — strong phishing indicator")

        subdomains = hostname.split(".")
        if len(subdomains) > 3:
            reasons.append(f"🟡 Multiple subdomains ({len(subdomains) - 2}) — possible domain spoofing")

        risky_tlds = {"tk", "ml", "ga", "cf", "gq", "xyz", "top", "buzz", "club"}
        tld = hostname.split(".")[-1] if "." in hostname else ""
        if tld in risky_tlds:
            reasons.append(f"🔴 Uses high-risk TLD `.{tld}` — frequently abused by scammers")

        if not url.startswith("https"):
            reasons.append("🟡 No HTTPS — connection is not encrypted")

    except Exception:
        pass

    if score > 75 and not reasons:
        reasons.append("🔴 ML model detected high similarity to known phishing URLs")
    elif score > 40 and not reasons:
        reasons.append("🟡 ML model detected moderate similarity to phishing patterns")
    elif not reasons:
        reasons.append("🟢 No obvious suspicious patterns detected")

    return reasons


def explain_text_risk(text: str, score: int) -> list:
    """Generate explanations for text bot-detection score."""
    reasons = []
    words = text.split()

    if len(words) > 0:
        unique_ratio = len(set(w.lower() for w in words)) / len(words)
        if unique_ratio < 0.5:
            reasons.append(f"🔴 Low vocabulary diversity ({unique_ratio:.0%}) — repetitive patterns suggest bot")

    if score > 75 and not reasons:
        reasons.append("🔴 ML model classifies this as likely bot-generated content")
    elif score > 40 and not reasons:
        reasons.append("🟡 Some bot-like patterns detected by ML model")
    elif not reasons:
        reasons.append("🟢 Text appears to be human-written")

    return reasons


def explain_image_risk(score: int) -> list:
    """Generate explanations for image synthetic score."""
    if score > 75:
        return ["🔴 Image statistics strongly match AI-generated art patterns"]
    elif score > 50:
        return ["🟡 Some statistical features resemble AI-generated content"]
    elif score > 30:
        return ["🟢 Minor statistical deviations — likely natural image"]
    else:
        return ["🟢 Image statistics consistent with natural photography"]


# ═══════════════════════════════════════════════════════════════════
# MAIN EXPLANATION GENERATOR
# ═══════════════════════════════════════════════════════════════════

def generate_full_explanation(url: str, result: dict, scraped_text: str = "") -> str:
    """
    Generate a complete explanation report.
    Uses Groq AI if available, falls back to rule-based analysis.
    """

    # Try AI-powered explanation first
    ai_explanation = generate_ai_explanation(url, result, scraped_text)

    if ai_explanation:
        # Build rich AI report
        final = result.get("final_score", 0)
        if final > 75:
            risk_bar = "🔴🔴🔴🔴🔴 HIGH RISK"
        elif final > 40:
            risk_bar = "🟡🟡🟡 MEDIUM RISK"
        else:
            risk_bar = "🟢🟢 LOW RISK"

        return (
            f"🧠 *AI-Powered Risk Analysis*\n"
            f"━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
            f"🔗 `{url[:60]}{'...' if len(url) > 60 else ''}`\n"
            f"📊 *Risk Level:* {risk_bar} ({final}/100)\n\n"
            f"{ai_explanation}"
        )

    # Fallback to rule-based
    lines = [
        "🧠 *AI Explanation Report*",
        "━━━━━━━━━━━━━━━━━━━━━━━━━",
        "",
    ]

    url_reasons = explain_url_risk(url, result.get("url_score", 0))
    lines.append("🔗 *URL Analysis:*")
    for r in url_reasons:
        lines.append(f"  {r}")
    lines.append("")

    text_content = scraped_text or "sample text"
    text_reasons = explain_text_risk(text_content, result.get("text_score", 0))
    lines.append("📝 *Text Analysis:*")
    for r in text_reasons:
        lines.append(f"  {r}")
    lines.append("")

    image_reasons = explain_image_risk(result.get("image_score", 0))
    lines.append("🖼️ *Image Analysis:*")
    for r in image_reasons:
        lines.append(f"  {r}")
    lines.append("")

    final = result.get("final_score", 0)
    if final > 75:
        verdict = "🔴 *VERDICT: HIGH RISK* — Multiple strong threat indicators detected."
    elif final > 40:
        verdict = "🟡 *VERDICT: MEDIUM RISK* — Some suspicious patterns found, verify before sharing."
    else:
        verdict = "🟢 *VERDICT: LOW RISK* — Content appears safe based on current analysis."

    lines.append(verdict)

    return "\n".join(lines)
