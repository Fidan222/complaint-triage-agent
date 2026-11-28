from datasets import load_dataset

ds = load_dataset("aciborowska/customers-complaints", split="train")

print("Rows:", len(ds))
print("Columns:", ds.column_names)

row = ds[0]
print("PRODUCT:", row["Product"])
print("ISSUE:", row["Issue"])
print("TEXT:", (row["Consumer_complaint_narrative"] or "MISSING")[:300])