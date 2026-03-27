from fastapi import FastAPI, Depends, Query, HTTPException
from sqlalchemy.orm import Session
import requests
from datetime import datetime
import dlt

from database import SessionLocal, engine
import models

# Create tables
models.Base.metadata.create_all(bind=engine)

app = FastAPI()

def safe_date(value):
    try:
        return datetime.strptime(value, "%Y-%m-%d").date()
    except:
        return None

def safe_datetime(value):
    try:
        return datetime.fromisoformat(value)
    except:
        return None

# -----------------------------
# DB Dependency
# -----------------------------
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# -----------------------------
# DLT PIPELINE
# -----------------------------
pipeline = dlt.pipeline(
    pipeline_name="flask_to_postgres",
    destination="postgres",
    dataset_name="public"
)

# -----------------------------
# FETCH FROM FLASK (PAGINATION)
# -----------------------------
def fetch_customers():
    page = 1
    limit = 5

    while True:
        url = f"http://mock-server:5000/data?page={page}&limit={limit}"
        res = requests.get(url)
        res.raise_for_status()

        result = res.json()

        # ✅ Handle both dict and list
        if isinstance(result, list):
            data = result
            has_more = False
        else:
            data = result.get("data", [])
            has_more = result.get("has_more", False)

        if not data:
            break

        for item in data:
            dob = item.get("date_of_birth")

            if dob:
                dob_converted = datetime.strptime(dob, "%Y-%m-%d").date()
            else:
                dob_converted = None

            print(type(dob_converted), dob_converted)
            yield {
                "customer_id": str(item["customer_id"]),
                "first_name": item["first_name"],
                "last_name": item["last_name"],
                "email": item["email"],
                "phone": item.get("phone"),
                "address": item.get("address"),
                "date_of_birth": safe_date(item.get("date_of_birth")),
                "account_balance": item.get("account_balance"),
                "created_at": safe_datetime(item.get("created_at"))
            }

        if not has_more:
            break

        page += 1

# -----------------------------
# INGEST API
# -----------------------------
@app.post("/api/ingest")
def ingest():
    load_info = pipeline.run(
        fetch_customers(),
        table_name="customers",
        write_disposition="merge",
        primary_key="customer_id"
    )

    return {
        "status": "success",
        "details": str(load_info)
    }

# -----------------------------
# GET CUSTOMERS (PAGINATION)
# -----------------------------
@app.get("/api/customers")
def get_customers(
    page: int = Query(1, ge=1),
    limit: int = Query(10, ge=1, le=100),
    db: Session = Depends(get_db)
):
    offset = (page - 1) * limit

    customers = db.query(models.Customer)\
                  .offset(offset)\
                  .limit(limit)\
                  .all()

    total = db.query(models.Customer).count()

    return {
        "page": page,
        "limit": limit,
        "total": total,
        "data": customers
    }

@app.get("/api/customers/{customer_id}")
def get_customer_by_id(
    customer_id: str,
    db: Session = Depends(get_db)
):
    customer = db.query(models.Customer)\
                 .filter(models.Customer.customer_id == customer_id)\
                 .first()

    if not customer:
        raise HTTPException(
            status_code=404,
            detail="Customer not found"
        )

    return customer

# -----------------------------
# HEALTH CHECK
# -----------------------------
@app.get("/")
def home():
    return {"message": "Service running"}