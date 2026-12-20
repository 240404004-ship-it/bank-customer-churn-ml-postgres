# Banka Müşteri Kaybı (Churn) Tahmini — PostgreSQL & Makine Öğrenmesi Entegrasyonu

Bu proje, Kaggle Bank Customer Churn veri setini **PostgreSQL 15** veritabanında saklayarak, Python (**Flask**) ve **Random Forest** modeli ile iki yönlü (okuma/yazma) veri akışı kuran ve tüm sistemi **Docker Compose** ile ayağa kaldıran uçtan uca (end-to-end) bir makine öğrenmesi uygulamasıdır.

## Kullanılan Teknolojiler
- **Backend:** Python, Flask, Flasgger (Swagger UI)
- **Veritabanı:** PostgreSQL 15 (`churn_db` — `customers` ve `churn_predictions` tabloları), `psycopg2`, pgAdmin 4
- **Makine Öğrenmesi:** Scikit-learn (`RandomForestClassifier`), Pandas
- **Konteynerizasyon:** Docker & Docker Compose

## Model Performansı
- **Accuracy:** %81.59
- **Precision:** %83.10
- **Recall:** %70.24
- **F1-Score:** %76.13

## Kurulum ve Çalıştırma
```bash
docker compose up --build
Web Arayüzü: http://localhost:5000

Swagger UI (API Test): http://localhost:5000/apidocs

pgAdmin 4 Bağlantısı: localhost:5433 (churn_db)
