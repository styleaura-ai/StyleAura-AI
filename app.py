import os
import pandas as pd

from flask import Flask, render_template, request, redirect, url_for, flash, session
from flask_sqlalchemy import SQLAlchemy
from flask_login import (
    LoginManager, UserMixin, login_user, logout_user,
    login_required, current_user
)
from werkzeug.security import generate_password_hash, check_password_hash
from sqlalchemy import inspect, text
from urllib.parse import urlparse


# ---------------- APPLICATION SETUP ----------------

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

app = Flask(__name__, template_folder="templates", static_folder="static")

ADMIN_EMAIL = os.environ.get("ADMIN_EMAIL", "")
@app.context_processor
def inject_admin_email():
    return {"ADMIN_EMAIL": ADMIN_EMAIL}

app.config["SECRET_KEY"] = os.environ.get(
    "SECRET_KEY", "change-this-development-secret"
)

app.config["SQLALCHEMY_DATABASE_URI"] = (
    "sqlite:///" + os.path.join(BASE_DIR, "fashion.db")
)

app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db = SQLAlchemy(app)

login_manager = LoginManager(app)
login_manager.login_view = "login"

DATASET_VERSION = "stylesense_new_6_categories_v1"


# ---------------- DATABASE MODELS ----------------

class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password = db.Column(db.String(255), nullable=False)


class Product(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(150), nullable=False)
    gender = db.Column(db.String(20))
    category = db.Column(db.String(80))
    category2 = db.Column(db.String(80))
    colour = db.Column(db.String(50))
    style = db.Column(db.String(80))
    occasion = db.Column(db.String(50))
    price = db.Column(db.Float)
    price2 = db.Column(db.Float, nullable=True)
    image = db.Column(db.String(500))
    image2 = db.Column(db.String(500), nullable=True)


class Wishlist(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(
        db.Integer, db.ForeignKey("user.id"), nullable=False
    )
    product_id = db.Column(
        db.Integer, db.ForeignKey("product.id"), nullable=False
    )

    product = db.relationship("Product", backref="wishlist_items")


class RecommendationHistory(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"))
    preferences = db.Column(db.String(500))
    recommended_at = db.Column(
        db.DateTime, server_default=db.func.now()
    )


class AppSetting(db.Model):
    key = db.Column(db.String(100), primary_key=True)
    value = db.Column(db.String(200), nullable=False)


class ContactMessage(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), nullable=False)
    subject = db.Column(db.String(200), nullable=False)
    message = db.Column(db.Text, nullable=False)
    created_at = db.Column(
        db.DateTime, server_default=db.func.now()
    )


@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))


# ---------------- LOAD NEW DATASET ----------------

def load_products():

    csv_path = os.path.join(BASE_DIR, "aifr_products.csv")

    if not os.path.exists(csv_path):
        raise FileNotFoundError(
            "aifr_products.csv not found in project folder."
        )

    data = pd.read_csv(csv_path)

    required = {
        "id", "name", "gender", "colour",
        "style", "occasion", "price", "image"
    }

    missing = required - set(data.columns)

    if missing:
        raise ValueError(
            f"CSV missing columns: {', '.join(sorted(missing))}"
        )

    data = data.fillna("")

    valid_ids = set()

    for _, row in data.iterrows():

        if not str(row["id"]).strip().isdigit():
            continue

        product_id = int(row["id"])
        valid_ids.add(product_id)

        product = db.session.get(Product, product_id)

        if product is None:
            product = Product(id=product_id)
            db.session.add(product)

        product.name = str(row["name"]).strip()
        product.gender = str(row["gender"]).strip()

        product.category = ""
        product.category2 = ""
        product.price2 = None
        product.image2 = None

        product.colour = str(row["colour"]).strip()
        product.style = str(row["style"]).strip()
        product.occasion = str(row["occasion"]).strip()
        product.price = float(row["price"])

        image_name = os.path.basename(
            str(row["image"]).strip()
        )

        product.image = (
            "/static/images/new_collection/" + image_name
            if image_name else ""
        )

    # Remove products not present in CSV
    old_products = Product.query.filter(
        ~Product.id.in_(valid_ids)
    ).all() if valid_ids else Product.query.all()

    for old_product in old_products:

        Wishlist.query.filter_by(
            product_id=old_product.id
        ).delete(synchronize_session=False)

        db.session.delete(old_product)

    version = AppSetting.query.filter_by(
        key="dataset_version"
    ).first()

    if version is None:
        version = AppSetting(
            key="dataset_version",
            value=DATASET_VERSION
        )
        db.session.add(version)
    else:
        version.value = DATASET_VERSION

    db.session.commit()

    print("NEW DATASET LOADED:", Product.query.count())
    print("DATASET VERSION:", DATASET_VERSION)
    print("CSV FILE:", csv_path)


# ---------------- GLOBAL BUDGET OPTIONS ----------------

def get_budget_options():

    prices = [
        float(row[0])
        for row in db.session.query(Product.price).filter(
            Product.price.isnot(None),
            Product.price > 0,
            Product.price <= 5000
        ).all()
    ]

    if not prices:
        return []

    highest_price = max(prices)

    # Round maximum product price UP to next ₹500
    highest_budget = int((highest_price + 499) // 500) * 500

    highest_budget = min(highest_budget, 5000)

    # Show only the highest two budget options
    ranges = []

    for amount in [highest_budget - 500, highest_budget]:

        if amount <= 0:
            continue

        ranges.append({
            "value": f"{amount - 500}:{amount}",
            "label": f"₹{amount:,}"
        })

    return ranges


# ---------------- RECOMMENDATION ENGINE ----------------

def get_recommendations(
    gender, colour, style, occasion,
    min_budget, max_budget, include_max=False
):

    query = Product.query.filter(
        Product.gender.ilike(gender.strip()),
        Product.colour.ilike(colour.strip()),
        Product.style.ilike(style.strip()),
        Product.occasion.ilike(occasion.strip()),
        Product.price >= min_budget,
        Product.price <= 5000,
        Product.image.isnot(None),
        Product.image != ""
    )

    if include_max:
        query = query.filter(Product.price <= max_budget)
    else:
        query = query.filter(Product.price < max_budget)

    return query.order_by(Product.price.asc()).all()
# ---------------- HOME PAGE ----------------

# WELCOME PAGE
@app.route("/")
def welcome():
    return render_template("welcome.html")


# OLD INDEX PAGE
@app.route("/home")
def index():

    products = Product.query.order_by(
        Product.id.asc()
    ).limit(6).all()

    categories = [
        {"name": "Casual & Everyday", "image": "01_aesthetic_minimal.jpg"},
        {"name": "Korean & Trendy", "image": "02_korean_trendy.jpg"},
        {"name": "Classic & Elegant", "image": "03_old_money_classic.jpg"},
        {"name": "Traditional & Ethnic", "image": "04_traditional_ethnic.jpg"},
        {"name": "Party & Western", "image": "05_party_western.jpg"}
    ]

    return render_template(
        "index.html",
        products=products,
        categories=categories
    )

@app.route("/test")
def test_page():
    return "WELCOME PAGE ROUTE WORKING!"

# ---------------- CATEGORY PRODUCTS ----------------

@app.route("/category/<path:category_name>")
@login_required
def category_products(category_name):

    products = Product.query.filter(
        db.func.lower(db.func.trim(Product.style))
        == category_name.strip().lower(),
        Product.image.isnot(None),
        Product.image != ""
    ).order_by(Product.price.asc()).all()

    return render_template(
        "category_products.html",
        products=products,
        category_name=category_name
    )

# ---------------- REGISTER ----------------

@app.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "POST":

        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        if not name or not email or len(password) < 8:
            flash("Enter valid details and an 8-character password.")
            return redirect(url_for("register"))

        if User.query.filter_by(email=email).first():
            flash("Email already registered.")
            return redirect(url_for("register"))

        user = User(
            name=name,
            email=email,
            password=generate_password_hash(password)
        )

        db.session.add(user)
        db.session.commit()

        flash("Registration successful. Please login.")
        return redirect(url_for("login"))

    return render_template("register.html")


# ---------------- SAFE LOGIN REDIRECT ----------------

def is_safe_next_url(target):

    if not target:
        return False

    parsed = urlparse(target)

    return (
        not parsed.scheme
        and not parsed.netloc
        and target.startswith("/")
        and not target.startswith("//")
    )


# ---------------- LOGIN ----------------

@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "GET":

        next_page = request.args.get("next", "")

        if is_safe_next_url(next_page):
            session["login_next"] = next_page

    if request.method == "POST":

        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        user = User.query.filter_by(email=email).first()

        if user and check_password_hash(user.password, password):

            login_user(user)

            next_page = session.pop("login_next", "")

            if not is_safe_next_url(next_page):
                next_page = request.args.get("next", "")

            if is_safe_next_url(next_page):
                return redirect(next_page)

            return redirect(url_for("preferences"))

        flash("Invalid email or password.")

    return render_template("login.html")


# ---------------- LOGOUT ----------------

@app.route("/logout")
@login_required
def logout():

    logout_user()
    session.clear()

    return redirect(url_for("index"))

# ---------------- RECOMMENDATION HISTORY ----------------

@app.route("/history")
@login_required
def history():

    histories = RecommendationHistory.query.filter_by(
        user_id=current_user.id
    ).order_by(
        RecommendationHistory.recommended_at.desc()
    ).all()

    return render_template(
        "history.html",
        histories=histories
    )
@app.route("/delete-history/<int:record_id>", methods=["POST"])
@login_required
def delete_history(record_id):

    record = RecommendationHistory.query.filter_by(
        id=record_id,
        user_id=current_user.id
    ).first_or_404()

    db.session.delete(record)
    db.session.commit()

    flash("Recommendation history deleted successfully!", "success")

    return redirect(url_for("history"))

# ---------------- USER PREFERENCES ----------------

@app.route("/preferences", methods=["GET", "POST"])
@login_required
def preferences():

    product_options = {}
    product_prices = {}

    products = Product.query.order_by(Product.id.asc()).all()

    for product in products:

        if not all([
            product.gender,
            product.colour,
            product.style,
            product.occasion
        ]):
            continue

        product_options.setdefault(
            product.gender, {}
        ).setdefault(
            product.colour, {}
        ).setdefault(
            product.style, set()
        ).add(product.occasion)

        if product.price is not None and float(product.price) > 0:

            product_prices.setdefault(
                product.gender, {}
            ).setdefault(
                product.colour, {}
            ).setdefault(
                product.style, {}
            ).setdefault(
                product.occasion, []
            ).append(float(product.price))

    # Convert sets into sorted lists
    for gender_key in product_options:

        for colour_key in product_options[gender_key]:

            for style_key in product_options[gender_key][colour_key]:

                product_options[gender_key][colour_key][style_key] = sorted(
                    product_options[gender_key][colour_key][style_key]
                )

    # GET request
    if request.method == "GET":

        session["selected_photos"] = {}

        selected_style = request.args.get(
            "style", ""
        ).strip()

        return render_template(
            "preferences.html",
            selected_style=selected_style,
            product_options=product_options,
            product_prices=product_prices,
            budget_options=get_budget_options()
        )

    # POST request
    gender = request.form.get("gender", "").strip()
    colour = request.form.get("colour", "").strip()
    style = request.form.get("style", "").strip()
    occasion = request.form.get("occasion", "").strip()
    budget_value = request.form.get("budget_value", "").strip()

    if not all([gender, colour, style, occasion, budget_value]):

        flash("Please select all fashion preferences.")
        return redirect(url_for("preferences"))

    # Verify exact available combination
    matching_product = Product.query.filter(
        db.func.lower(db.func.trim(Product.gender)) == gender.lower(),
        db.func.lower(db.func.trim(Product.colour)) == colour.lower(),
        db.func.lower(db.func.trim(Product.style)) == style.lower(),
        db.func.lower(db.func.trim(Product.occasion)) == occasion.lower()
    ).first()

    if not matching_product:

        flash("Please select an available product combination.")
        return redirect(url_for("preferences"))

   # Validate selected budget
    try:
        selected_budget = int(budget_value)

    except (ValueError, TypeError):
        flash("Please select a valid budget.")
        return redirect(url_for("preferences"))

    if selected_budget not in [5000] and (
        selected_budget <= 0 or selected_budget > 5000
    ):
        flash("Please select a valid budget.")
        return redirect(url_for("preferences"))

    # Get matching products within selected budget
    results = get_recommendations(
        gender,
        colour,
        style,
        occasion,
        0,
        selected_budget,
        True
    )

    # Get matching products within selected budget
    results = get_recommendations(
    gender,
    colour,
    style,
    occasion,
    0,
    selected_budget,
    True
)
    # Save recommendation IDs
    session["recommendation_ids"] = [
        product.id for product in results
    ]

    session["selected_photos"] = {}

    # Save recommendation history
    history = RecommendationHistory(
    user_id=current_user.id,
    preferences=(
        f"{gender}, {colour}, {style}, "
        f"{occasion}, Budget: ₹{selected_budget}"
    )
)

    db.session.add(history)
    db.session.commit()

    if not results:

        flash(
            "No products match your selected preferences "
            "and budget. Please try another budget."
        )

    return redirect(url_for("recommendations"))


# ---------------- RECOMMENDATION RESULTS ----------------

@app.route("/recommendations")
@login_required
def recommendations():

    ids = session.get("recommendation_ids", [])

    products = []

    for product_id in ids:

        product = db.session.get(Product, product_id)

        if product:
            products.append(product)

    return render_template(
        "recommendations.html",
        products=products,
        selected_photos=session.get("selected_photos", {})
    )
# ---------------- PRODUCT DETAILS ----------------

@app.route("/product/<int:product_id>")
@login_required
def product_details(product_id):

    product = db.session.get(Product, product_id)

    if not product:
        flash("Product not found.")
        return redirect(url_for("recommendations"))

    return render_template(
        "product_details.html",
        product=product
    )


# ---------------- SELECT PRODUCT PHOTO ----------------

@app.route("/select-photo/<int:product_id>", methods=["POST"])
@login_required
def select_photo(product_id):

    product = db.session.get(Product, product_id)

    if (
        not product
        or product_id not in session.get("recommendation_ids", [])
    ):
        flash("Product not found in your recommendations.")
        return redirect(url_for("recommendations"))

    selected_image = request.form.get("selected_image")

    if selected_image not in [product.image, product.image2]:

        flash("Please select one of the available product photos.")
        return redirect(url_for("recommendations"))

    selected_photos = session.get("selected_photos", {})

    selected_photos[str(product.id)] = selected_image

    session["selected_photos"] = selected_photos

    flash("Photo selected successfully.")

    return redirect(url_for("recommendations"))


# ---------------- ADD TO WISHLIST ----------------

@app.route(
    "/wishlist/add/<int:product_id>",
    methods=["POST"],
    endpoint="add_to_wishlist"
)
@login_required
def add_wishlist(product_id):

    product = db.session.get(Product, product_id)

    if not product:
        flash("Product not found.")
        return redirect(url_for("index"))

    existing = Wishlist.query.filter_by(
        user_id=current_user.id,
        product_id=product_id
    ).first()

    if not existing:

        item = Wishlist(
            user_id=current_user.id,
            product_id=product_id
        )

        db.session.add(item)
        db.session.commit()

        flash("Product added to wishlist.")

    else:

        flash("Product is already in your wishlist.")

    return redirect(request.referrer or url_for("wishlist"))


# ---------------- VIEW WISHLIST ----------------

@app.route("/wishlist")
@login_required
def wishlist():

    items = Wishlist.query.filter_by(
        user_id=current_user.id
    ).all()

    return render_template(
        "wishlist.html",
        items=items
    )


# ---------------- REMOVE FROM WISHLIST ----------------

@app.route("/wishlist/remove/<int:product_id>", methods=["POST"])
@login_required
def remove_wishlist(product_id):

    item = Wishlist.query.filter_by(
        user_id=current_user.id,
        product_id=product_id
    ).first()

    if item:

        db.session.delete(item)
        db.session.commit()

        flash("Product removed from wishlist.")

    return redirect(url_for("wishlist"))


# ---------------- USER PROFILE ----------------

@app.route("/profile")
@login_required
def profile():

    return render_template(
        "profile.html",
        user=current_user
    )


# ---------------- EDIT PROFILE ----------------

@app.route("/edit-profile", methods=["GET", "POST"])
@login_required
def edit_profile():

    if request.method == "POST":

        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()

        existing_user = User.query.filter(
            User.email == email,
            User.id != current_user.id
        ).first()

        if not name or not email:

            flash("Please fill all fields.")

        elif existing_user:

            flash("This email is already registered.")

        else:

            current_user.name = name
            current_user.email = email

            db.session.commit()

            flash("Profile updated successfully!")
            return redirect(url_for("profile"))

    return render_template(
        "edit_profile.html",
        user=current_user
    )


# ---------------- CONTACT US ----------------

@app.route("/contact", methods=["GET", "POST"])
def contact():

    if request.method == "POST":

        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip()
        subject = request.form.get("subject", "").strip()
        message = request.form.get("message", "").strip()

        if not name or not email or not subject or not message:

            flash("Please fill in all fields.")
            return redirect(url_for("contact"))

        new_message = ContactMessage(
            name=name,
            email=email,
            subject=subject,
            message=message
        )

        db.session.add(new_message)
        db.session.commit()

        flash("Your message has been sent successfully!")
        return redirect(url_for("contact"))

    return render_template("contact.html")
# ---------------- ADMIN MESSAGES ----------------

@app.route("/admin/messages")
@login_required
def admin_messages():

    if current_user.email != ADMIN_EMAIL:

        flash("You are not authorized to access the Admin Dashboard.")
        return redirect(url_for("index"))

    messages = ContactMessage.query.order_by(
        ContactMessage.created_at.desc()
    ).all()

    recent_users = User.query.order_by(
        User.id.desc()
    ).limit(5).all()

    recent_products = Product.query.order_by(
        Product.id.desc()
    ).limit(5).all()

    total_users = User.query.count()
    total_products = Product.query.count()

    return render_template(
        "admin_messages.html",
        messages=messages,
        recent_users=recent_users,
        recent_products=recent_products,
        total_users=total_users,
        total_products=total_products
    )


# ---------------- DELETE CONTACT MESSAGE ----------------

@app.route(
    "/admin/messages/delete/<int:message_id>",
    methods=["POST"]
)
@login_required
def delete_contact_message(message_id):

    if current_user.email != ADMIN_EMAIL:

        flash("You are not authorized.")
        return redirect(url_for("index"))

    message = db.session.get(ContactMessage, message_id)

    if message:

        db.session.delete(message)
        db.session.commit()

        flash("Message deleted successfully.")

    else:

        flash("Message not found.")

    return redirect(url_for("admin_messages"))


# ---------------- DATABASE INITIALIZATION ----------------

with app.app_context():

    db.create_all()

    # Check existing product table columns
    inspector = inspect(db.engine)

    if "product" in inspector.get_table_names():

        columns = [
            column["name"]
            for column in inspector.get_columns("product")
        ]

        if "gender" not in columns:
            db.session.execute(
                text("ALTER TABLE product ADD COLUMN gender VARCHAR(20)")
            )

        if "image2" not in columns:
            db.session.execute(
                text("ALTER TABLE product ADD COLUMN image2 VARCHAR(500)")
            )

        if "price2" not in columns:
            db.session.execute(
                text("ALTER TABLE product ADD COLUMN price2 FLOAT")
            )

        db.session.commit()

    # Load CSV products
    load_products()


# ---------------- RUN APPLICATION ----------------

if __name__ == "__main__":

    print("\n========== ALL FLASK ROUTES ==========")
    print(app.url_map)
    print("======================================\n")

    app.run(
        host="0.0.0.0",
        port=5000,
        debug=True,
        use_reloader=False
    )