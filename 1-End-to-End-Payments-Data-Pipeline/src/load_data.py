import logging
from pathlib import Path

import pandas as pd

from sqlalchemy import MetaData, Table, select, func
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.exc import SQLAlchemyError

from database import engine, SessionLocal


# Logging
logger = logging.getLogger(__name__)

# Project directories
BASE_DIR = Path(__file__).resolve().parent.parent

MERCHANTS_FILE = BASE_DIR / "data" / "raw" / "merchants.csv"
TRANSACTIONS_FILE = BASE_DIR / "data" / "processed" / "transactions_cleaned.csv"


# Load database table definitions
metadata = MetaData()

merchants_table = Table(
    "merchants",
    metadata,
    autoload_with=engine
)

transactions_table = Table(
    "transactions",
    metadata,
    autoload_with=engine
)


def prepare_records(df):
    """Convert DataFrame into a list of dictionaries."""
    df = df.astype(object).where(pd.notna(df), None)
    return df.to_dict(orient="records")


def load_data():

    session = SessionLocal()

    try:
        # STEP 1: Load CSV files
        merchants_df = pd.read_csv(MERCHANTS_FILE)
        transactions_df = pd.read_csv(TRANSACTIONS_FILE)

        logger.info("Merchants CSV loaded: %s rows", len(merchants_df))
        logger.info("Transactions CSV loaded: %s rows", len(transactions_df))

        # STEP 2: Prepare merchant records
        merchants_df = merchants_df.rename(columns={
            "Merchant ID": "merchant_id",
            "Company Name": "company_name",
            "MCC code": "mcc_code",
            "Business Industry": "business_industry",
            "Price Model": "price_model",
            "MSF CC %": "msf_cc_percent",
            "MSF DC $": "msf_dc_dollars",
            "State": "state",
            "PostCode": "postcode"
        })

        merchant_records = prepare_records(merchants_df)

        # STEP 3: Prepare transaction records
        transaction_records = prepare_records(transactions_df)

        # STEP 4: Insert merchants, skipping existing IDs
        merchant_stmt = insert(merchants_table).on_conflict_do_nothing(
            index_elements=["merchant_id"]
        )

        merchant_result = session.execute(
            merchant_stmt,
            merchant_records
        )

        # STEP 5: Insert transactions, skipping existing IDs
        transaction_stmt = insert(transactions_table).on_conflict_do_nothing(
            index_elements=["id"]
        )

        transaction_result = session.execute(
            transaction_stmt,
            transaction_records
        )

        # STEP 6: Commit database changes
        session.commit()

        merchants_inserted = merchant_result.rowcount
        transactions_inserted = transaction_result.rowcount

        # STEP 7: Verify records belonging to these CSV files
        merchant_ids = [r["merchant_id"] for r in merchant_records]
        transaction_ids = [r["id"] for r in transaction_records]

        merchants_in_db = session.scalar(
            select(func.count())
            .select_from(merchants_table)
            .where(merchants_table.c.merchant_id.in_(merchant_ids))
        )

        transactions_in_db = session.scalar(
            select(func.count())
            .select_from(transactions_table)
            .where(transactions_table.c.id.in_(transaction_ids))
        )

        # STEP 8: Reconcile row counts
        logger.info(
            "Merchants: source=%s, inserted=%s, verified=%s",
            len(merchant_records),
            merchants_inserted,
            merchants_in_db
        )

        logger.info(
            "Transactions: source=%s, inserted=%s, verified=%s",
            len(transaction_records),
            transactions_inserted,
            transactions_in_db
        )

        logger.info(
            "Transactions skipped as duplicates: %s",
            len(transaction_records) - transactions_inserted
        )

        if transactions_in_db == len(transaction_records):
            logger.info("Transaction reconciliation successful")
        else:
            logger.warning("Transaction reconciliation mismatch")

    except Exception:
        session.rollback()
        logger.exception("Data loading failed. Database changes rolled back.")
        raise

    finally:
        session.close()


if __name__ == "__main__":
    load_data()