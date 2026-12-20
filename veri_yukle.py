import os
import psycopg2
import numpy as np
import pandas as pd

# veritabani baglantisi
conn = psycopg2.connect(
    host=os.getenv("DB_HOST", "localhost"),
    database=os.getenv("DB_NAME", "churn_db"),
    user=os.getenv("DB_USER", "postgres"),
    password=os.getenv("DB_PASSWORD", "1234"),
    port=os.getenv("DB_PORT", "5432")
)
cur = conn.cursor()

# ornek musteri verilerini uretme
np.random.seed(42)
n_samples = 1000

credit_score = np.random.randint(350, 850, n_samples)
geography = np.random.choice(["France", "Germany", "Spain"], n_samples, p=[0.5, 0.25, 0.25])
gender = np.random.choice(["Male", "Female"], n_samples)
age = np.random.randint(18, 80, n_samples)
tenure = np.random.randint(0, 11, n_samples)
balance = np.round(np.where(np.random.rand(n_samples) < 0.35, 0, np.random.uniform(10000, 250000, n_samples)), 2)
num_of_products = np.random.choice([1, 2, 3, 4], n_samples, p=[0.5, 0.45, 0.04, 0.01])
has_cr_card = np.random.choice([0, 1], n_samples, p=[0.3, 0.7])
is_active_member = np.random.choice([0, 1], n_samples, p=[0.48, 0.52])
estimated_salary = np.round(np.random.uniform(15000, 200000, n_samples), 2)

# ayrilma durumunu (exited) belirli kriterlere gore olusturma
risk_score = (
    (age > 45).astype(int) * 1.5 +
    (is_active_member == 0).astype(int) * 1.2 +
    (geography == "Germany").astype(int) * 0.8 +
    (num_of_products >= 3).astype(int) * 2.0 -
    (credit_score > 650).astype(int) * 0.5 +
    np.random.normal(0, 0.8, n_samples)
)
exited = (risk_score > 1.8).astype(int)

# tekrar calistirinca ust uste binmesin diye once temizliyoruz
cur.execute("TRUNCATE TABLE customers RESTART IDENTITY CASCADE;")

insert_query = """
INSERT INTO customers (
    credit_score, geography, gender, age, tenure, balance,
    num_of_products, has_cr_card, is_active_member, estimated_salary, exited
) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
"""

for i in range(n_samples):
    cur.execute(insert_query, (
        int(credit_score[i]), str(geography[i]), str(gender[i]), int(age[i]),
        int(tenure[i]), float(balance[i]), int(num_of_products[i]),
        int(has_cr_card[i]), int(is_active_member[i]), float(estimated_salary[i]),
        int(exited[i])
    ))

conn.commit()
cur.close()
conn.close()
print("1000 musteri verisi customers tablosuna yuklendi.")