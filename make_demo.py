"""Run the agent once on each example and save everything to demo_results.json.
The app replays this file in demo mode, so visitors can see results without any API call.
Run it yourself, locally: python make_demo.py"""
import json
from agent import run_agent
from examples import EXAMPLES

demo = {}
for name, complaint in EXAMPLES.items():
    print("Running:", name)
    steps = []
    result = run_agent(complaint, on_step=lambda e: steps.append(e) if e["type"] == "tool" else None)
    demo[name] = {"complaint": complaint, "steps": steps, "result": result}

with open("demo_results.json", "w") as f:
    json.dump(demo, f, indent=2)
print(f"Saved {len(demo)} results to demo_results.json")
