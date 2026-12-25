import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1]))
from app.seed import seed_dataset

print(seed_dataset(Path(__file__).parents[2] / "twiggy_genie_v1"))
