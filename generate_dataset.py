import pandas as pd
import os

genders = ["Male", "Female"]

colors = [
    "Black", "White", "Blue", "Red",
    "Green", "Pink", "Yellow"
]

styles = [
    "Aesthetic & Minimal",
    "Korean & Trendy",
    "Old Money & Classic",
    "Traditional & Ethnic",
    "Party & Western",
    "Vintage & Retro"
]

occasions = [
    "Daily", "Party", "Office", "Wedding", "Festival"
]

products = []
product_id = 1

for gender in genders:
    for color in colors:
        for style in styles:
            for occasion in occasions:

                price = 799 + ((product_id * 137) % 4200)

                products.append({
                    "id": product_id,
                    "name": f"{color} {style} {gender} Outfit",
                    "gender": gender,
                    "category": style,
                    "color": color,
                    "style": style,
                    "occasion": occasion,
                    "price": price,
                    "price2": price + 100,
                    "image": f"/static/images/new_collection/product_{product_id}_1.jpg",
                    "image2": f"/static/images/new_collection/product_{product_id}_2.jpg"
                })

                product_id += 1

df = pd.DataFrame(products)

df.to_csv("fashion_products.csv", index=False)

os.makedirs("static/images/new_collection", exist_ok=True)

print("Dataset created successfully!")
print("Total products:", len(df))
print("Total image paths:", len(df) * 2)