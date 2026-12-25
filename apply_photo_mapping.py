from pathlib import Path
import shutil

ROOT = Path(__file__).resolve().parent
PROJECT = Path.cwd()

source_photos = ROOT / "mapped_photos"
target_photos = PROJECT / "static" / "images" / "new_collection" / "matched"

source_csv = ROOT / "fashion_products_photo_matched.csv"
target_csv = PROJECT / "fashion_products_photo_matched.csv"

if not source_photos.exists():
    raise SystemExit("ERROR: mapped_photos folder not found!")

if not source_csv.exists():
    raise SystemExit("ERROR: Matched CSV not found!")

target_photos.mkdir(parents=True, exist_ok=True)

count = 0

for photo in source_photos.iterdir():
    if photo.is_file() and photo.suffix.lower() in (".jpg", ".jpeg", ".png", ".webp"):
        destination = target_photos / photo.name

        if photo.resolve() != destination.resolve():
            shutil.copy2(photo, destination)

        count += 1

# Copy CSV only if source and destination are different.
if source_csv.resolve() != target_csv.resolve():
    shutil.copy2(source_csv, target_csv)

print("PHOTO SETUP COMPLETE")
print("Photos copied:", count)
print("CSV available:", target_csv)
print("Original fashion_products.csv NOT changed.")
print("Next: Update app.py to load matched CSV.")