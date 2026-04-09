"""
Train text bot-detection model on the Reddit Dead Internet dataset.
Uses features from the CSV to classify bot vs human.
Saves model to app/models/text_model.pkl

Run: python train_text_model.py
"""

import os
import joblib
import pandas as pd
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report, accuracy_score


FEATURE_COLUMNS = [
    "account_age_days",
    "user_karma",
    "reply_delay_seconds",
    "sentiment_score",
    "avg_word_length",
    "contains_links",
]


def main():
    csv_path = "reddit_dead_internet_analysis_2026.csv"
    print(f"Loading dataset from {csv_path}...")
    df = pd.read_csv(csv_path)

    print(f"Dataset loaded: {len(df)} rows, {len(df.columns)} columns")
    print(f"Columns: {list(df.columns)}")
    print(f"\nBot distribution:\n{df['is_bot_flag'].value_counts()}")

    # Prepare features
    X = df[FEATURE_COLUMNS].copy()

    # Convert boolean columns
    X["contains_links"] = X["contains_links"].map({"True": 1, "False": 0, True: 1, False: 0}).fillna(0).astype(int)

    # Fill NAs
    X = X.fillna(0)

    # Labels
    y = df["is_bot_flag"].map({"True": 1, "False": 0, True: 1, False: 0}).fillna(0).astype(int)

    print(f"\nFeature matrix shape: {X.shape}")
    print(f"Binary label distribution: {dict(y.value_counts())}")

    # Split
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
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
    print("Feature importances:")
    for name, imp in importances:
        print(f"  {name}: {imp:.4f}")

    # Save the entire pipeline (including scaler)
    model_path = os.path.join("app", "models", "text_model.pkl")
    joblib.dump({"model": model_pipeline, "features": FEATURE_COLUMNS}, model_path)
    print(f"\n✅ Model pipeline saved to {model_path}")


if __name__ == "__main__":
    main()
