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
    complaint = TEXTS[0]
    print("QUERY:", PRODUCTS[0], "|", complaint[:200], "\n")
    for r in find_similar_complaints(complaint):
        print(f"[{r['shared_words']} shared words] {r['product']}")
        print("   ", r["text"], "\n")

    print("RULES, fraud + large money:",
          check_bank_rules("Someone stole my card and took $5,000 from my account."))
    print("RULES, plain:", check_bank_rules("My statement arrived late."))
    print("SEND:", send_to_human("Possible fraud, large amount"))
    print("DRAFT:", draft_reply("We are sorry about this and are looking into it."))
