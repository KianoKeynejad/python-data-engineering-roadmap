
-- PROJECT 1: END-TO-END PAYMENTS DATA PIPELINE
-- PostgreSQL database schema

-- STEP 3: Create merchants table

CREATE TABLE merchants (
    merchant_id VARCHAR(50) PRIMARY KEY,
    company_name TEXT NOT NULL,
    mcc_code VARCHAR(10),
    business_industry TEXT,
    price_model TEXT,
    msf_cc_percent NUMERIC(5, 2),
    msf_dc_dollars NUMERIC(8, 2),
    state VARCHAR(3),
    postcode VARCHAR(10)
);


-- STEP 4: Create transactions table

CREATE TABLE transactions (
    id UUID PRIMARY KEY,
    merchant_id VARCHAR(50) NOT NULL,
    transaction_date TIMESTAMP NOT NULL,
    transaction_type TEXT NOT NULL,
    card_type TEXT,
    last_4 VARCHAR(4),
    transaction_amount NUMERIC(12, 2) NOT NULL,
    purchase NUMERIC(12, 2) NOT NULL,
    surcharge NUMERIC(12, 2) NOT NULL,
    payment_status TEXT NOT NULL,
    account_type TEXT
);


-- STEP 5: Primary keys
-- Defined above:
-- merchants.merchant_id
-- transactions.id


-- STEP 6: Foreign key

ALTER TABLE transactions
ADD CONSTRAINT fk_transactions_merchants
FOREIGN KEY (merchant_id)
REFERENCES merchants(merchant_id);


-- STEP 7: Data types
-- Defined in the table declarations above.


-- STEP 8: Required constraints

ALTER TABLE transactions
ADD CONSTRAINT chk_transaction_amount
CHECK (
    ABS(transaction_amount - (purchase + surcharge)) <= 0.01
);


-- STEP 9: Create indexes

CREATE INDEX idx_transactions_merchant_id
ON transactions(merchant_id);

CREATE INDEX idx_transactions_transaction_date
ON transactions(transaction_date);

CREATE INDEX idx_transactions_payment_status
ON transactions(payment_status);


-- STEP 10: Verify schema

SELECT table_name
FROM information_schema.tables
WHERE table_schema = 'public'
AND table_name IN ('merchants', 'transactions');
