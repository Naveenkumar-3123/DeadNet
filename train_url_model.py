"""
Train URL phishing detection model using the ealvaradob/phishing-dataset.
Extracts URL features and trains a RandomForest classifier.
Saves model to app/models/url_model.pkl

Run: python train_url_model.py
"""

import os
import re
import joblib
import pandas as pd
import numpy as np
from urllib.parse import urlparse
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report, accuracy_score
from datasets import load_dataset


# ── Feature extraction ──────────────────────────────────────────────

RISKY_TLDS = {"tk", "ml", "ga", "cf", "gq", "xyz", "top", "buzz", "club", "work", "info"}


def extract_url_features(url: str) -> dict:
    """Extract numerical features from a URL string."""
    full = str(url).strip()

    # Best-effort parse; some entries may be HTML or malformed
    try:
        parsed = urlparse(full if full.startswith("http") else f"http://{full}")
        hostname = parsed.hostname or ""
        path = parsed.path or ""
        query = parsed.query or ""
    except Exception:
        hostname = ""
        path = ""
        query = ""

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
        "has_https": int(full.lower().startswith("https")),
        "has_ip": int(bool(re.search(r"\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}", full))),
        "num_subdomains": max(len(hostname.split(".")) - 2, 0) if hostname else 0,
        "tld_risk": int(hostname.split(".")[-1] in RISKY_TLDS) if hostname and "." in hostname else 0,
        "digit_ratio": sum(c.isdigit() for c in full) / max(len(full), 1),
        "query_length": len(query),
    }


FEATURE_COLUMNS = list(extract_url_features("http://example.com").keys())


# ── Main ────────────────────────────────────────────────────────────

def main():
    print("Loading phishing dataset from HuggingFace...")
    dataset = load_dataset("ealvaradob/phishing-dataset")
    df = dataset["train"].to_pandas()

    print(f"Dataset loaded: {len(df)} rows")
    print(f"Columns: {list(df.columns)}")

    # The dataset has 'text' (URL/content) and 'label' (0=safe, 1=phishing)
    url_col = "text"
    label_col = "label"

    print(f"Using URL column: '{url_col}', Label column: '{label_col}'")
    print(f"Label distribution:\n{df[label_col].value_counts()}")

    # Extract features with error handling for malformed entries
    print("\nExtracting URL features...")
    feature_rows = []
    valid_labels = []
    skipped = 0

    for idx, row in df.iterrows():
        try:
            feats = extract_url_features(str(row[url_col]))
            feature_rows.append(feats)
            valid_labels.append(int(row[label_col]))
        except Exception:
            skipped += 1
            continue

    print(f"Extracted features from {len(feature_rows)} rows (skipped {skipped})")

    feature_df = pd.DataFrame(feature_rows)
    labels = pd.Series(valid_labels)

    print(f"Binary label distribution: {dict(labels.value_counts())}")

    # Split and train
    X_train, X_test, y_train, y_test = train_test_split(
        feature_df, labels, test_size=0.2, random_state=42, stratify=labels
    )

    print(f"\nTraining GradientBoostingClassifier on {len(X_train)} samples...")
    from sklearn.ensemble import GradientBoostingClassifier
    from sklearn.preprocessing import StandardScaler
    from sklearn.pipeline import Pipeline

    # Create a pipeline with scaling and gradient boosting
    model_pipeline = Pipeline([
        ('scaler', StandardScaler()),
        ('clf', GradientBoostingClassifier(
            n_estimators=100,
            learning_rate=0.1,
            max_depth=5,
            random_state=42
        ))
    ])
    
    model_pipeline.fit(X_train, y_train)

    # Evaluate
    y_pred = model_pipeline.predict(X_test)
    accuracy = accuracy_score(y_test, y_pred)
    print(f"\nTest Accuracy: {accuracy:.4f}")
    print("\nClassification Report:")
    print(classification_report(y_test, y_pred))

    # Feature importance from the classifier step
    clf = model_pipeline.named_steps['clf']
    importances = sorted(
        zip(FEATURE_COLUMNS, clf.feature_importances_),
        key=lambda x: x[1], reverse=True,
    )
    print("Top features:")
    for name, imp in importances[:8]:
        print(f"  {name}: {imp:.4f}")

    # Save the entire pipeline (including scaler)
    model_path = os.path.join("app", "models", "url_model.pkl")
    joblib.dump({"model": model_pipeline, "features": FEATURE_COLUMNS}, model_path)
    print(f"\n✅ Model pipeline saved to {model_path}")


if __name__ == "__main__":
    main()
