"""Make embeddings.npz: vectors for a random sample of complaints.
find_similar_complaints() searches this file. Run it once, locally: python build_embeddings.py"""
import random
import numpy as np
from tools import TEXTS, embed, EMBEDDINGS_FILE

SAMPLE_SIZE = 3000

random.seed(0)  # same sample every time
indices = sorted(random.sample(range(len(TEXTS)), SAMPLE_SIZE))

print(f"Embedding {SAMPLE_SIZE} complaints (this takes a few minutes)...")
vectors = embed([TEXTS[i] for i in indices])

# float16 keeps the file small (about 2 MB).
np.savez_compressed(EMBEDDINGS_FILE, vectors=vectors.astype(np.float16), indices=np.array(indices))
print("Saved", EMBEDDINGS_FILE, vectors.shape)
