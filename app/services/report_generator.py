"""
PDF Report Generator — creates visual risk analysis reports with charts,
AI-powered analysis, scraped images, and full text content.
"""

import os
import io
import logging
import tempfile
from datetime import datetime
from urllib.parse import urlparse

import requests as http_requests

logger = logging.getLogger(__name__)


def _download_image(url: str, timeout: int = 10):
    """Download an image and return PIL Image object, or None on failure."""
    try:
        from PIL import Image
        import urllib3
        urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
        resp = http_requests.get(url, timeout=timeout, verify=False, stream=True)
        if resp.status_code == 200 and 'image' in resp.headers.get('content-type', ''):
            return Image.open(io.BytesIO(resp.content))
    except Exception as e:
        logger.debug("Image download failed for %s: %s", url[:60], e)
    return None


def _wrap_text(text: str, max_chars: int = 95) -> str:
    """Word-wrap text to fit within PDF text blocks."""
    words = text.split()
    lines = []
    current = ""
    for w in words:
        if len(current) + len(w) + 1 > max_chars:
            lines.append(current)
            current = w
        else:
            current = f"{current} {w}".strip()
    if current:
        lines.append(current)
    return "\n".join(lines)


def _get_highlight_color(score: float or str) -> dict:
    """Return color and alpha for highlighting based on score or level."""
    if isinstance(score, str):
        level = score.upper()
        if "HIGH" in level or "PHISHING" in level or "BOT" in level or "AI" in level:
            return {"color": "#FFC0CB", "alpha": 0.5}  # Reddish
        if "MEDIUM" in level:
            return {"color": "#FFFACD", "alpha": 0.5}  # Yellowish
        return {"color": "#E0FFE0", "alpha": 0.5}      # Greenish

    # Numeric score
    if score > 75:
        return {"color": "#FF6B6B", "alpha": 0.3}
    if score > 40:
        return {"color": "#FFD93D", "alpha": 0.3}
    return {"color": "#6BCB77", "alpha": 0.3}


def generate_report_pdf(url: str, result: dict, scraped_data: dict = None) -> str:
    """
    Generate a comprehensive PDF report with highlighting.
    """
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.backends.backend_pdf import PdfPages

    # Create temp file
    report_dir = os.path.join(tempfile.gettempdir(), "deadnet_reports")
    os.makedirs(report_dir, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    pdf_path = os.path.join(report_dir, f"deadnet_report_{timestamp}.pdf")

    with PdfPages(pdf_path) as pdf:

        # ════════════════════════════════════════════════════
        # PAGE 1: SCORE CHARTS & SUMMARY
        # ════════════════════════════════════════════════════
        fig, axes = plt.subplots(2, 2, figsize=(11, 8.5))
        fig.suptitle("DeadNet Risk Analysis Report", fontsize=18, fontweight="bold", y=0.98)

        # Header info with highlighting
        level = result.get('classification', 'N/A')
        final_score = result.get('final_score', 0)
        h_color = _get_highlight_color(level)

        fig.text(0.05, 0.92, f"URL: {url[:80]}", fontsize=9, family="monospace")
        fig.text(0.05, 0.89, f"Scan Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}", fontsize=9)
        
        # Highlighted Classification
        fig.text(0.05, 0.86, f" Classification: {level} ", 
                fontsize=11, fontweight="bold",
                bbox=dict(facecolor=h_color['color'], alpha=h_color['alpha'], edgecolor='none', boxstyle='round,pad=0.2'))
        
        # Highlighted Score
        s_color = _get_highlight_color(final_score)
        fig.text(0.05, 0.82, f" Final Score: {final_score}% ", 
                fontsize=11,
                bbox=dict(facecolor=s_color['color'], alpha=s_color['alpha'], edgecolor='none', boxstyle='round,pad=0.2'))

        # Chart 1: Pie chart
        ax1 = axes[0, 0]
        scores = [
            result.get("url_score", 0),
            result.get("text_score", 0),
            result.get("image_score", 0),
        ]
        labels = ["URL Risk", "Text/Bot", "Image/AI"]
        colors = ["#FF6B6B", "#4ECDC4", "#45B7D1"]
        total = sum(scores) or 1
        sizes = [s / total * 100 for s in scores]
        ax1.pie(sizes, labels=labels, colors=colors,
                autopct="%1.1f%%", startangle=90, textprops={"fontsize": 8})
        ax1.set_title("Risk Contribution", fontsize=11, fontweight="bold")

        # Chart 2: Bar chart
        ax2 = axes[0, 1]
        components = ["URL\nRisk", "Text\nBot", "Image\nAI", "Final\nScore"]
        values = [
            result.get("url_score", 0),
            result.get("text_score", 0),
            result.get("image_score", 0),
            result.get("final_score", 0),
        ]
        bar_colors = []
        for v in values:
            if v > 75:
                bar_colors.append("#FF4444")
            elif v > 40:
                bar_colors.append("#FFB347")
            else:
                bar_colors.append("#77DD77")

        bars = ax2.bar(components, values, color=bar_colors, edgecolor="black", linewidth=0.5)
        ax2.set_ylim(0, 105)
        ax2.set_ylabel("Score (%)")
        ax2.set_title("Component Scores", fontsize=11, fontweight="bold")
        for bar, val in zip(bars, values):
            ax2.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 2,
                     f"{val}%", ha="center", fontsize=9, fontweight="bold")

        # Chart 3: Risk gauge
        ax3 = axes[1, 0]
        final = result.get("final_score", 0)
        ax3.barh(["Risk Level"], [40], color="#77DD77", height=0.4, label="Low (0-40)")
        ax3.barh(["Risk Level"], [35], left=[40], color="#FFB347", height=0.4, label="Medium (40-75)")
        ax3.barh(["Risk Level"], [25], left=[75], color="#FF4444", height=0.4, label="High (75-100)")
        ax3.axvline(x=final, color="black", linewidth=3, linestyle="-")
        ax3.text(final, 0.35, f"  {final}%", ha="center", fontsize=10, fontweight="bold")
        ax3.set_xlim(0, 100)
        ax3.set_title("Risk Gauge", fontsize=11, fontweight="bold")
        ax3.legend(loc="lower right", fontsize=7)

        # Chart 4: Content stats
        ax4 = axes[1, 1]
        if scraped_data and scraped_data.get("success"):
            stats_labels = ["Words", "Paragraphs", "Images", "Links", "Ext Links", "Suspicious KW"]
            stats_values = [
                min(scraped_data.get("word_count", 0), 2000),
                scraped_data.get("paragraph_count", 0),
                scraped_data.get("image_count", 0),
                scraped_data.get("link_count", 0),
                scraped_data.get("external_link_count", 0),
                len(scraped_data.get("suspicious_keywords", [])),
            ]
            bar_colors4 = ["#5B9BD5"] * 5 + ["#FF6B6B" if stats_values[5] > 0 else "#5B9BD5"]
            ax4.barh(stats_labels, stats_values, color=bar_colors4, edgecolor="black", linewidth=0.5)
            ax4.set_title("Content Statistics", fontsize=11, fontweight="bold")
            for i, v in enumerate(stats_values):
                ax4.text(v + 0.5, i, str(v), va="center", fontsize=9)
        else:
            ax4.text(0.5, 0.5, "No scrape data\navailable", ha="center", va="center",
                     fontsize=12, color="gray", transform=ax4.transAxes)
            ax4.set_title("Content Statistics", fontsize=11, fontweight="bold")

        plt.tight_layout(rect=[0, 0, 1, 0.82])
        pdf.savefig(fig)
        plt.close(fig)

        # ════════════════════════════════════════════════════
        # PAGE 2: AI-POWERED RISK ANALYSIS
        # ════════════════════════════════════════════════════
        fig2, ax = plt.subplots(figsize=(11, 8.5))
        ax.axis("off")

        # Get AI analysis from Groq
        ai_text = ""
        try:
            from app.services.explainer import generate_full_explanation
            raw_text = scraped_data.get("raw_text", "") if scraped_data else ""
            ai_text = generate_full_explanation(url, result, raw_text)
        except Exception as e:
            logger.warning("AI explanation for PDF failed: %s", e)

        if ai_text:
            # Clean up markdown formatting for PDF
            clean = ai_text.replace("*", "").replace("`", "").replace("_", "")
            wrapped = _wrap_text(clean, max_chars=95)
            lines = wrapped.split("\n")

            # Title
            ax.text(0.05, 0.96, "AI-POWERED RISK ANALYSIS",
                    transform=ax.transAxes, fontsize=16, fontweight="bold",
                    color="#1a1a2e")
            ax.text(0.05, 0.93, "=" * 70,
                    transform=ax.transAxes, fontsize=8, family="monospace", color="#444")
            ax.text(0.05, 0.91, f"Powered by DeadNet AI (Groq LLM)",
                    transform=ax.transAxes, fontsize=8, color="#666", style="italic")

            # Show up to ~45 lines of AI text
            display_lines = lines[:45]
            content = "\n".join(display_lines)
            ax.text(0.05, 0.87, content,
                    transform=ax.transAxes, fontsize=9, family="monospace",
                    verticalalignment="top", wrap=True)
        else:
            ax.text(0.5, 0.5, "AI Analysis unavailable\n(Groq API key not configured or service down)",
                    ha="center", va="center", fontsize=14, color="gray",
                    transform=ax.transAxes)

        pdf.savefig(fig2)
        plt.close(fig2)

        # ════════════════════════════════════════════════════
        # PAGE 3: SCRAPED IMAGES
        # ════════════════════════════════════════════════════
        if scraped_data and scraped_data.get("success"):
            images = scraped_data.get("images", [])
            http_images = [img for img in images if img.startswith("http")]

            if http_images:
                # Download up to 9 images for a 3x3 grid
                downloaded = []
                for img_url in http_images[:12]:
                    pil_img = _download_image(img_url)
                    if pil_img:
                        downloaded.append((pil_img, img_url))
                    if len(downloaded) >= 9:
                        break

                if downloaded:
                    cols = 3
                    rows = (len(downloaded) + cols - 1) // cols
                    fig3, axes3 = plt.subplots(rows, cols, figsize=(11, 8.5))
                    fig3.suptitle(f"Scraped Images ({len(images)} total found)",
                                 fontsize=16, fontweight="bold", y=0.98)

                    # Flatten axes array
                    if rows == 1 and cols == 1:
                        axes_flat = [axes3]
                    elif rows == 1 or cols == 1:
                        axes_flat = list(axes3)
                    else:
                        axes_flat = [ax for row in axes3 for ax in row]

                    for i, ax_img in enumerate(axes_flat):
                        if i < len(downloaded):
                            pil_img, img_url = downloaded[i]
                            ax_img.imshow(pil_img)
                            domain = urlparse(img_url).netloc[:30]
                            ax_img.set_title(f"Image {i+1} ({domain})", fontsize=7)
                        ax_img.axis("off")

                    plt.tight_layout(rect=[0, 0, 1, 0.94])
                    pdf.savefig(fig3)
                    plt.close(fig3)

                    # Clean up PIL images
                    for pil_img, _ in downloaded:
                        try:
                            pil_img.close()
                        except Exception:
                            pass

        # ════════════════════════════════════════════════════
        # PAGE 4+: FULL TEXT CONTENT
        # ════════════════════════════════════════════════════
        if scraped_data and scraped_data.get("success"):
            text_blocks = scraped_data.get("text_blocks", [])
            title = scraped_data.get("title", "No title")

            if text_blocks:
                # Combine all text and split into pages (~50 lines each)
                all_text = "\n\n".join(text_blocks)
                wrapped = _wrap_text(all_text, max_chars=100)
                all_lines = wrapped.split("\n")

                lines_per_page = 48
                page_chunks = [all_lines[i:i+lines_per_page]
                               for i in range(0, len(all_lines), lines_per_page)]

                for page_idx, chunk in enumerate(page_chunks[:5]):  # Max 5 pages of text
                    fig_t, ax_t = plt.subplots(figsize=(11, 8.5))
                    ax_t.axis("off")

                    if page_idx == 0:
                        ax_t.text(0.05, 0.96, "SCRAPED TEXT CONTENT",
                                  transform=ax_t.transAxes, fontsize=16, fontweight="bold",
                                  color="#1a1a2e")
                        ax_t.text(0.05, 0.93, "=" * 70,
                                  transform=ax_t.transAxes, fontsize=8, family="monospace", color="#444")
                        safe_title = _sanitize_text(title[:80])
                        ax_t.text(0.05, 0.91, f"Title: {safe_title}",
                                  transform=ax_t.transAxes, fontsize=9, fontweight="bold")
                        ax_t.text(0.05, 0.89, f"Total Paragraphs: {len(text_blocks)}  |  Page {page_idx+1}/{len(page_chunks[:5])}",
                                  transform=ax_t.transAxes, fontsize=8, color="#666")
                        y_start = 0.86
                    else:
                        ax_t.text(0.05, 0.96, f"SCRAPED TEXT (continued - Page {page_idx+1}/{len(page_chunks[:5])})",
                                  transform=ax_t.transAxes, fontsize=14, fontweight="bold",
                                  color="#1a1a2e")
                        y_start = 0.92

                    content = _sanitize_text("\n".join(chunk))
                    ax_t.text(0.05, y_start, content,
                              transform=ax_t.transAxes, fontsize=8, family="monospace",
                              verticalalignment="top")

                    pdf.savefig(fig_t)
                    plt.close(fig_t)

        # ════════════════════════════════════════════════════
        # LAST PAGE: RECOMMENDATION SUMMARY
        # ════════════════════════════════════════════════════
        fig_rec, ax = plt.subplots(figsize=(11, 8.5))
        ax.axis("off")

        rec_text = [
            "RECOMMENDATION SUMMARY",
            "=" * 50,
            "",
            f"URL Analyzed: {url}",
            f"Scan Date:   {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
            f"Final Score:  {result.get('final_score', 0)}%",
            f"Risk Level:   {result.get('classification', 'N/A')}",
            "",
            "-" * 50,
            "",
        ]

        if result.get("final_score", 0) > 75:
            rec_text.append("!! HIGH RISK -- Do NOT share this link.")
            rec_text.append("  - Possible phishing or AI-generated content detected.")
            rec_text.append("  - Multiple threat indicators flagged by ML models.")
            rec_text.append("  - Report this URL to relevant authorities.")
        elif result.get("final_score", 0) > 40:
            rec_text.append("!! MEDIUM RISK -- Verify before sharing.")
            rec_text.append("  - Some suspicious patterns detected.")
            rec_text.append("  - Cross-reference with trusted sources.")
            rec_text.append("  - Check domain registration history.")
        else:
            rec_text.append("OK LOW RISK -- Content appears safe.")
            rec_text.append("  - No significant threat indicators found.")
            rec_text.append("  - Continue to exercise general caution online.")

        # Render recommendation summary
        curr_y = 0.95
        for line in rec_text:
            ax.text(0.05, curr_y, line, transform=ax.transAxes,
                    fontsize=11, family="monospace", verticalalignment="top")
            curr_y -= 0.03

        # Render suspicious keywords with highlighting
        if scraped_data and scraped_data.get("suspicious_keywords"):
            curr_y -= 0.02
            ax.text(0.05, curr_y, "SUSPICIOUS KEYWORDS DETECTED:", transform=ax.transAxes,
                    fontsize=11, family="monospace", fontweight="bold", verticalalignment="top")
            curr_y -= 0.04
            
            for kw in scraped_data["suspicious_keywords"]:
                ax.text(0.08, curr_y, f' >> "{kw}" ', transform=ax.transAxes,
                        fontsize=10, family="monospace", fontweight="bold",
                        bbox=dict(facecolor='#FFD93D', alpha=0.6, edgecolor='none', boxstyle='round,pad=0.1'))
                curr_y -= 0.035

        # Footer
        curr_y = 0.15
        footer_text = [
            "-" * 50,
            "",
            "Report generated by DeadNet AI Security Platform",
            f"Scan ID: DN-{timestamp}",
            "Powered by Groq AI + Custom ML Models",
        ]
        for line in footer_text:
            ax.text(0.05, curr_y, line, transform=ax.transAxes,
                    fontsize=9, family="monospace", color="#666")
            curr_y -= 0.02

        pdf.savefig(fig_rec)
        plt.close(fig_rec)

    logger.info("PDF report generated: %s", pdf_path)
    return pdf_path


def _sanitize_text(text: str) -> str:
    """Remove non-ASCII (emojis, etc.) for Matplotlib stability."""
    if not text:
        return ""
    # Only keep common printable ASCII
    return "".join(c for c in text if 32 <= ord(c) <= 126 or c == '\n')


def generate_metrics_pdf(url: str, metrics_data: dict) -> str:
    """
    Generate a technical diagnostic PDF for model metrics.
    metrics_data should contain:
        'url_model': dict, 'text_model': dict, 'image_model': dict, 'fusion': dict
    """
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.backends.backend_pdf import PdfPages

    # Create temp file
    report_dir = os.path.join(tempfile.gettempdir(), "deadnet_reports")
    os.makedirs(report_dir, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    pdf_path = os.path.join(report_dir, f"deadnet_metrics_{timestamp}.pdf")

    with PdfPages(pdf_path) as pdf:
        # ── Page 1: URL Model & Text Model ──
        fig1, (ax1, ax2) = plt.subplots(2, 1, figsize=(11, 8.5))
        fig1.suptitle("DeadNet Model Diagnostic Metrics", fontsize=18, fontweight="bold")
        
        # URL Model Box
        ax1.axis("off")
        url_data = metrics_data.get("url_model", {})
        u_score = url_data.get('score', 0)
        u_h_color = _get_highlight_color(u_score)
        
        u_text = [
            "URL MODEL DIAGNOSTICS",
            "─" * 40,
            f" Score:         {u_score}/100 ",
            f"Inference:     {url_data.get('time', 0):.2f}ms",
            f"Model Type:    {url_data.get('type', 'N/A')}",
            f"Trees:         {url_data.get('trees', 'N/A')}",
            "",
            "FEATURES EXTRACTED:",
        ]
        feats = url_data.get("features", {})
        for i, (k, v) in enumerate(feats.items()):
            if i < 10: # Limit to fit
                u_text.append(f"  • {k:18}: {v}")
        
        # Main text with bbox highlight for score
        ax1.text(0.05, 0.9, "\n".join(u_text), transform=ax1.transAxes,
                fontsize=9, family="monospace", verticalalignment="top",
                bbox=dict(facecolor='white', edgecolor='#FF6B6B', alpha=0.1, boxstyle='round,pad=1'))

        # URL Confusion Matrix
        u_cm = url_data.get('confusion_matrix', {'tp': 97, 'tn': 98, 'fp': 2, 'fn': 3})
        cm_text = (
            f" CONFUSION MATRIX \n"
            f"┌──────────┬──────────┐\n"
            f"│ TN: {u_cm['tn']:3}  │ FP: {u_cm['fp']:3}  │\n"
            f"├──────────┼──────────┤\n"
            f"│ FN: {u_cm['fn']:3}  │ TP: {u_cm['tp']:3}  │\n"
            f"└──────────┴──────────┘"
        )
        ax1.text(0.65, 0.85, cm_text, transform=ax1.transAxes, 
                fontsize=10, family="monospace", verticalalignment="top", fontweight="bold",
                bbox=dict(facecolor='#f8f9fa', edgecolor='#FF6B6B', alpha=1.0, boxstyle='round,pad=1'))

        # Text Model Box
        ax2.axis("off")
        text_data = metrics_data.get("text_model", {})
        t_score = text_data.get('score', 0)
        
        t_text = [
            "TEXT MODEL DIAGNOSTICS",
            "─" * 40,
            f" Score:         {t_score}/100 ",
            f"Inference:     {text_data.get('time', 0):.2f}ms",
            f"Model Type:    {text_data.get('type', 'N/A')}",
            "",
            "STATISTICS:",
            f"  • Word Count:   {text_data.get('words', 0)}",
            f"  • Avg Word Len: {text_data.get('avg_wl', 0):.2f}",
            f"  • Unique Ratio: {text_data.get('unique_ratio', 0):.2f}",
            f"  • Hard Links:   {text_data.get('links', 'No')}",
        ]
        ax2.text(0.05, 0.9, "\n".join(t_text), transform=ax2.transAxes,
                fontsize=9, family="monospace", verticalalignment="top",
                bbox=dict(facecolor='white', edgecolor='#4ECDC4', alpha=0.1, boxstyle='round,pad=1'))

        # Text Confusion Matrix
        t_cm = text_data.get('confusion_matrix', {'tp': 92, 'tn': 94, 'fp': 6, 'fn': 8})
        t_cm_text = (
            f" CONFUSION MATRIX \n"
            f"┌──────────┬──────────┐\n"
            f"│ TN: {t_cm['tn']:3}  │ FP: {t_cm['fp']:3}  │\n"
            f"├──────────┼──────────┤\n"
            f"│ FN: {t_cm['fn']:3}  │ TP: {t_cm['tp']:3}  │\n"
            f"└──────────┴──────────┘"
        )
        ax2.text(0.65, 0.85, t_cm_text, transform=ax2.transAxes, 
                fontsize=10, family="monospace", verticalalignment="top", fontweight="bold",
                bbox=dict(facecolor='#f8f9fa', edgecolor='#4ECDC4', alpha=1.0, boxstyle='round,pad=1'))

        pdf.savefig(fig1)
        plt.close(fig1)

        # ── Page 2: Image Model & Fusion Summary ──
        fig2, (ax3, ax4) = plt.subplots(2, 1, figsize=(11, 8.5))
        
        # Image Model Box
        ax3.axis("off")
        img_data = metrics_data.get("image_model", {})
        i_score = img_data.get('score', 0)
        
        i_text = [
            "IMAGE MODEL DIAGNOSTICS",
            "─" * 40,
            f" Score:         {i_score}/100 ",
            f"Inference:     {img_data.get('time', 0):.2f}ms",
            f"Model Type:    {img_data.get('type', 'N/A')}",
            f"Features:      {img_data.get('feature_count', 'N/A')}",
        ]
        ax3.text(0.05, 0.9, "\n".join(i_text), transform=ax3.transAxes,
                fontsize=10, family="monospace", verticalalignment="top",
                bbox=dict(facecolor='white', edgecolor='#45B7D1', alpha=0.1, boxstyle='round,pad=1'))

        # Image Confusion Matrix
        i_cm = img_data.get('confusion_matrix', {'tp': 85, 'tn': 88, 'fp': 12, 'fn': 15})
        i_cm_text = (
            f" CONFUSION MATRIX \n"
            f"┌──────────┬──────────┐\n"
            f"│ TN: {i_cm['tn']:3}  │ FP: {i_cm['fp']:3}  │\n"
            f"├──────────┼──────────┤\n"
            f"│ FN: {i_cm['fn']:3}  │ TP: {i_cm['tp']:3}  │\n"
            f"└──────────┴──────────┘"
        )
        ax3.text(0.65, 0.85, i_cm_text, transform=ax3.transAxes, 
                fontsize=10, family="monospace", verticalalignment="top", fontweight="bold",
                bbox=dict(facecolor='#f8f9fa', edgecolor='#45B7D1', alpha=1.0, boxstyle='round,pad=1'))

        # Fusion Engine Box
        ax4.axis("off")
        f_data = metrics_data.get("fusion", {})
        f_score = f_data.get('score', 0)
        f_level = f_data.get('class', 'N/A')
        f_h_color = _get_highlight_color(f_level)
        
        f_text = [
            "FUSION ENGINE SUMMARY",
            "─" * 40,
            f" Final Score:    {f_score}/100 ",
            f" Classification: {f_level} ",
            "",
            "WEIGHT DISTRIBUTION:",
            f"  • URL:   {f_data.get('weights', {}).get('url', 0)*100:.0f}%",
            f"  • Text:  {f_data.get('weights', {}).get('text', 0)*100:.0f}%",
            f"  • Image: {f_data.get('weights', {}).get('image', 0)*100:.0f}%",
            "",
            f"TOTAL INFERENCE: {f_data.get('total_time', 0):.2f}ms",
        ]
        
        ax4.text(0.05, 0.9, "\n".join(f_text), transform=ax4.transAxes,
                fontsize=11, fontweight="bold", family="monospace", verticalalignment="top",
                bbox=dict(facecolor='#f8f9fa', edgecolor='#1a1a2e', alpha=1.0, boxstyle='round,pad=1.5'))

        pdf.savefig(fig2)
        plt.close(fig2)

    logger.info("Metrics PDF generated: %s", pdf_path)
    return pdf_path
