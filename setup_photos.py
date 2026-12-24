import os
import pandas as pd

PHOTO_DIR = "static/images/new_collection"

files = sorted([
    f for f in os.listdir(PHOTO_DIR)
    if f.lower().endswith((".jpg", ".jpeg", ".png", ".webp"))
    and not f.startswith(("01_", "02_", "03_", "04_", "05_", "06_"))
])

pd.DataFrame({"filename": files}).to_csv(
    "photo_inventory.csv", index=False
)

print("USABLE PHOTOS:", len(files))
print("COUPLE PHOTOS EXCLUDED: 6")
print("PHOTO INVENTORY READY!")