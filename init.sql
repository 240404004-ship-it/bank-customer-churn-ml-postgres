CREATE TABLE IF NOT EXISTS customers (
    customer_id SERIAL PRIMARY KEY,
    credit_score INT NOT NULL,
    geography VARCHAR(50) NOT NULL,
    gender VARCHAR(10) NOT NULL,
    age INT NOT NULL,
    tenure INT NOT NULL,
    balance NUMERIC(12, 2) NOT NULL,
    num_of_products INT NOT NULL,
    has_cr_card INT NOT NULL,
    is_active_member INT NOT NULL,
    estimated_salary NUMERIC(12, 2) NOT NULL,
    exited INT NOT NULL
);

CREATE TABLE IF NOT EXISTS churn_predictions (
    prediction_id SERIAL PRIMARY KEY,
    customer_id INT REFERENCES customers(customer_id) ON DELETE CASCADE,
    predicted_churn INT NOT NULL,
    churn_probability NUMERIC(5, 4) NOT NULL,
    model_name VARCHAR(50) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_customers_geography ON customers(geography);
CREATE INDEX IF NOT EXISTS idx_predictions_customer_id ON churn_predictions(customer_id);