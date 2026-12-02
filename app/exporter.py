import io
import pandas as pd
from sqlalchemy.orm import Session
from . import models


def generate_price_report_csv(db: Session) -> io.StringIO:
    """Flattens tracked products and price snapshots into a clean CSV stream."""
    records = (
        db.query(
            models.TrackedProduct.id.label("product_id"),
            models.TrackedProduct.name.label("product_name"),
            models.TrackedProduct.url,
            models.TrackedProduct.target_price,
            models.PriceHistory.price.label("recorded_price"),
            models.PriceHistory.in_stock,
            models.PriceHistory.scraped_at,
        )
        .join(models.PriceHistory, models.TrackedProduct.id == models.PriceHistory.product_id)
        .order_by(models.PriceHistory.scraped_at.desc())
        .all()
    )

    rows = [dict(r._mapping) for r in records]
    df = pd.DataFrame(rows)

    if not df.empty:
        df["below_target"] = df["recorded_price"] <= df["target_price"]

    stream = io.StringIO()
    df.to_csv(stream, index=False)
    stream.seek(0)
    return stream