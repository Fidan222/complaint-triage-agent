# Complaint Triage Agent

An AI agent that sorts bank customer complaints by **product** and **urgency**, and sends risky ones to a human.

It uses Claude (`claude-haiku-5-5`) with tools. For each complaint it returns JSON:
`product`, `urgency`, `risk_level`, `needs_human`, `reason`, `draft_reply`.

## How it works

1. You give the agent a complaint.
2. Claude decides which tools to call, reads each result, and calls more tools if needed (max 6 steps).
3. It returns the final JSON answer.
4. If `needs_human` is true, the complaint goes to the Review queue, where a person approves, edits, or rejects the draft reply.

| Tool | What it does |
|---|---|
| `check_bank_rules` | Keyword rules: fraud, elderly customer, legal threat, large money (≥ $1,000). Any flag = high risk. |
| `find_similar_complaints` | Finds the 3 most similar past complaints with embeddings (`bge-small`, via fastembed). Searches 3,000 saved complaints in `embeddings.npz`. |
| `send_to_human` | Sends the complaint to the review queue. |
| `draft_reply` | Formats the reply. It refuses text that asks the customer to send account numbers, documents or other personal details, and always adds a line telling them to call the number on their card or visit a branch. |

If the agent crashes, runs out of steps, or gives an unreadable answer, the result is `needs_human = true`.

Replies never ask customers to send personal details by reply. This is enforced in code, not only in the prompt: the `draft_reply` tool rejects such text, and the reply in the final answer is always the one the tool accepted (or a safe fallback if the tool was not used).

## Accuracy

**Product accuracy: 19/20 (95%)**, tested on complaints 20-39 of the dataset. These complaints were not used while tuning the prompt or the risk rules, so this is the fairest number. The one wrong answer was #34: the agent said credit reporting, the label is credit card.

**Sent to a human: 6 of 20** (#21, 25, 29, 35, 36, 38). Why:
- 3 were flagged by the risk rules: #29 and #38 (legal-threat wording) and #36 (five unauthorized transfers, $23,000 taken from a business account: fraud + large money).
- 3 were the agent's own choice, with no rule flag: #21 (suspects a fraudulent balance), #35 (mentions a police report) and #25 (a second written credit-report request, which is borderline).
- Some of these are borderline calls, so 6 may be more than needed.

Other numbers:
- Complaints 0-19 were used while tuning. The agent scored 19/20 there too, and the first version (a single Claude call, no tools) scored 18/20. On those complaints, the number sent to a human fell from 12 to 7 after the `fraud` rule was tightened, and the rules now flag only 3 of them.
- 20 complaints is a small sample. Treat the numbers as a rough guide, not a precise measure.
- The risk rules were tightened step by step: `fraud` needs a sign of real loss (scam, stolen, hacked, unauthorized charge) instead of the bare words "fraud" or "identity theft"; "court judgment" is ignored; and "large money" (amounts of $1,000 or more) only counts when a loss word like "stole", "charged" or "lost" is close to the amount.

Reproduce it: `python eval.py` scores complaints 20-39 and saves `eval_results.json` (the How it works page reads that file). Runs with numbers are not saved: `python eval.py 5` scores the first 5 complaints, and `python eval.py 20 0` scores 20 complaints starting at #0.

## Run it

You need **Python 3.12** (fastembed does not install on Python 3.15 yet) and an Anthropic API key.

```bash
python3.12 -m venv venv312
source venv312/bin/activate
pip install -r requirements.txt
echo "ANTHROPIC_API_KEY=your-key-here" > .env     # never commit this file
```

Then:

```bash
streamlit run app.py     # the website
python agent.py          # run the agent on one complaint in the terminal
python eval.py           # measure accuracy (complaints 20-39)
```

## The website

To turn on live mode, set the secret `ANTHROPIC_API_KEY`:
- **On Streamlit Community Cloud:** app settings -> Secrets -> `ANTHROPIC_API_KEY = "your-key-here"`.
- **On your computer:** create `.streamlit/secrets.toml` with the same line. It is in `.gitignore`; never commit it.

- **Demo mode (default):** replays 4 saved example runs from `demo_results.json`. No API calls.
- **Live mode:** a toggle on the main page. It runs the real agent on any complaint, using **the app owner's API key from Streamlit secrets**, so visitors need no key or code. The key is only passed to the API client and is never shown on the page. Live mode only appears when the secret is set; without it, the app is demo-only.
  - Limits: **10 live runs per browser session** and **100 live runs per day for the whole app** (UTC). When a limit is reached, the page shows a friendly message and demo mode still works. The daily count is kept in `usage.json` (not committed). A run that fails because of an API error is not counted.
  - The session limit is per browser session, so a visitor can get more by opening a new session. The daily limit is the real cost cap.
  - Pasted complaints are sent to Anthropic with the owner's key, and the page tells visitors not to paste personal information. Input is limited to 4,000 characters.
- **Review queue page:** complaints sent to a human. The queue is private to each browser session and is not saved on the server.
- **How it works page:** diagram and the accuracy above.

## Files

| File | Purpose |
|---|---|
| `agent.py` | The agent loop |
| `tools.py` | The 4 tools |
| `app.py`, `pages/`, `style.py` | The Streamlit website |
| `review_queue.py` | Per-session review queue |
| `limits.py` | Live-run limits (per session and per day) |
| `eval.py` | Accuracy test |
| `build_embeddings.py` | Makes `embeddings.npz` (run once) |
| `make_demo.py` | Makes `demo_results.json` (run once) |

## Known limits

- Risk rules are simple patterns, so they still flag some harmless complaints (for example the word "scam" used loosely) and can miss unusual wording. The agent can also choose to send a complaint to a human by itself.
- The dataset labels are inconsistent (for example "Credit card" vs "Credit card or prepaid card"), so `eval.py` merges the old names into the new ones.
- Similar-complaint search only covers a sample of 3,000 complaints.
