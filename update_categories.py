import pandas as pd
from app import app, db, Product

df = pd.read_csv("fashion_products.csv").fillna("")

with app.app_context():
    updated = 0

    for _, row in df.iterrows():
        product = db.session.get(Product, int(row["id"]))

        if product:
            product.category = str(row["category"])
            updated += 1

    db.session.commit()

    print("Categories updated successfully!")
    print("Total products updated:", updated)