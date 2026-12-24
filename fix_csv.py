import pandas as pd

df = pd.read_csv("fashion_products.csv")

# Make every product ID unique
df["id"] = range(1, len(df) + 1)

# Save updated CSV
df.to_csv("fashion_products.csv", index=False)

print("CSV Updated Successfully!")
print("Total Products:", len(df))
print("Unique IDs:", df["id"].nunique())