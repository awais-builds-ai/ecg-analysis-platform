"""Print example schedules without changing the user's crontab."""
from pathlib import Path
from shlex import quote

if __name__ == "__main__":
    root = Path(__file__).resolve().parents[1]
    for minute, name in [("*", "file_import"), ("*/2", "data_process")]:
        print(f"{minute} * * * * sh {quote(str(root / f'launch_{name}.sh'))}")
