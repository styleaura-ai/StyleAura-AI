STYLESENSE PHOTO MAPPING PACKAGE

This package maps 110 of the 130 CSV products to one available individual photo each.
Matching is based on visible gender + dominant colour in the contact sheet.
Exact garment category is NOT guaranteed for every image; see photo_match_report.csv.
The 6 couple/category images are excluded. Original fashion_products.csv is not changed.

HOW TO USE
1. Extract this ZIP into your project folder (AI_Fashion_Recommendation).
2. Open PowerShell/VS Code terminal in the project folder with venv active.
3. Run: python apply_photo_mapping.py
4. This creates:
   - static/images/new_collection/matched/ (110 renamed images)
   - fashion_products_photo_matched.csv
5. Do not replace fashion_products.csv yet.
6. app.py must be changed to load the new CSV. Upload app.py here so the correct minimal change can be prepared.

There are 20 products with no safe gender+colour photo match. image2 is blank because no second distinct matching photo was available. This avoids duplicating or inventing a second image.
