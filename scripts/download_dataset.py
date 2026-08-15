from ucimlrepo import fetch_ucirepo
from pathlib import Path
import shutil

print("Downloading GitHub MUSAE dataset...")

dataset = fetch_ucirepo(id=588)

raw_dir = Path("data/raw")
raw_dir.mkdir(parents=True, exist_ok=True)

# Save edge list
edges = dataset.data.features

print("Dataset downloaded successfully!")
print("Nodes:", len(edges))

# The UCI package provides the graph files through metadata/files.
print(dataset.metadata)

print("\nDataset information:")
print("Expected nodes: 37,700")
print("Expected relationships: 289,003")