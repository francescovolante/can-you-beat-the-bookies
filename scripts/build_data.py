"""Build data/matches.csv.gz from the workbooks in data/raw."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from market import config, data  # noqa: E402

if __name__ == "__main__":
    matches = data.read_workbooks()
    matches.to_csv(config.MATCHES, index=False)
    print(f"{len(matches):,} matches in {matches['league'].nunique()} leagues saved to {config.MATCHES}")
