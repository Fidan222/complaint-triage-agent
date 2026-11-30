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
| `draft_reply` | Adds a greeting and sign-off to the reply Claude wrote. |

If the agent crashes, runs out of steps, or gives an unreadable answer, the result is `needs_human = true`.

## Accuracy

Product accuracy on the first 20 complaints of the dataset: **19/20 (95%)**. The first version, a single Claude call with no tools, scored 18/20.

- Complaints 0-19: 7 of 20 were sent to a human (it was 12 before the fraud rule was tightened). This was measured before the last rule change below, so it is out of date; the rules now flag 3 of these 20.
- Complaints 20-39 (not used while tuning the rules): **19/20 (95%)** correct, and 6 of 20 sent to a human.
- The risk rules were tightened step by step: `fraud` needs a sign of real loss (scam, stolen, hacked, unauthorized charge) instead of the bare words "fraud" or "identity theft"; "court judgment" is ignored; and "large money" (amounts of $1,000 or more) only counts when a loss word like "stole", "charged" or "lost" is close to the amount.
- 20 complaints is a small sample. Treat the number as a rough guide, not a precise measure.
- Run it yourself: `python eval.py` (all 20, saves `eval_results.json`) or `python eval.py 5` (only the first 5, not saved). `python eval.py 20 20` scores complaints 20 to 39 (count first, then start).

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
python eval.py           # measure accuracy on 20 complaints
```

## The website

- **Demo mode (default):** replays 4 saved example runs from `demo_results.json`. No API calls.
- **Live mode:** open "Run live with your own Anthropic API key" and paste a key. Complaints are then triaged with *that* key. The app never uses the key from `.env`, and never saves the visitor's key.
- **Review queue page:** complaints sent to a human. The queue is private to each browser session and is not saved on the server.
- **How it works page:** diagram and the accuracy above.

## Files

| File | Purpose |
|---|---|
| `agent.py` | The agent loop |
| `tools.py` | The 4 tools |
| `app.py`, `pages/`, `style.py` | The Streamlit website |
| `review_queue.py` | Per-session review queue |
| `eval.py` | Accuracy test |
| `build_embeddings.py` | Makes `embeddings.npz` (run once) |
| `make_demo.py` | Makes `demo_results.json` (run once) |

## Known limits

- Risk rules are simple patterns, so they still flag some harmless complaints (for example the word "scam" used loosely) and can miss unusual wording. The agent can also choose to send a complaint to a human by itself.
- The dataset labels are inconsistent (for example "Credit card" vs "Credit card or prepaid card"), so `eval.py` merges the old names into the new ones.
- Similar-complaint search only covers a sample of 3,000 complaints.
