import requests

URL = "https://www.consumerfinance.gov/data-research/consumer-complaints/search/api/v1/"

params = {
    "size": 3,
    "search_term": "overdraft",   # only complaints whose description mentions "overdraft"
    "has_narrative": "true",
    "no_aggs": "true",
}

data = requests.get(URL, params=params, timeout=30).json()

for hit in data["hits"]["hits"]:
    c = hit["_source"]
    print("PRODUCT:", c.get("product"))
    print("ISSUE:", c.get("issue"))
    print("TEXT:", (c.get("complaint_what_happened") or "MISSING")[:300])
    print("-" * 40)