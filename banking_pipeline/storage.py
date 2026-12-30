import json
import logging
from datetime import date
from pathlib import Path


def save_data(banks):

    today = date.today().isoformat()

    output_dir = Path("data/raw")
    output_dir.mkdir(parents=True, exist_ok=True)

    filename = output_dir / f"banks_{today}.json"

    with filename.open("w", encoding="utf-8") as file:
        json.dump(banks, file, indent=4)

    logging.info("Data successfully saved to %s", filename)