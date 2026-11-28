import json
from dotenv import load_dotenv
from datasets import load_dataset
import anthropic

load_dotenv()
client = anthropic.Anthropic()
ds = load_dataset("aciborowska/customers-complaints", split="train")
products = sorted(set(ds["Product"]))
RENAME = {
    "Credit card": "Credit card or prepaid card",
    "Prepaid card": "Credit card or prepaid card",
    "Credit reporting": "Credit reporting, credit repair services, or other personal consumer reports",
    "Credit reporting or other personal consumer reports": "Credit reporting, credit repair services, or other personal consumer reports",
}

name = "Credit card"
clean = RENAME.get(name, name)   # if it's in the list, use the new name; if not, keep it
print(clean)                     # Credit card or prepaid card
correct = 0
total = 20

for i in range(total):
    complaint = ds[i]["Consumer_complaint_narrative"]
    prompt = f"""Pick the product for this bank complaint from this list (copy it exactly):
{products}

Answer ONLY with JSON: {{"product": "..."}}

Complaint:
{complaint}"""

    response = client.messages.create(
        model="claude-haiku-5-5",
        max_tokens=1000,
        messages=[{"role": "user", "content": prompt}],
    )

    text = next(b.text for b in response.content if b.type == "text")
    guess = json.loads(text)["product"]
    answer = ds[i]["Product"]
    guess = RENAME.get(guess, guess)
    answer = RENAME.get(answer, answer)
    if guess == answer:
        correct += 1
    else:
        print(f"#{i} WRONG  guessed: {guess}  |  correct: {answer}")

print(f"\nScore: {correct}/{total}")