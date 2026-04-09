"""
Download the phishing dataset from HuggingFace.
Install first: python -m pip install datasets==2.18.0
"""

from datasets import load_dataset

if __name__ == "__main__":
    print("Downloading phishing dataset from HuggingFace...")
    dataset = load_dataset("ealvaradob/phishing-dataset")

    print("\nDataset info:")
    print(dataset)

    print("\nFirst row:")
    print(dataset["train"][0])

    print("\nDone! Dataset ready for training.")
