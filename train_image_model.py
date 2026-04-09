"""
Train image AI-detection model.

Uses two data sources:
  - CIFAR-10 (downloaded directly via tarball — no torch needed)  → label 0 (REAL images)
  - archive.zip / AiArtData → label 1 (AI-GENERATED images)

Extracts simple statistical image features and trains a RandomForest.
Saves model to app/models/image_model.pkl

Run: python train_image_model.py
"""

import os
import zipfile
import io
import pickle
import tarfile
import urllib.request
import joblib
import numpy as np
from PIL import Image
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report, accuracy_score


def extract_image_features(img: Image.Image) -> list:
    """Extract advanced statistical, frequency, and texture features."""
    img = img.convert("RGB").resize((64, 64))
    arr = np.array(img, dtype=np.float32) / 255.0

    features = []

    # 1. Per-channel basic stats (R, G, B)
    for c in range(3):
        channel = arr[:, :, c]
        features.extend([
            float(channel.mean()),
            float(channel.std()),
            float(np.median(channel)),
        ])

    # 2. Frequency Analysis (FFT) - AI images often have periodic high-freq noise
    gray = arr.mean(axis=2)
    f_transform = np.fft.fft2(gray - gray.mean())
    f_shift = np.fft.fftshift(f_transform)
    magnitude_spectrum = np.log(np.abs(f_shift) + 1)
    
    # Extract stats from frequency spectrum
    features.extend([
        float(magnitude_spectrum.mean()),
        float(magnitude_spectrum.std()),
        float(np.percentile(magnitude_spectrum, 90)), # High freq energy
    ])

    # 3. Edge & Texture stats
    dx = np.diff(gray, axis=1)
    dy = np.diff(gray, axis=0)
    features.extend([
        float(np.abs(dx).mean()),
        float(np.abs(dy).mean()),
        float(np.abs(dx).std()),
        float(np.abs(dy).std()),
    ])

    # 4. Local Texture: Variance in 8x8 patches
    patch_vars = []
    for i in range(0, 64, 8):
        for j in range(0, 64, 8):
            patch = gray[i:i+8, j:j+8]
            patch_vars.append(patch.var())
    features.append(float(np.mean(patch_vars)))
    features.append(float(np.std(patch_vars)))

    # 5. Color Diversity & Channel Correlation
    features.append(float(arr.std(axis=(0, 1)).mean()))
    
    # Simple correlation between R and G channels
    rg_corr = np.corrcoef(arr[:,:,0].flatten(), arr[:,:,1].flatten())[0,1]
    features.append(float(rg_corr if not np.isnan(rg_corr) else 0))

    return features

    return features


NUM_FEATURES = len(extract_image_features(Image.new("RGB", (64, 64))))

CIFAR10_URL = "https://www.cs.toronto.edu/~kriz/cifar-10-python.tar.gz"
CIFAR10_DIR = "./data/cifar-10-batches-py"
CIFAR10_TAR = "./data/cifar-10-python.tar.gz"


def download_cifar10():
    """Download and extract CIFAR-10 dataset directly (no torch required)."""
    os.makedirs("./data", exist_ok=True)

    if not os.path.exists(CIFAR10_DIR):
        if not os.path.exists(CIFAR10_TAR):
            print("  Downloading CIFAR-10 (~170MB)...")
            urllib.request.urlretrieve(CIFAR10_URL, CIFAR10_TAR)
            print("  Download complete.")

        print("  Extracting CIFAR-10...")
        with tarfile.open(CIFAR10_TAR, "r:gz") as tar:
            tar.extractall("./data")
        print("  Extraction complete.")
    else:
        print("  CIFAR-10 already exists locally.")


def load_cifar10_batch(batch_file):
    """Load a single CIFAR-10 batch file."""
    with open(batch_file, "rb") as f:
        batch = pickle.load(f, encoding="bytes")
    images = batch[b"data"]      # (10000, 3072) — 32x32x3 flattened
    labels = batch[b"labels"]
    return images, labels


def load_cifar10_samples(max_samples=600):
    """Load CIFAR-10 real images by downloading the tarball directly."""
    print("  Loading CIFAR-10 (direct download — no torch)...")
    download_cifar10()

    # Load first two batches (20000 images)
    all_images = []
    for i in range(1, 3):
        batch_path = os.path.join(CIFAR10_DIR, f"data_batch_{i}")
        images, _ = load_cifar10_batch(batch_path)
        all_images.append(images)

    all_images = np.vstack(all_images)

    # Sample a subset
    rng = np.random.RandomState(42)
    indices = rng.choice(len(all_images), size=min(max_samples, len(all_images)), replace=False)

    features_list = []
    count = 0
    for idx in indices:
        # Reshape from flat (3072,) to (32, 32, 3)
        raw = all_images[idx].reshape(3, 32, 32).transpose(1, 2, 0)
        img = Image.fromarray(raw.astype(np.uint8))
        try:
            feats = extract_image_features(img)
            features_list.append(feats)
            count += 1
        except Exception:
            continue

    print(f"  Extracted features from {count} CIFAR-10 (real) images")
    return features_list


def load_ai_art_samples(zip_path="archive.zip", max_samples=600):
    """Load AI art images from archive.zip."""
    print(f"  Extracting AI art from {zip_path}...")

    features_list = []
    count = 0

    with zipfile.ZipFile(zip_path, "r") as zf:
        image_files = [
            n for n in zf.namelist()
            if n.lower().endswith((".jpg", ".jpeg", ".png", ".webp"))
            and not n.startswith("__MACOSX")
        ]

        # Sample subset
        rng = np.random.RandomState(42)
        sampled = rng.choice(image_files, size=min(max_samples, len(image_files)), replace=False)

        for fname in sampled:
            try:
                data = zf.read(fname)
                img = Image.open(io.BytesIO(data))
                feats = extract_image_features(img)
                features_list.append(feats)
                count += 1
            except Exception:
                continue

    print(f"  Extracted features from {count} AI art (synthetic) images")
    return features_list


def main():
    print("=" * 50)
    print("Image Model Training: Real (CIFAR-10) vs AI Art")
    print("=" * 50)

    # Load real images (label 0)
    print("\n[1/3] Loading REAL images (CIFAR-10)...")
    real_features = load_cifar10_samples(max_samples=600)

    # Load AI images (label 1)
    print("\n[2/3] Loading AI-GENERATED images (archive.zip)...")
    ai_features = load_ai_art_samples(max_samples=600)

    # Build dataset
    X_real = np.array(real_features)
    X_ai = np.array(ai_features)

    X = np.vstack([X_real, X_ai])
    y = np.concatenate([np.zeros(len(X_real)), np.ones(len(X_ai))])

    print(f"\nTotal samples: {len(X)} (Real: {len(X_real)}, AI: {len(X_ai)})")

    # Split
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )

    # Train
    print(f"\n[3/3] Training GradientBoostingClassifier on {len(X_train)} samples...")
    from sklearn.ensemble import GradientBoostingClassifier
    from sklearn.preprocessing import StandardScaler
    from sklearn.pipeline import Pipeline

    # Create a pipeline with scaling and gradient boosting
    model_pipeline = Pipeline([
        ('scaler', StandardScaler()),
        ('clf', GradientBoostingClassifier(
            n_estimators=150,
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
    print(classification_report(y_test, y_pred, target_names=["Real", "AI-Generated"]))

    # Save
    model_path = os.path.join("app", "models", "image_model.pkl")
    joblib.dump({"model": model_pipeline, "num_features": NUM_FEATURES}, model_path)
    print(f"\n✅ Model pipeline saved to {model_path}")


if __name__ == "__main__":
    main()
