
import logging
import shutil
import sys
from pathlib import Path

# Project directory
BASE_DIR = Path(__file__).resolve().parent

# Allow imports from src
sys.path.insert(0, str(BASE_DIR / "src"))

from ingest import load_transactions
from transform import transform_transactions, save_cleaned_data
from load_data import load_data
from file_tracker import is_file_processed, save_processed_file


# Logging configuration
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)

logger = logging.getLogger(__name__)


# Directory configuration
INCOMING_DIR = BASE_DIR / "data" / "incoming"
ARCHIVE_DIR = BASE_DIR / "data" / "archive"
PROCESSED_DIR = BASE_DIR / "data" / "processed"

MERCHANTS_FILE = BASE_DIR / "data" / "raw" / "merchants.csv"
CLEANED_FILE = PROCESSED_DIR / "transactions_cleaned.csv"


def run_pipeline():

    logger.info("Starting payments data pipeline")

    # Create required directories
    INCOMING_DIR.mkdir(parents=True, exist_ok=True)
    ARCHIVE_DIR.mkdir(parents=True, exist_ok=True)
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

    # Find incoming CSV files
    csv_files = sorted(INCOMING_DIR.glob("*.csv"))

    if not csv_files:
        logger.info("No incoming CSV files found")
        return

    logger.info("Found %s CSV files", len(csv_files))

    successful_files = 0
    failed_files = 0

    for csv_file in csv_files:

        if is_file_processed(csv_file.name):
            logger.info("Skipping previously processed file: %s", csv_file.name)
            continue

        try:
            logger.info("Processing file: %s", csv_file.name)

            # STEP 1: Ingest CSV
            raw_df = load_transactions(csv_file)

            # STEP 2: Transform data
            cleaned_df = transform_transactions(raw_df)

            # STEP 3: Save cleaned data
            save_cleaned_data(cleaned_df, CLEANED_FILE)

            # STEP 4: Load data into PostgreSQL
            load_data(
                cleaned_df,
                merchants_file=MERCHANTS_FILE
            )

            # STEP 5: Move successful file to archive
            archive_file = ARCHIVE_DIR / csv_file.name

            if archive_file.exists():
                raise FileExistsError(
                    f"Archive file already exists: {archive_file}"
                )

            shutil.move(str(csv_file), str(archive_file))

            # STEP 6: Register processed file
            save_processed_file(csv_file.name)

            successful_files += 1

            logger.info(
                "Successfully processed and archived: %s",
                csv_file.name
            )

        except Exception:
            failed_files += 1
            logger.exception("Failed to process file: %s", csv_file.name)

    logger.info(
        "Pipeline finished. Successful: %s | Failed: %s",
        successful_files,
        failed_files
    )


if __name__ == "__main__":
    run_pipeline()
