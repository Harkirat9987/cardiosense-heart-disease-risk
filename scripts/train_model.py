from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from cardiosense.modeling import train_and_save


def main() -> None:
    artifact = train_and_save()
    best = artifact["best_model_name"]
    print(f"Trained CardioSense model. Selected: {best}")
    print(f"Metrics: {artifact['metrics'][best]}")


if __name__ == "__main__":
    main()

