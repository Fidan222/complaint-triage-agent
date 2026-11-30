import os
import re
import numpy as np
from datasets import load_dataset

ds = load_dataset("aciborowska/customers-complaints", split="train")
TEXTS = ds["Consumer_complaint_narrative"]
PRODUCTS = ds["Product"]

# Embeddings: each complaint becomes a list of numbers. Similar meaning = similar numbers.
MODEL_NAME = "BAAI/bge-small-en-v1.5"
EMBEDDINGS_FILE = os.path.join(os.path.dirname(__file__), "embeddings.npz")
EMBED_CHARS = 1000  # only the first 1000 characters of each complaint are embedded

_cache = {}  # the model and the saved vectors are loaded once, on first search


def embed(texts):
    """Turn a list of texts into normalized vectors (shape: number of texts x 384)."""
    if "model" not in _cache:
        from fastembed import TextEmbedding  # imported here so the app starts fast
        _cache["model"] = TextEmbedding(MODEL_NAME)
    vectors = np.array(list(_cache["model"].embed([t[:EMBED_CHARS] for t in texts])), dtype=np.float32)
    return vectors / np.linalg.norm(vectors, axis=1, keepdims=True)


def _saved_index():
    """Load the precomputed vectors (made by build_embeddings.py)."""
    if "vectors" not in _cache:
        data = np.load(EMBEDDINGS_FILE)
        _cache["vectors"] = data["vectors"].astype(np.float32)
        _cache["indices"] = data["indices"]
    return _cache["vectors"], _cache["indices"]


def find_similar_complaints(text):
    """Return the 3 saved complaints whose meaning is closest to `text`."""
    if not text or not text.strip():
        return []  # nothing to compare (an empty text would give a broken vector)
    vectors, indices = _saved_index()
    scores = vectors @ embed([text])[0]  # cosine similarity, because all vectors are normalized

    results = []
    for pos in np.argsort(scores)[::-1]:
        i = int(indices[pos])
        if TEXTS[i] == text:
            continue  # skip the exact same complaint
        results.append({
            "product": PRODUCTS[i],
            "text": TEXTS[i][:200],
            "similarity": round(float(scores[pos]), 3),
        })
        if len(results) == 3:
            break
    return results


# Words that make a complaint risky. If any match, the complaint is high risk.
RISK_RULES = {
    "fraud": ["fraud", "scam", "stole", "identity theft", "unauthorized", "hacked", "phishing"],
    "elderly": ["elderly", "senior", "retired", "my mother", "my father", "grandmother", "grandfather", "dementia"],
    "legal threat": ["lawyer", "attorney", "lawsuit", "sue ", "court", "legal action", "cfpb", "regulator"],
}
LARGE_MONEY = 1000  # dollar amounts at or above this count as "large money"


def check_bank_rules(text):
    """Check a complaint against simple risk rules. Returns the flags and a risk level."""
    lower = text.lower()
    flags = []
    for name, keywords in RISK_RULES.items():
        if any(k in lower for k in keywords):
            flags.append(name)

    # Look for dollar amounts like $5,000 or $1200.50.
    amounts = re.findall(r"\$\s?(\d[\d,]*)", text)
    if any(int(a.replace(",", "") or 0) >= LARGE_MONEY for a in amounts):
        flags.append("large money")

    return {"flags": flags, "risk_level": "high" if flags else "low"}


def send_to_human(reason):
    """Send the complaint to a human reviewer. (Simulated: it only returns a confirmation.)"""
    return {"status": "sent to human reviewer", "reason": reason}


def draft_reply(text):
    """Wrap the reply text Claude wrote with a standard greeting and sign-off."""
    return {
        "draft": f"Dear Customer,\n\n{text.strip()}\n\nSincerely,\nCustomer Support Team"
    }


if __name__ == "__main__":
    q = "I was charged an overdraft fee on my checking account even though I had enough money."
    print("QUERY:", q, "\n")
    for r in find_similar_complaints(q):
        print(f"[similarity {r['similarity']}] {r['product']}")
        print("   ", r["text"], "\n")

    print("RULES, fraud + large money:",
          check_bank_rules("Someone stole my card and took $5,000 from my account."))
    print("RULES, plain:", check_bank_rules("My statement arrived late."))
    print("SEND:", send_to_human("Possible fraud, large amount"))
    print("DRAFT:", draft_reply("We are sorry about this and are looking into it."))
