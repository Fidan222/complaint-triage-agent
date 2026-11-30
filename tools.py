import re
from datasets import load_dataset

ds = load_dataset("aciborowska/customers-complaints", split="train")

# Common words that appear in almost every complaint, so they don't help matching.
STOP_WORDS = {
    "the", "and", "that", "this", "with", "have", "they", "for", "was", "were",
    "from", "not", "but", "are", "had", "has", "been", "their", "them", "you",
    "your", "she", "her", "his", "him", "would", "could", "about", "which",
    "when", "what", "there", "then", "than", "also", "into", "out", "all",
}


def to_words(text):
    """Turn text into a set of lowercase words, without short or common words."""
    words = re.findall(r"[a-z]+", text.lower())
    # Skip short words, common words, and "xxxx" (the dataset hides private info as XXXX).
    return {w for w in words if len(w) > 2 and w not in STOP_WORDS and set(w) != {"x"}}


# Build the word set for every complaint once, so each search is fast.
TEXTS = ds["Consumer_complaint_narrative"]
PRODUCTS = ds["Product"]
WORD_SETS = [to_words(t) for t in TEXTS]


def find_similar_complaints(text):
    """Return the 3 complaints that share the most words with `text`."""
    query = to_words(text)
    scores = []
    for i, words in enumerate(WORD_SETS):
        if TEXTS[i] == text:
            continue  # skip the exact same complaint
        scores.append((len(query & words), i))
    scores.sort(reverse=True)

    results = []
    for score, i in scores[:3]:
        results.append({
            "product": PRODUCTS[i],
            "text": TEXTS[i][:200],
            "shared_words": score,
        })
    return results


if __name__ == "__main__":
    complaint = TEXTS[0]
    print("QUERY:", PRODUCTS[0], "|", complaint[:200], "\n")
    for r in find_similar_complaints(complaint):
        print(f"[{r['shared_words']} shared words] {r['product']}")
        print("   ", r["text"], "\n")
