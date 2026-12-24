import csv
import shutil
from pathlib import Path
from datetime import datetime

CSV_FILE = Path("aifr_products.csv")

# Photo પ્રમાણે Male IDs
MALE_IDS = {
    3, 6, 7, 8, 11, 13, 14, 31, 36, 38,
    41, 43, 44, 121, 123, 126, 127, 128,
    131, 133, 134, 158, 163, 166, 169, 170,
    216, 354, 421, 422, 423, 424, 425, 426,
    427, 428, 429, 430, 431, 432, 433, 434
}

# Photo પ્રમાણે Female IDs
FEMALE_IDS = {
    151, 153, 156, 157, 161, 164, 211, 217,
    218, 221, 223, 224, 226, 229, 241, 243,
    246, 247, 248, 253, 254, 259, 260, 262,
    264, 331, 333, 336, 337, 338, 341, 343,
    344, 346, 349, 350, 352, 361, 363, 366,
    367, 368, 371, 373, 374, 376, 379, 380,
    382, 384, 435, 436, 437, 438, 439, 440,
    441, 442, 443, 444, 445, 446
}

if not CSV_FILE.exists():
    raise SystemExit("ERROR: aifr_products.csv file not found!")

# Backup
backup = CSV_FILE.with_name(
    f"aifr_products_backup_{datetime.now():%Y%m%d_%H%M%S}.csv"
)
shutil.copy2(CSV_FILE, backup)

updated = []

with CSV_FILE.open("r", newline="", encoding="utf-8-sig") as f:
    reader = csv.DictReader(f)
    rows = list(reader)
    fieldnames = reader.fieldnames

for row in rows:
    product_id = int(row["id"])

    if product_id in MALE_IDS:
        row["gender"] = "Male"
        updated.append(product_id)

    elif product_id in FEMALE_IDS:
        row["gender"] = "Female"
        updated.append(product_id)

with CSV_FILE.open("w", newline="", encoding="utf-8-sig") as f:
    writer = csv.DictWriter(f, fieldnames=fieldnames)
    writer.writeheader()
    writer.writerows(rows)

print("GENDER UPDATE COMPLETED!")
print("Updated products:", len(updated))
print("Backup file:", backup.name)