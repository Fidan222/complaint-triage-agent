from dotenv import load_dotenv
from datasets import load_dataset
import anthropic

load_dotenv()
client = anthropic.Anthropic()

ds = load_dataset("aciborowska/customers-complaints", split="train")
complaint = ds[5]["Consumer_complaint_narrative"]

products = sorted(set(ds["Product"]))

prompt = f"""Read this bank customer complaint.

Pick the product from this list (copy it exactly):
{products}

Pick urgency: high, medium, or low.

Answer ONLY with JSON like this:
{{"product": "...", "urgency": "..."}}

Complaint:
{complaint}"""

response = client.messages.create(
    model="claude-haiku-5-5",
    max_tokens=1000,
    messages=[{"role": "user", "content": prompt}],
)

print("COMPLAINT:", complaint[:300])
print()
for block in response.content:
    if block.type == "text":
        print("CLAUDE SAYS:", block.text)
print("CORRECT PRODUCT:", ds[5]["Product"])