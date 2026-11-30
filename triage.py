import json
from dotenv import load_dotenv
from datasets import load_dataset
import anthropic

load_dotenv()
client = anthropic.Anthropic()

ds = load_dataset("aciborowska/customers-complaints", split="train")
PRODUCTS = sorted(set(ds["Product"]))
URGENCIES = ["high", "medium", "low"]

SCHEMA = {
    "type": "object",
    "properties": {
        "product": {"type": "string", "enum": PRODUCTS},
        "urgency": {"type": "string", "enum": URGENCIES},
    },
    "required": ["product", "urgency"],
    "additionalProperties": False,
}


def classify(complaint):
    """Return {"product": ..., "urgency": ...} for one complaint."""
    prompt = f"""Read this bank customer complaint.

Pick the product from this list (copy it exactly):
{PRODUCTS}

Pick urgency: high, medium, or low.

Complaint:
{complaint}"""

    response = client.messages.create(
        model="claude-haiku-5-5",
        max_tokens=1000,
        messages=[{"role": "user", "content": prompt}],
        output_config={"format": {"type": "json_schema", "schema": SCHEMA}},
    )
    text = next(b.text for b in response.content if b.type == "text")
    return json.loads(text)
