import json
from pathlib import Path


# Project directory
PROJECT_DIR = Path(__file__).resolve().parents[1]

# Processing registry
REGISTRY_FILE = PROJECT_DIR / 'data' / 'processed' / 'processed_files.json'


def load_processed_files():
    """Load the list of previously processed files."""

    if not REGISTRY_FILE.exists():
        return []

    with open(REGISTRY_FILE, 'r') as file:
        return json.load(file)


def save_processed_file(filename):
    """Register a successfully processed file."""

    processed_files = load_processed_files()

    if filename not in processed_files:
        processed_files.append(filename)

    REGISTRY_FILE.parent.mkdir(parents=True, exist_ok=True)

    with open(REGISTRY_FILE, 'w') as file:
        json.dump(processed_files, file, indent=4)


def is_file_processed(filename):
    """Check whether a file has already been processed."""

    processed_files = load_processed_files()

    return filename in processed_files