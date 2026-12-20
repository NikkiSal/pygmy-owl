import numpy as np
from fastembed import TextEmbedding

model = TextEmbedding("BAAI/bge-small-en-v1.5", cache_dir="data/models")

sentences = [
    "cheap pizza in new york",
    "best dollar slice in manhattan",
    "how to fix a python import error",
]

vectors = list(model.embed(sentences))

print("Each sentence became", len(vectors[0]), "numbers.")
print("First 5 numbers of sentence 1:", vectors[0][:5])


def similarity(a, b):
    return float(np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b)))


print("pizza vs slice: ", round(similarity(vectors[0], vectors[1]), 3))
print("pizza vs python:", round(similarity(vectors[0], vectors[2]), 3))
