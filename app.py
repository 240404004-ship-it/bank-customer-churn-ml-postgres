import os
import psycopg2
import pandas as pd
from flask import Flask, request, jsonify, render_template
from flasgger import Swagger
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score

app = Flask(__name__)
swagger = Swagger(app)

def get_db_connection():
    return psycopg2.connect(
        host=os.getenv("DB_HOST", "localhost"),
        database=os.getenv("DB_NAME", "churn_db"),
        user=os.getenv("DB_USER", "postgres"),
        password=os.getenv("DB_PASSWORD", "1234"),
        port=os.getenv("DB_PORT", "5432")
    )

# mevcut verilerle modeli hazirlama (canli tahmin endpointi icin)
def prepare_model():
    conn = get_db_connection()
    query = """
    SELECT credit_score, geography, gender, age, tenure,
           balance, num_of_products, has_cr_card, is_active_member,
           estimated_salary, exited
    FROM customers;
    """
    df = pd.read_sql_query(query, conn)
    conn.close()

    df = df.dropna()
    X = df.drop(columns=["exited"])
    y = df["exited"]

    X_encoded = pd.get_dummies(X, columns=["geography", "gender"], drop_first=True)
    feature_columns = X_encoded.columns.tolist()

    X_train, X_test, y_train, y_test = train_test_split(
        X_encoded, y, test_size=0.20, random_state=42, stratify=y
    )

    scaler = StandardScaler()
    X_train_scaled = scaler.fit_transform(X_train)
    X_test_scaled = scaler.transform(X_test)

    model = RandomForestClassifier(n_estimators=100, random_state=42)
    model.fit(X_train_scaled, y_train)

    y_pred = model.predict(X_test_scaled)
    metrics = {
        "accuracy": round(float(accuracy_score(y_test, y_pred)), 4),
        "precision": round(float(precision_score(y_test, y_pred)), 4),
        "recall": round(float(recall_score(y_test, y_pred)), 4),
        "f1_score": round(float(f1_score(y_test, y_pred)), 4)
    }
    return model, scaler, feature_columns, metrics

# ana sayfa (frontend arayuzu)
@app.route("/")
def index():
    return render_template("index.html")

# veritabanindaki tahmin sonuclarini listeleme
@app.route("/api/predictions", methods=["GET"])
def get_predictions():
    """
    PostgreSQL'deki tahmin sonuclarini getirir
    ---
    responses:
      200:
        description: Son 20 musteri tahmin kaydi
    """
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("""
        SELECT p.prediction_id, p.customer_id, c.geography, c.gender, c.age,
               c.balance, p.predicted_churn, p.churn_probability, p.model_name
        FROM churn_predictions p
        JOIN customers c ON p.customer_id = c.customer_id
        ORDER BY p.prediction_id DESC
        LIMIT 20;
    """)
    rows = cur.fetchall()
    cur.close()
    conn.close()

    results = []
    for r in rows:
        results.append({
            "prediction_id": r[0],
            "customer_id": r[1],
            "geography": r[2],
            "gender": r[3],
            "age": r[4],
            "balance": float(r[5]),
            "predicted_churn": r[6],
            "churn_probability": float(r[7]),
            "model_name": r[8]
        })
    return jsonify(results)

# model performans metriklerini dondurme
@app.route("/api/metrics", methods=["GET"])
def get_metrics():
    """
    Egitilen Random Forest modelinin performans metriklerini verir
    ---
    responses:
      200:
        description: Accuracy, Precision, Recall ve F1 skorlari
    """
    _, _, _, metrics = prepare_model()
    return jsonify(metrics)

# yeni musteri bilgisiyle anlik tahmin yapip veritabanina kaydetme
@app.route("/api/predict", methods=["POST"])
def predict_customer():
    """
    Yeni bir musteri icin kayip (churn) tahmini yapar ve veritabanina kaydeder
    ---
    parameters:
      - name: body
        in: body
        required: true
        schema:
          type: object
          properties:
            credit_score:
              type: integer
              example: 620
            geography:
              type: string
              example: Germany
            gender:
              type: string
              example: Female
            age:
              type: integer
              example: 52
            tenure:
              type: integer
              example: 3
            balance:
              type: number
              example: 125000.50
            num_of_products:
              type: integer
              example: 1
            has_cr_card:
              type: integer
              example: 1
            is_active_member:
              type: integer
              example: 0
            estimated_salary:
              type: number
              example: 85000.00
    responses:
      200:
        description: Tahmin sonucu ve veritabanina eklenen kayit ID'si
    """
    data = request.get_json()
    model, scaler, feature_columns, _ = prepare_model()

    input_df = pd.DataFrame([{
        "credit_score": int(data["credit_score"]),
        "geography": str(data["geography"]),
        "gender": str(data["gender"]),
        "age": int(data["age"]),
        "tenure": int(data["tenure"]),
        "balance": float(data["balance"]),
        "num_of_products": int(data["num_of_products"]),
        "has_cr_card": int(data["has_cr_card"]),
        "is_active_member": int(data["is_active_member"]),
        "estimated_salary": float(data["estimated_salary"])
    }])

    input_encoded = pd.get_dummies(input_df, columns=["geography", "gender"], drop_first=True)
    input_encoded = input_encoded.reindex(columns=feature_columns, fill_value=0)
    input_scaled = scaler.transform(input_encoded)

    pred = int(model.predict(input_scaled)[0])
    prob = round(float(model.predict_proba(input_scaled)[0][1]), 4)

    # yeni musteriyi ve tahmin sonucunu veritabanina ekliyoruz
      conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("""
        INSERT INTO customers (
            credit_score, geography, gender, age, tenure, balance,
            num_of_products, has_cr_card, is_active_member, estimated_salary, exited
        ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        RETURNING customer_id;
    """, (
        int(data["credit_score"]), str(data["geography"]), str(data["gender"]),
        int(data["age"]), int(data["tenure"]), float(data["balance"]),
        int(data["num_of_products"]), int(data["has_cr_card"]),
        int(data["is_active_member"]), float(data["estimated_salary"]), pred
    ))
    new_customer_id = cur.fetchone()[0]

    cur.execute("""
        INSERT INTO churn_predictions (customer_id, predicted_churn, churn_probability, model_name)
        VALUES (%s, %s, %s, %s);
    """, (new_customer_id, pred, prob, "RandomForestClassifier"))

    conn.commit()
    cur.close()
    conn.close()

    return jsonify({
        "customer_id": new_customer_id,
        "predicted_churn": pred,
        "churn_probability": prob,
        "status": "Veritabanina kaydedildi"
    })

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)