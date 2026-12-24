import pandas as pd

df = pd.read_csv("fashion_products.csv")

df.columns = df.columns.str.strip()

df["category"] = df["category"].astype(str).str.strip()
df["category2"] = df["category2"].astype(str).str.strip()

same = df[
    df["category"].str.lower() ==
    df["category2"].str.lower()
]

print("TOTAL PRODUCTS:", len(df))
print("SAME CATEGORY PRODUCTS:", len(same))

if len(same) > 0:
    print("\nPRODUCTS WITH SAME CATEGORY:")
    print(same[["id", "name", "category", "category2"]].to_string(index=False))
else:
    print("\nAll products have different categories!")