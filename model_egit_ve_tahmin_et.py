import os
import time
import psycopg2
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, classification_report

start_time = time.time()
conn = psycopg2.connect(
    host=os.getenv("DB_HOST", "localhost"),
    database=os.getenv("DB_NAME", "churn_db"),
    user=os.getenv("DB_USER", "postgres"),
    password=os.getenv("DB_PASSWORD", "1234"),
    port=os.getenv("DB_PORT", "5432")
)

# veriyi dogrudan db'den cekiyoruz
query = """
SELECT customer_id, credit_score, geography, gender, age, tenure,
       balance, num_of_products, has_cr_card, is_active_member,
       estimated_salary, exited
FROM customers;
"""
df = pd.read_sql_query(query, conn)
db_read_time = time.time() - start_time
print(f"Veritabanindan {len(df)} satir veri {db_read_time:.4f} saniyede cekildi.\n")

# on isleme adimlari
df = df.dropna()
customer_ids = df["customer_id"]
X = df.drop(columns=["customer_id", "exited"])
y = df["exited"]

X_encoded = pd.get_dummies(X, columns=["geography", "gender"], drop_first=True)

X_train, X_test, y_train, y_test = train_test_split(
    X_encoded, y, test_size=0.20, random_state=42, stratify=y
)

scaler = StandardScaler()
X_train_scaled = scaler.fit_transform(X_train)
X_test_scaled = scaler.transform(X_test)
X_all_scaled = scaler.transform(X_encoded)

# random forest ile egitim
model = RandomForestClassifier(n_estimators=100, random_state=42)
model.fit(X_train_scaled, y_train)

# test sonuclari
y_pred_test = model.predict(X_test_scaled)
acc = accuracy_score(y_test, y_pred_test)
prec = precision_score(y_test, y_pred_test)
rec = recall_score(y_test, y_pred_test)
f1 = f1_score(y_test, y_pred_test)

print("--- Model Performans Metrikleri ---")
print(f"Accuracy  : {acc:.4f}")
print(f"Precision : {prec:.4f}")
print(f"Recall    : {rec:.4f}")
print(f"F1-Score  : {f1:.4f}\n")
print("Siniflandirma Raporu:\n", classification_report(y_test, y_pred_test))

# tahminleri tekrar veritabanina yazma
all_predictions = model.predict(X_all_scaled)
all_probabilities = model.predict_proba(X_all_scaled)[:, 1]

cur = conn.cursor()
cur.execute("TRUNCATE TABLE churn_predictions RESTART IDENTITY;")

insert_pred_query = """
INSERT INTO churn_predictions (customer_id, predicted_churn, churn_probability, model_name)
VALUES (%s, %s, %s, %s)
"""

for cid, pred, prob in zip(customer_ids, all_predictions, all_probabilities):
    cur.execute(insert_pred_query, (
        int(cid),
        int(pred),
        round(float(prob), 4),
        "RandomForestClassifier"
    ))

conn.commit()
cur.close()
conn.close()
print("Tahmin sonuclari churn_predictions tablosuna kaydedildi.")