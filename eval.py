import json
import os
import sys
from datetime import date
from agent import run_agent
from tools import TEXTS, PRODUCTS

RESULTS_FILE = os.environ.get(
    "EVAL_RESULTS_PATH",
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "eval_results.json"),
)

RENAME = {
    "Credit card": "Credit card or prepaid card",
    "Prepaid card": "Credit card or prepaid card",
    "Credit reporting": "Credit reporting, credit repair services, or other personal consumer reports",
    "Credit reporting or other personal consumer reports": "Credit reporting, credit repair services, or other personal consumer reports",
}

# Usage: python eval.py [number of complaints] [first complaint number]   (defaults: 20, 0)
# Example: python eval.py 20 20   scores complaints 20 to 39.
total = int(sys.argv[1]) if len(sys.argv) > 1 else 20
start = int(sys.argv[2]) if len(sys.argv) > 2 else 0
if total < 1 or start < 0 or start + total > len(TEXTS):
    sys.exit("Give a number of complaints of at least 1, inside the dataset.")

correct = 0
sent_to_human = 0
sent_ids = []

for i in range(start, start + total):
    try:
        result = run_agent(TEXTS[i], on_step=lambda event: None)  # silent: no step printing
    except Exception as e:
        print(f"#{i} ERROR  {e}")
        continue

    guess = RENAME.get(result["product"], result["product"])
    answer = RENAME.get(PRODUCTS[i], PRODUCTS[i])
    sent_to_human += result["needs_human"]
    if result["needs_human"]:
        sent_ids.append(i)
    if guess == answer:
        correct += 1
    else:
        print(f"#{i} WRONG  guessed: {guess}  |  correct: {answer}")

print(f"\nComplaints {start} to {start + total - 1}")
print(f"Score: {correct}/{total} ({correct / total:.0%})")
print(f"Sent to human: {sent_to_human}/{total}  {sent_ids}")

# Only a full run (no number given) is saved, so the "How it works" page shows the real score.
if len(sys.argv) == 1:
    with open(RESULTS_FILE, "w") as f:
        json.dump({
            "correct": correct, "total": total, "sent_to_human": sent_to_human,
            "date": date.today().isoformat(),
        }, f, indent=2)
    print("Saved", RESULTS_FILE)
