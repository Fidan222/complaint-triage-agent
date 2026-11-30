import json
from dotenv import load_dotenv
import anthropic
from tools import find_similar_complaints, TEXTS, PRODUCTS

load_dotenv()
client = anthropic.Anthropic()

MODEL = "claude-haiku-5-5"
MAX_STEPS = 5

# Describe the tool to Claude: its name, what it does, and what input it takes.
TOOLS = [
    {
        "name": "find_similar_complaints",
        "description": (
            "Search past bank complaints for the 3 most similar to the given text. "
            "Returns each one's product label and first 200 characters. "
            "Use it to see how similar complaints were labeled."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "text": {"type": "string", "description": "Complaint text to search with."}
            },
            "required": ["text"],
        },
    }
]

# Map tool names to the Python functions that run them.
TOOL_FUNCTIONS = {"find_similar_complaints": find_similar_complaints}


def run_agent(complaint):
    """Ask Claude to classify a complaint, letting it use tools. Returns its final text."""
    messages = [{
        "role": "user",
        "content": f"""Classify this bank customer complaint.
Give the product and the urgency (high, medium, or low), with one sentence of reasoning.
You can use the find_similar_complaints tool to see how similar complaints were labeled.

Complaint:
{complaint}""",
    }]

    for step in range(1, MAX_STEPS + 1):
        print(f"\n--- Step {step} ---")
        response = client.messages.create(
            model=MODEL,
            max_tokens=1000,
            tools=TOOLS,
            messages=messages,
        )
        # Save Claude's reply in the history so it remembers what it asked for.
        messages.append({"role": "assistant", "content": response.content})

        # No tool request means Claude is done.
        if response.stop_reason != "tool_use":
            answer = "".join(b.text for b in response.content if b.type == "text")
            print("Final answer:", answer)
            return answer

        # Run every tool Claude asked for and collect the results.
        results = []
        for block in response.content:
            if block.type != "tool_use":
                continue
            print(f"Claude chose tool: {block.name}")
            print(f"Input: {block.input['text'][:100]}...")
            output = TOOL_FUNCTIONS[block.name](**block.input)
            for r in output:
                print(f"  -> {r['product']} ({r['shared_words']} shared words)")
            results.append({
                "type": "tool_result",
                "tool_use_id": block.id,
                "content": json.dumps(output),
            })

        # Send the tool results back to Claude for the next step.
        messages.append({"role": "user", "content": results})

    print(f"\nStopped: no final answer after {MAX_STEPS} steps.")
    return None


if __name__ == "__main__":
    i = 5
    print("COMPLAINT:", TEXTS[i][:300])
    print("TRUE PRODUCT:", PRODUCTS[i])
    run_agent(TEXTS[i])
