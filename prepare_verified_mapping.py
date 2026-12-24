from pathlib import Path
import argparse
import shutil
import pandas as pd

ROOT = Path(__file__).resolve().parent
PROJECT = Path.cwd()
PHOTO_DIR = ROOT / 'source_photos'
BASE_CSV = PROJECT / 'fashion_products_photo_matched.csv'
ASSIGNMENTS = ROOT / 'photo_assignments.csv'
OUTPUT_CSV = PROJECT / 'fashion_products_verified_photos.csv'
DEST_DIR = PROJECT / 'static' / 'images' / 'new_collection' / 'verified'
IMAGE_EXTS = {'.jpg', '.jpeg', '.png', '.webp'}

# The six category banner images are not product photos, so exclude them.
BANNER_PREFIXES = ('01_', '02_', '03_', '04_', '05_', '06_')

def photo_files():
    if not PHOTO_DIR.exists():
        raise SystemExit(f'Photo folder not found: {PHOTO_DIR}')
    return sorted(p.name for p in PHOTO_DIR.iterdir()
                  if p.is_file() and p.suffix.lower() in IMAGE_EXTS
                  and not p.name.startswith(BANNER_PREFIXES))

def create_template():
    if not BASE_CSV.exists():
        raise SystemExit(f'CSV not found: {BASE_CSV}\nPut this script in your project folder and keep fashion_products_photo_matched.csv there.')
    products = pd.read_csv(BASE_CSV).fillna('')
    required = ['id', 'name', 'gender', 'colour', 'category', 'category2', 'style', 'occasion']
    missing = [c for c in required if c not in products.columns]
    if missing:
        raise SystemExit('CSV missing columns: ' + ', '.join(missing))
    photos = photo_files()
    inventory = pd.DataFrame({'photo_filename': photos})
    inventory.to_csv(ROOT / 'photo_inventory.csv', index=False)
    template = products[required].copy()
    template['photo1_filename'] = ''
    template['photo2_filename'] = ''
    template['verified'] = 'NO'
    template['verification_notes'] = ''
    template.to_csv(ASSIGNMENTS, index=False)
    print('TEMPLATE CREATED:', ASSIGNMENTS)
    print('PRODUCTS:', len(template))
    print('PRODUCT PHOTOS AVAILABLE:', len(photos))
    print('Photo inventory:', ROOT / 'photo_inventory.csv')
    print('IMPORTANT: Fill photo1_filename/photo2_filename only after visually checking gender, colour and garment category.')

def apply_mapping():
    if not BASE_CSV.exists() or not ASSIGNMENTS.exists():
        raise SystemExit('Missing CSV or photo_assignments.csv. Run: python prepare_verified_mapping.py --init')
    products = pd.read_csv(BASE_CSV).fillna('')
    mapping = pd.read_csv(ASSIGNMENTS).fillna('')
    photos = set(photo_files())
    if 'verified' not in mapping.columns:
        raise SystemExit('photo_assignments.csv needs a verified column.')
    approved = mapping[mapping['verified'].astype(str).str.strip().str.upper().eq('YES')].copy()
    if approved.empty:
        raise SystemExit('No verified rows yet. Set verified=YES only after checking the photos.')
    used = []
    for col in ('photo1_filename', 'photo2_filename'):
        for name in approved[col].astype(str).str.strip():
            if name:
                if name not in photos:
                    raise SystemExit(f'Photo not found in source_photos: {name}')
                used.append(name)
    duplicates = sorted({n for n in used if used.count(n) > 1})
    if duplicates:
        raise SystemExit('A photo is assigned more than once: ' + ', '.join(duplicates))

    # Only use verified rows. Unverified products retain their current CSV image paths.
    approved['id'] = approved['id'].astype(int)
    products['id'] = pd.to_numeric(products['id'], errors='coerce')
    DEST_DIR.mkdir(parents=True, exist_ok=True)
    for _, row in approved.iterrows():
        pid = int(row['id'])
        product_index = products.index[products['id'].eq(pid)]
        if len(product_index) != 1:
            raise SystemExit(f'Product ID {pid} missing or duplicated in base CSV.')
        for source_col, target_col in (('photo1_filename', 'image'), ('photo2_filename', 'image2')):
            filename = str(row[source_col]).strip()
            if filename:
                shutil.copy2(PHOTO_DIR / filename, DEST_DIR / filename)
                products.loc[product_index[0], target_col] = f'/static/images/new_collection/verified/{filename}'
            else:
                products.loc[product_index[0], target_col] = ''
    products['id'] = products['id'].astype('Int64')
    products.to_csv(OUTPUT_CSV, index=False)
    print('VERIFIED CSV CREATED:', OUTPUT_CSV)
    print('Verified products:', len(approved))
    print('Photos copied:', len(used))
    print('Unverified products were left unchanged; original CSV was not overwritten.')

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Create/apply manually verified StyleSense photo mapping.')
    parser.add_argument('--init', action='store_true', help='Create product mapping template and photo inventory.')
    parser.add_argument('--apply', action='store_true', help='Apply only rows marked verified=YES.')
    args = parser.parse_args()
    if args.apply:
        apply_mapping()
    else:
        create_template()
