import logging

import pandas as pd

from sqlalchemy import MetaData, Table, select, func
from sqlalchemy.dialects.postgresql import insert

from database import engine, SessionLocal


logger = logging.getLogger(__name__)


# Load database table definitions
metadata = MetaData()

merchants_table = Table(
    'merchants',
    metadata,
    autoload_with=engine
)

transactions_table = Table(
    'transactions',
    metadata,
    autoload_with=engine
)


def prepare_records(df):
    """Convert DataFrame into a list of dictionaries."""

    df = df.astype(object).where(pd.notna(df), None)

    return df.to_dict(orient='records')


def load_data(transactions_df, merchants_file=None):
    """Load merchants and transactions into PostgreSQL."""

    session = SessionLocal()

    try:
        # STEP 1: Load merchant CSV if provided
        if merchants_file is not None:

            merchants_df = pd.read_csv(merchants_file)

            merchants_df = merchants_df.rename(columns={
                'Merchant ID': 'merchant_id',
                'Company Name': 'company_name',
                'MCC code': 'mcc_code',
                'Business Industry': 'business_industry',
                'Price Model': 'price_model',
                'MSF CC %': 'msf_cc_percent',
                'MSF DC $': 'msf_dc_dollars',
                'State': 'state',
                'PostCode': 'postcode'
            })

            merchant_records = prepare_records(merchants_df)

            merchant_stmt = insert(
                merchants_table
            ).on_conflict_do_nothing(
                index_elements=['merchant_id']
            )

            merchant_result = session.execute(
                merchant_stmt,
                merchant_records
            )

            logger.info(
                'Merchants inserted: %s',
                merchant_result.rowcount
            )

        # STEP 2: Prepare transaction records
        transaction_records = prepare_records(transactions_df)

        # STEP 3: Insert transactions, skipping duplicates
        transaction_stmt = insert(
            transactions_table
        ).on_conflict_do_nothing(
            index_elements=['id']
        )

        transaction_result = session.execute(
            transaction_stmt,
            transaction_records
        )

        # STEP 4: Commit database changes
        session.commit()

        transactions_inserted = transaction_result.rowcount

        logger.info(
            'Transactions source=%s, inserted=%s, duplicates=%s',
            len(transaction_records),
            transactions_inserted,
            len(transaction_records) - transactions_inserted
        )

        # STEP 5: Verify inserted or existing records
        transaction_ids = [
            record['id'] for record in transaction_records
        ]

        transactions_in_db = session.scalar(
            select(func.count())
            .select_from(transactions_table)
            .where(transactions_table.c.id.in_(transaction_ids))
        )

        logger.info(
            'Transactions verified in PostgreSQL: %s',
            transactions_in_db
        )

        if transactions_in_db != len(transaction_records):
            raise RuntimeError('Transaction reconciliation failed')

        logger.info('Database loading completed successfully')

    except Exception:
        session.rollback()
        logger.exception('Data loading failed. Database changes rolled back.')
        raise

    finally:
        session.close()


if __name__ == '__main__':
    logger.info(
        'Run load_data() through main.py with a cleaned DataFrame.'
    )