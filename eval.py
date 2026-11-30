from triage import ds, classify

RENAME = {
    "Credit card": "Credit card or prepaid card",
    "Prepaid card": "Credit card or prepaid card",
    "Credit reporting": "Credit reporting, credit repair services, or other personal consumer reports",
    "Credit reporting or other personal consumer reports": "Credit reporting, credit repair services, or other personal consumer reports",
}

correct = 0
total = 20

for i in range(total):
    complaint = ds[i]["Consumer_complaint_narrative"]
    guess = classify(complaint)["product"]
    answer = ds[i]["Product"]
    guess = RENAME.get(guess, guess)
    answer = RENAME.get(answer, answer)
    if guess == answer:
        correct += 1
    else:
        print(f"#{i} WRONG  guessed: {guess}  |  correct: {answer}")

print(f"\nScore: {correct}/{total}")
