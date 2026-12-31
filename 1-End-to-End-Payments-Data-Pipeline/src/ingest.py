from pathlib import Path
import logging

import pandas as pd


# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger(__name__)


def load_transactions(input_file: Path) -> pd.DataFrame:
    """Read payment transactions from a CSV file."""

    logger.info('Starting transaction ingestion: %s', input_file)

    # Check whether the input file exists
    if not input_file.exists():
        logger.error('Input file not found: %s', input_file)
        raise FileNotFoundError(input_file)

    try:
        # Read CSV into a pandas DataFrame
        df = pd.read_csv(input_file)

        logger.info('Successfully loaded %s records', len(df))

        return df

    except (
        pd.errors.EmptyDataError,
        pd.errors.ParserError,
        OSError
    ) as e:
        logger.exception('Transaction ingestion failed: %s', e)
        raise


if __name__ == '__main__':
    PROJECT_DIR = Path(__file__).resolve().parents[1]
    INPUT_FILE = PROJECT_DIR / 'data' / 'raw' / 'transactions.csv'

    transactions = load_transactions(INPUT_FILE)

    print('\nFirst 5 transactions:')
    print(transactions.head())

    print('\nDataset dimensions:')
    print(transactions.shape)