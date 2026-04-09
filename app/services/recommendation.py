def generate_recommendation(final_score: float) -> str:
    if final_score > 75:
        return "Avoid sharing this link. Possible phishing or AI-generated content."
    elif final_score > 40:
        return "Verify source before sharing."
    else:
        return "Content appears safe."
