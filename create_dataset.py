import csv
import itertools

genders = ["Male", "Female"]

colors = [
    "Black", "White", "Blue", "Red",
    "Green", "Pink", "Yellow"
]

styles = [
    "Casual", "Formal", "Traditional",
    "Party", "Western"
]

occasions = [
    "Daily", "Party", "Office",
    "Wedding", "Festival"
]

# Suitable clothing categories
male_categories = {
    "Casual": "Shirt",
    "Formal": "Formal Shirt",
    "Traditional": "Kurta",
    "Party": "Party Shirt",
    "Western": "Jeans"
}

female_categories = {
    "Casual": "Top",
    "Formal": "Formal Dress",
    "Traditional": "Kurti",
    "Party": "Party Dress",
    "Western": "Gown"
}

rows = []
product_id = 1

for gender, color, style, occasion in itertools.product(
    genders, colors, styles, occasions
):

    if gender == "Male":
        category = male_categories[style]
    else:
        category = female_categories[style]

    name = f"{color} {style} {category}"

    price1 = 1000
    price2 = 1100

    image1 = f"/static/images/product_{product_id}_1.jpg"
    image2 = f"/static/images/product_{product_id}_2.jpg"

    rows.append({
        "id": product_id,
        "name": name,
        "gender": gender,
        "category": category,
        "color": color,
        "style": style,
        "occasion": occasion,
        "price": price1,
        "price2": price2,
        "image": image1,
        "image2": image2
    })

    product_id += 1

with open(
    "fashion_products_new.csv",
    "w",
    newline="",
    encoding="utf-8"
) as file:

    writer = csv.DictWriter(
        file,
        fieldnames=[
            "id", "name", "gender", "category",
            "color", "style", "occasion",
            "price", "price2", "image", "image2"
        ]
    )

    writer.writeheader()
    writer.writerows(rows)

print("New dataset created successfully!")
print("Total products:", len(rows))