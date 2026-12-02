from typing import List
from fastapi import FastAPI, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from . import models, schemas, scraper, exporter
from .database import engine, get_db

models.Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="E-Commerce Price & Inventory Monitor API",
    description="Automated competitor price tracking, historical logging, CSV reporting, and n8n/Make webhook alerts.",
    version="1.0.0",
)


@app.post("/products/", response_model=schemas.ProductOut, status_code=201)
async def add_product(payload: schemas.ProductCreate, db: Session = Depends(get_db)):
    """Register a new product URL to track and immediately run an initial scrape."""
    existing = db.query(models.TrackedProduct).filter(models.TrackedProduct.url == str(payload.url)).first()
    if existing:
        raise HTTPException(status_code=400, detail="Product URL is already being tracked.")

    product = models.TrackedProduct(url=str(payload.url), target_price=payload.target_price)
    db.add(product)
    db.commit()
    db.refresh(product)

    try:
        await scraper.run_scrape_for_product(db, product)
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Product saved, but initial scrape failed: {exc}")

    db.refresh(product)
    return product


@app.get("/products/", response_model=List[schemas.ProductOut])
def list_products(db: Session = Depends(get_db)):
    """Retrieve all tracked products along with their price history."""
    return db.query(models.TrackedProduct).all()


@app.post("/products/{product_id}/scrape", response_model=schemas.PriceRecordOut)
async def trigger_manual_scrape(product_id: int, db: Session = Depends(get_db)):
    """Manually trigger a fresh price and stock check for a specific product."""
    product = db.query(models.TrackedProduct).filter(models.TrackedProduct.id == product_id).first()
    if not product:
        raise HTTPException(status_code=404, detail="Product not found.")

    try:
        return await scraper.run_scrape_for_product(db, product)
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Scrape failed: {exc}")


@app.get("/reports/export-csv")
def export_csv_report(db: Session = Depends(get_db)):
    """Download a pandas-generated CSV audit of all historical prices."""
    csv_stream = exporter.generate_price_report_csv(db)
    return StreamingResponse(
        iter([csv_stream.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=price_audit_report.csv"},
    )