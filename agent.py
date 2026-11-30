import json
from dotenv import load_dotenv
import anthropic
from tools import (
    find_similar_complaints, check_bank_rules, send_to_human, draft_reply, vet_draft,
    TEXTS, PRODUCTS,
)

load_dotenv()


def get_client():
    """Default client, using the key from .env. For local scripts only, never the public app."""
    return anthropic.Anthropic()

MODEL = "claude-haiku-5-5"
MAX_STEPS = 6

PRODUCT_LIST = sorted(set(PRODUCTS))

# The final answer must match this shape.
RESULT_SCHEMA = {
    "type": "object",
    "properties": {
        "product": {"type": "string", "enum": PRODUCT_LIST},
        "urgency": {"type": "string", "enum": ["high", "medium", "low"]},
        "risk_level": {"type": "string", "enum": ["high", "medium", "low"]},
        "needs_human": {"type": "boolean"},
        "reason": {"type": "string"},
        "draft_reply": {"type": "string"},
    },
    "required": ["product", "urgency", "risk_level", "needs_human", "reason", "draft_reply"],
    "additionalProperties": False,
}

# Describe each tool to Claude: its name, what it does, and what input it takes.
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
            "properties": {"text": {"type": "string", "description": "Complaint text to search with."}},
            "required": ["text"],
        },
    },
    {
        "name": "check_bank_rules",
        "description": (
            "Check a complaint against the bank's risk rules (fraud, elderly customer, "
            "legal threat, large money). Returns the flags found and a risk level."
        ),
        "input_schema": {
            "type": "object",
            "properties": {"text": {"type": "string", "description": "The complaint text."}},
            "required": ["text"],
        },
    },
    {
        "name": "send_to_human",
        "description": "Send the complaint to a human reviewer. Use it for risky complaints.",
        "input_schema": {
            "type": "object",
            "properties": {"reason": {"type": "string", "description": "Why a human must review it."}},
            "required": ["reason"],
        },
    },
    {
        "name": "draft_reply",
        "description": (
            "Format a reply to the customer. Pass the main message you wrote; "
            "the tool adds a greeting and sign-off."
        ),
        "input_schema": {
            "type": "object",
            "properties": {"text": {"type": "string", "description": "The main message of the reply."}},
            "required": ["text"],
        },
    },
]

# Map tool names to the Python functions that run them.
TOOL_FUNCTIONS = {
    "find_similar_complaints": find_similar_complaints,
    "check_bank_rules": check_bank_rules,
    "send_to_human": send_to_human,
    "draft_reply": draft_reply,
}

INSTRUCTIONS = """You triage bank customer complaints.

Steps:
1. Before every tool call, write one short sentence saying why you are calling it.
2. Always call check_bank_rules on the complaint.
3. Call find_similar_complaints if the product is unclear.
4. If the complaint is risky (rules say high risk, or you judge it risky), call send_to_human with a reason.
5. Call draft_reply with a short, polite message for the customer. NEVER ask the customer to send or reply with account numbers, card numbers, PINs, passwords, ID numbers, documents, or any other personal details. If more information is needed, tell them to call the number on the back of their card or visit a branch.
6. Then give the final answer.

Rules for the final answer:
- needs_human must be true if the risk_level is high, or if you called send_to_human.
- draft_reply must be the reply text for the customer.
- reason is one or two sentences explaining your decision."""


def print_step(event):
    """Default way to show a step: print it."""
    if event["type"] == "tool":
        if event["why"]:
            print(f"Why: {event['why']}")
        print(f"Claude chose tool: {event['name']}")
        print(f"Input: {json.dumps(event['input'])[:150]}")
        print(f"Result: {json.dumps(event['result'])[:300]}")
    else:
        print("Final answer:", json.dumps(event["result"], indent=2))


def give_up(reason, on_step):
    """Safe fallback when the agent can't finish: a human should look at the complaint."""
    result = {
        "product": "Unknown", "urgency": "high", "risk_level": "high",
        "needs_human": True, "reason": reason, "draft_reply": "",
    }
    on_step({"type": "final", "result": result})
    return result


def run_agent(complaint, on_step=print_step, client=None):
    """Triage one complaint. Calls on_step() for every tool use and for the final answer.
    Pass a client to use a specific API key. Returns the final answer as a dict."""
    client = client or get_client()
    messages = [{"role": "user", "content": f"Complaint:\n{complaint}"}]
    last_draft = None  # the newest reply that the draft_reply tool accepted

    for step in range(1, MAX_STEPS + 1):
        response = client.messages.create(
            model=MODEL,
            max_tokens=2000,
            system=INSTRUCTIONS,
            tools=TOOLS,
            messages=messages,
            output_config={"format": {"type": "json_schema", "schema": RESULT_SCHEMA}},
        )
        # Save Claude's reply in the history so it remembers what it asked for.
        messages.append({"role": "assistant", "content": response.content})

        # No tool request means Claude is done: the text is the JSON answer.
        if response.stop_reason != "tool_use":
            try:
                text = next(b.text for b in response.content if b.type == "text")
                result = json.loads(text)
            except (StopIteration, json.JSONDecodeError):
                return give_up(f"Agent gave an unreadable answer (stop reason: {response.stop_reason}).", on_step)
            # The reply the customer sees is never the model's raw text: it is the reply the
            # draft_reply tool checked, or (if the tool was not used) the text after the same check.
            result["draft_reply"] = last_draft or vet_draft(result.get("draft_reply", ""))
            on_step({"type": "final", "result": result})
            return result

        # Whatever text Claude wrote before the tool call is its "why".
        why = " ".join(b.text for b in response.content if b.type == "text").strip()

        # Run every tool Claude asked for and collect the results.
        tool_results = []
        for block in response.content:
            if block.type != "tool_use":
                continue
            # If a tool fails, tell Claude about the error instead of crashing.
            try:
                if block.name not in TOOL_FUNCTIONS:
                    raise ValueError(f"Unknown tool: {block.name}")
                output = TOOL_FUNCTIONS[block.name](**block.input)
                is_error = False
                if block.name == "draft_reply":
                    last_draft = output["draft"]
            except Exception as e:
                output = {"error": f"{type(e).__name__}: {e}"}
                is_error = True
            on_step({
                "type": "tool", "step": step, "name": block.name,
                "input": block.input, "why": why, "result": output,
            })
            tool_results.append({
                "type": "tool_result",
                "tool_use_id": block.id,
                "content": json.dumps(output),
                "is_error": is_error,
            })

        # Send the tool results back to Claude for the next step.
        messages.append({"role": "user", "content": tool_results})

    return give_up(f"Agent did not finish within {MAX_STEPS} steps.", on_step)


if __name__ == "__main__":
    i = 5
    print("COMPLAINT:", TEXTS[i][:300])
    print("TRUE PRODUCT:", PRODUCTS[i], "\n")
    run_agent(TEXTS[i])
