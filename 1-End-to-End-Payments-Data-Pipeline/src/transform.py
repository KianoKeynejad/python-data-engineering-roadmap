
import logging
from pathlib import Path

import pandas as pd

logger = logging.getLogger(__name__)


# Step 1: Standardise column names
def standardise_column_names(df):
    df = df.copy()

    df.columns = (
        df.columns
        .str.strip()
        .str.lower()
        .str.replace(r'[^a-zA-Z0-9]+', '_', regex=True)
        .str.strip('_')
    )

    return df


# Step 2: Remove whitespace
def remove_whitespace(df):
    df = df.copy()

    string_columns = df.select_dtypes(
        include=['object', 'string']
    ).columns

    for column in string_columns:
        df[column] = df[column].str.strip()

    return df


# Step 3: Convert data types
def convert_data_types(df):
    df = df.copy()

    string_columns = [
        'merchant_id', 'id', 'terminal_id', 'card_bin',
        'last_4', 'stan', 'device_message_id', 'site_id',
        'processor_reference_id', 'response_code'
    ]

    for column in string_columns:
        if column in df.columns:
            df[column] = df[column].astype('string')

    numeric_columns = [
        'transaction_amount', 'purchase', 'surcharge',
        'cash_out', 'tips', 'surcharge_percentage',
        'merchant_service_fee', 'merchant_service_fee_percentage',
        'settlement_amount'
    ]

    for column in numeric_columns:
        if column in df.columns:
            df[column] = pd.to_numeric(
                df[column],
                errors='raise'
            )

    return df


# Step 4: Convert dates
def convert_dates(df):
    df = df.copy()

    df['transaction_date'] = pd.to_datetime(
        df['transaction_date'],
        errors='raise'
    )

    return df


# Step 5: Handle missing values
def handle_missing_values(df):
    df = df.copy()

    required_columns = [
        'id', 'merchant_id', 'transaction_date',
        'transaction_type', 'card_type', 'last_4',
        'transaction_amount', 'purchase', 'surcharge',
        'payment_status', 'account_type'
    ]

    missing_rows = df[required_columns].isna().any(axis=1)

    if missing_rows.any():
        logger.warning(
            'Removing %s records with missing required values',
            missing_rows.sum()
        )

        df = df.loc[~missing_rows].copy()

    return df


# Step 6: Handle duplicates
def handle_duplicates(df):
    df = df.copy()

    duplicate_rows = df['id'].duplicated()

    if duplicate_rows.any():
        logger.warning(
            'Removing %s duplicate transaction IDs',
            duplicate_rows.sum()
        )

        df = df.drop_duplicates(
            subset=['id'],
            keep='first'
        )

    return df


# Step 7: Standardise payment statuses
def standardise_payment_statuses(df):
    df = df.copy()

    df['payment_status'] = (
        df['payment_status']
        .str.strip()
        .str.upper()
    )

    return df


# Step 8: Clean transaction amounts
def clean_transaction_amounts(df):
    df = df.copy()

    amount_columns = [
        'transaction_amount',
        'purchase',
        'surcharge'
    ]

    for column in amount_columns:
        df[column] = pd.to_numeric(
            df[column],
            errors='coerce'
        )

    invalid_amounts = df[amount_columns].isna().any(axis=1)

    if invalid_amounts.any():
        logger.warning(
            'Removing %s records with invalid transaction amounts',
            invalid_amounts.sum()
        )

        df = df.loc[~invalid_amounts].copy()

    return df


# Step 9: Apply business rules
def apply_business_rules(df):
    df = df.copy()

    invalid_purchase_amounts = (
        df['transaction_type'].str.strip().str.lower().eq('purchase')
        & (df['transaction_amount'] <= 0)
    )

    incorrect_totals = (
        (
            df['transaction_amount']
            - (df['purchase'] + df['surcharge'])
        ).abs() > 0.01
    )

    invalid_rows = invalid_purchase_amounts | incorrect_totals

    if invalid_rows.any():
        logger.warning(
            'Removing %s records that failed business rules',
            invalid_rows.sum()
        )

        df = df.loc[~invalid_rows].copy()

    return df


# Step 10: Prepare final dataset
def prepare_final_dataset(df):
    df = df.copy()

    final_columns = [
        'id',
        'merchant_id',
        'transaction_date',
        'transaction_type',
        'card_type',
        'last_4',
        'transaction_amount',
        'purchase',
        'surcharge',
        'payment_status',
        'account_type'
    ]

    df = df[final_columns].copy()
    df = df.reset_index(drop=True)

    logger.info(
        'Final dataset prepared with %s records and %s columns',
        df.shape[0],
        df.shape[1]
    )

    return df


# Main transformation function
def transform_transactions(df):
    logger.info('Starting transaction transformation')

    df = standardise_column_names(df)
    df = remove_whitespace(df)
    df = convert_data_types(df)
    df = convert_dates(df)
    df = handle_missing_values(df)
    df = handle_duplicates(df)
    df = standardise_payment_statuses(df)
    df = clean_transaction_amounts(df)
    df = apply_business_rules(df)
    df = prepare_final_dataset(df)

    logger.info('Transaction transformation completed')

    return df


# Save cleaned data
def save_cleaned_data(df, output_file):
    output_file = Path(output_file)
    output_file.parent.mkdir(parents=True, exist_ok=True)

    df.to_csv(output_file, index=False)

    logger.info('Cleaned data saved to %s', output_file)


if __name__ == '__main__':
    from ingest import load_transactions

    project_dir = Path(__file__).resolve().parents[1]
    input_file = project_dir / 'data' / 'raw' / 'transactions.csv'
    output_file = project_dir / 'data' / 'processed' / 'transactions_cleaned.csv'

    raw_df = load_transactions(input_file)
    cleaned_df = transform_transactions(raw_df)
    save_cleaned_data(cleaned_df, output_file)
