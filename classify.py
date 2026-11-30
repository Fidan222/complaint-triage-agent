from triage import ds, classify

complaint = ds[5]["Consumer_complaint_narrative"]
result = classify(complaint)

print("COMPLAINT:", complaint[:300])
print()
print("CLAUDE SAYS:", result)
print("CORRECT PRODUCT:", ds[5]["Product"])
