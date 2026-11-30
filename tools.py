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


# Patterns that make a complaint risky. If any match, the complaint is high risk.
# They are regular expressions. \b means "word edge", so "sue" does not match inside "issue".
RISK_RULES = {
    # Fraud means money was actually lost or taken. The bare words "fraud", "identity theft"
    # and "unauthorized" are NOT enough: credit-report disputes use them as the topic.
    "fraud": [
        r"\bscam", r"\bstole", r"\bstolen", r"\bhack", r"\bphishing",
        r"\bunauthori[sz]ed (?:transaction|charge|withdrawal|transfer|debit|purchase|payment)",
        r"\bfraudulent (?:transaction|charge|withdrawal|transfer|debit|purchase|payment)",
    ],
    "elderly": [r"elderly", r"senior", r"retired", r"my mother", r"my father",
                r"grandmother", r"grandfather", r"dementia"],
    # "court judgment" is ignored: customers often write "I have no court judgment".
    "legal threat": [r"\blawyer", r"\battorney", r"\blawsuit", r"\bsue\b", r"\bcourt\b(?!\s+judg)",
                     r"legal action", r"\bcfpb\b", r"\bregulator"],
}
LARGE_MONEY = 1000  # dollar amounts at or above this count as "large money"...
# ...but only when a word about losing or being charged money is close to the amount.
LOSS_WORDS = re.compile(
    r"stole|stolen|scam|\blost\b|\bloss\b|charged|withdr[ae]w|taken|\btook\b|drained|"
    r"missing|fraudulent|unauthori[sz]ed|debited|deducted|overdraft|refund"
)
LOSS_WINDOW = 80  # characters to look at on each side of the amount


def check_bank_rules(text):
    """Check a complaint against simple risk rules. Returns the flags and a risk level."""
    lower = text.lower()
    flags = []
    for name, patterns in RISK_RULES.items():
        if any(re.search(p, lower) for p in patterns):
            flags.append(name)

    # Look for dollar amounts like $5,000 or $1200.50 with a loss word nearby.
    for m in re.finditer(r"\$\s?(\d[\d,]*)", text):
        if int(m.group(1).replace(",", "") or 0) < LARGE_MONEY:
            continue
        nearby = lower[max(0, m.start() - LOSS_WINDOW): m.end() + LOSS_WINDOW]
        if LOSS_WORDS.search(nearby):
            flags.append("large money")
            break

    return {"flags": flags, "risk_level": "high" if flags else "low"}


def send_to_human(reason):
    """Send the complaint to a human reviewer. (Simulated: it only returns a confirmation.)"""
    return {"status": "sent to human reviewer", "reason": reason}


# --- Safe replies: we never ask customers to send personal details by reply ---

SAFE_CONTACT_LINE = (
    "For your security, please do not reply with account numbers or other personal details. "
    "If you need to discuss your account, call the number on the back of your card or visit a branch."
)
SIGN_OFF = "Sincerely,\nCustomer Support Team"
FALLBACK_BODY = (
    "Thank you for contacting us. We have received your complaint and our team is reviewing it. "
    "We will follow up with you about the outcome."
)

_SENSITIVE = (
    r"(?:account (?:numbers?|details|information|info)|card (?:numbers?|details)|social security|\bssn\b"
    r"|\bpin\b|password|passcode|security code|\bcvv\b|date of birth|\bdob\b"
    r"|personal (?:details|information|info|data)|(?:bank|banking) details|routing number|log-?in"
    r"|credentials|driver'?s licen[sc]e|identity documents?|\bid\b (?:numbers?|cards?|documents?)"
    r"|documents?|statements?|records?|reports?)"
)
_ASK_VERB = r"(?:send|provide|share|reply with|respond with|e-?mail|give us|submit|upload|attach|forward|mail|tell us|let us know|confirm|verify)"
# A request can come as "send us your account number" or as "your records ... please send them".
_ASKS = re.compile(
    rf"\b{_ASK_VERB}\b[^.!?\n]{{0,80}}?{_SENSITIVE}|{_SENSITIVE}[^.!?\n]{{0,160}}?\b{_ASK_VERB}\b",
    re.IGNORECASE,
)
_NEGATION = re.compile(r"(?:do not|don't|never|not)\s+(?:\w+\s+){0,2}$", re.IGNORECASE)


def asks_for_personal_details(text):
    """True if a reply asks the customer to send account numbers, documents or other details."""
    body = text.replace(SAFE_CONTACT_LINE, " ")  # our own safe line mentions these words
    for m in _ASKS.finditer(body):
        if _NEGATION.search(body[max(0, m.start() - 30): m.start()]):
            continue  # "please do not send your PIN" is fine
        return True
    return False


def make_draft(body):
    """Greeting + message + the safe-contact line + sign-off."""
    body = body.strip()
    if SAFE_CONTACT_LINE not in body:
        body += "\n\n" + SAFE_CONTACT_LINE
    return f"Dear Customer,\n\n{body}\n\n{SIGN_OFF}"


def draft_reply(text):
    """Format a reply to the customer. Refuses text that asks for personal details."""
    if asks_for_personal_details(text):
        raise ValueError(
            "This reply asks the customer to send account numbers, documents or personal details. "
            "Do not ask for them. If more information is needed, tell the customer to call the "
            "number on the back of their card or visit a branch. Then call draft_reply again."
        )
    return {"draft": make_draft(text)}


def vet_draft(text):
    """Last safeguard for the agent's final reply: replace an unsafe one, and make sure the
    safe-contact line is there."""
    if not text or not text.strip():
        return ""
    if asks_for_personal_details(text):
        return make_draft(FALLBACK_BODY)
    if SAFE_CONTACT_LINE in text:
        return text
    if SIGN_OFF.split("\n")[0] in text:  # put the line before "Sincerely,"
        head, _, tail = text.rpartition("Sincerely,")
        return f"{head.rstrip()}\n\n{SAFE_CONTACT_LINE}\n\nSincerely,{tail}"
    return f"{text.rstrip()}\n\n{SAFE_CONTACT_LINE}"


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
