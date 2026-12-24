# SENTINEL

SENTINEL is a native Windows desktop application for customer churn-risk intelligence.

## Run the desktop app

```powershell
cd "C:\Users\dnsha\OneDrive\Desktop\Churn-a\Sentinel"
python sentinel_app.py
```

Or double-click `launch_sentinel.bat`.

The app opens with a Relo-inspired, calm enterprise interface. It includes:

- Executive risk overview
- Customer risk profiles
- Risk segmentation and search
- Intervention recommendations
- Model evaluation and independent validation
- Compatible CSV data import

## Optional API

The existing FastAPI backend remains available:

```powershell
python -m uvicorn app:app --host 127.0.0.1 --port 8000
```

API endpoints:

- `GET /api/health`
- `GET /api/dashboard`
- `GET /api/customers?risk=All&search=&limit=100`
- `GET /api/customers/{customer_id}`
- `POST /api/predict`
- `GET /api/models`
- `POST /api/models/revalidate`

The dashboard currently uses the existing serialized logistic regression and scaler artifacts. Recorded model metrics are explicitly labeled as previously recorded; independent baseline revalidation is available from Model Center.
