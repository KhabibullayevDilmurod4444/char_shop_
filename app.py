import os
import re
import sqlite3
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, session, flash, abort
from werkzeug.security import generate_password_hash, check_password_hash

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
DB_PATH = os.path.join(BASE_DIR, "drivex.db")

app = Flask(__name__)
app.secret_key = os.environ.get("FLASK_SECRET_KEY", "change-this-secret-before-deploying")
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
# Enable HTTPS-only cookies in production:
app.config["SESSION_COOKIE_SECURE"] = os.environ.get("FLASK_HTTPS_ONLY", "0") == "1"

CATEGORIES = {
    "track": "TRACK",
    "suv": "SUV",
    "sedan": "SEDAN",
    "moto": "MOTO",
}

SEED_CARS = [
    # TRACK / pickup & special vehicles
    ("Ford F-150 Raptor", "track", 92000, "3.5L V6 EcoBoost • 450 HP • 4WD", "https://images.unsplash.com/photo-1551830820-330a71b99659?auto=format&fit=crop&w=1200&q=85", "Yuqori quvvatli off-road pikap."),
    ("Toyota Hilux Adventure", "track", 46500, "2.8L Diesel • 204 HP • 4WD", "https://images.unsplash.com/photo-1519641471654-76ce0107ad1b?auto=format&fit=crop&w=1200&q=85", "Mustahkam va ishonchli pikap."),
    ("Jeep Gladiator Rubicon", "track", 58500, "3.6L V6 • 285 HP • 4WD", "https://images.unsplash.com/photo-1533473359331-0135ef1b58bf?auto=format&fit=crop&w=1200&q=85", "Sarguzashtlar uchun maxsus 4x4 pikap."),
    ("RAM 1500 TRX", "track", 98500, "6.2L Supercharged V8 • 702 HP", "https://images.unsplash.com/photo-1519641471654-76ce0107ad1b?auto=format&fit=crop&w=1200&q=85", "Katta quvvat va agressiv dizayn."),
    ("Chevrolet Colorado ZR2", "track", 44000, "2.7L Turbo • 310 HP • 4WD", "https://images.unsplash.com/photo-1551830820-330a71b99659?auto=format&fit=crop&w=1200&q=85", "Off-road yo‘llar uchun tayyorlangan pikap."),
    ("Mercedes-Benz Unimog", "track", 165000, "Heavy-duty • 4x4 • Off-road", "https://images.unsplash.com/photo-1533473359331-0135ef1b58bf?auto=format&fit=crop&w=1200&q=85", "Maxsus vazifalar uchun ekstremal texnika."),
    # SUV
    ("Mercedes-Benz G-Class", "suv", 185000, "4.0L V8 • 585 HP • AWD", "https://images.unsplash.com/photo-1520031441872-265f9bc5f147?auto=format&fit=crop&w=1200&q=85", "Luxury darajadagi off-road SUV."),
    ("Toyota Land Cruiser 300", "suv", 118000, "3.5L V6 Twin-Turbo • 415 HP • 4WD", "https://images.unsplash.com/photo-1519681393784-d120267933ba?auto=format&fit=crop&w=1200&q=85", "Sayohat va shahar uchun premium SUV."),
    ("Range Rover Sport", "suv", 112000, "3.0L Turbo • 395 HP • AWD", "https://images.unsplash.com/photo-1519641471654-76ce0107ad1b?auto=format&fit=crop&w=1200&q=85", "Zamonaviy britan hashamati va quvvat."),
    ("BMW X7 M60i", "suv", 109000, "4.4L V8 • 523 HP • xDrive", "https://images.unsplash.com/photo-1519641471654-76ce0107ad1b?auto=format&fit=crop&w=1200&q=85", "Keng salonli sport xarakteridagi SUV."),
    ("Porsche Cayenne Turbo", "suv", 132000, "4.0L V8 • 541 HP • AWD", "https://images.unsplash.com/photo-1503376780353-7e6692767b70?auto=format&fit=crop&w=1200&q=85", "Sport avtomobil dinamikasiga ega SUV."),
    ("Lamborghini Urus", "suv", 235000, "4.0L V8 Twin-Turbo • 657 HP", "https://images.unsplash.com/photo-1519641471654-76ce0107ad1b?auto=format&fit=crop&w=1200&q=85", "Super-SUV uslubi va yuqori tezlanish."),
    # SEDAN
    ("BMW M5 Competition", "sedan", 124000, "4.4L V8 • 617 HP • xDrive", "https://images.unsplash.com/photo-1555215695-3004980ad54e?auto=format&fit=crop&w=1200&q=85", "Sport xarakteri va biznes komforti."),
    ("Porsche Panamera", "sedan", 112000, "2.9L V6 • 348 HP • RWD", "https://images.unsplash.com/photo-1503376780353-7e6692767b70?auto=format&fit=crop&w=1200&q=85", "Nafis dizayn va aniq boshqaruv."),
    ("Mercedes-Benz S-Class", "sedan", 128000, "3.0L Inline-6 • 442 HP • AWD", "https://images.unsplash.com/photo-1563720223185-11003d516935?auto=format&fit=crop&w=1200&q=85", "Flagman sedan: komfort va texnologiya."),
    ("Audi RS7 Sportback", "sedan", 126000, "4.0L V8 • 591 HP • quattro", "https://images.unsplash.com/photo-1606664515524-ed2f786a0bd6?auto=format&fit=crop&w=1200&q=85", "Sportback kuzovi va quattro tortish tizimi."),
    ("Lexus LS 500", "sedan", 89500, "3.5L V6 Twin-Turbo • 416 HP", "https://images.unsplash.com/photo-1618843479313-40f8afb4b4d8?auto=format&fit=crop&w=1200&q=85", "Sokin yurish va yaponcha aniqlik."),
    ("Tesla Model S Plaid", "sedan", 89990, "Tri-Motor Electric • 1,020 HP • AWD", "https://images.unsplash.com/photo-1560958089-b8a1929cef5f?auto=format&fit=crop&w=1200&q=85", "Elektr quvvati va yuqori texnologiyalar."),
    ("Rolls-Royce Ghost", "sedan", 340000, "6.75L V12 • Luxury • RWD", "https://images.unsplash.com/photo-1631295868223-63265b40d9e4?auto=format&fit=crop&w=1200&q=85", "Qo‘lda ishlangan ultra-premium sedan."),
    # MOTO
    ("Ducati Panigale V4", "moto", 28500, "1103cc • V4 • Sport", "https://images.unsplash.com/photo-1558981806-ec527fa84c39?auto=format&fit=crop&w=1200&q=85", "Trekk uchun yuqori unumli sport moto."),
    ("BMW R 1250 GS", "moto", 23500, "1254cc • Adventure • ABS", "https://images.unsplash.com/photo-1558981403-c5f9899a28bc?auto=format&fit=crop&w=1200&q=85", "Uzoq masofalar va sarguzashtlar uchun."),
    ("Kawasaki Ninja ZX-10R", "moto", 18500, "998cc • Inline-4 • Sport", "https://images.unsplash.com/photo-1568772585407-9361f9bf3a87?auto=format&fit=crop&w=1200&q=85", "Keskin sport xarakteriga ega superbike."),
    ("Harley-Davidson Fat Boy", "moto", 21500, "1868cc V-Twin • Cruiser", "https://images.unsplash.com/photo-1558981403-c5f9899a28bc?auto=format&fit=crop&w=1200&q=85", "Klassik cruiser uslubi va kuchli motor."),
    ("Yamaha YZF-R1", "moto", 19500, "998cc • Crossplane • Sport", "https://images.unsplash.com/photo-1568772585407-9361f9bf3a87?auto=format&fit=crop&w=1200&q=85", "Poyga texnologiyalaridan ilhomlangan sport moto."),
]

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn

def init_db():
    with get_db() as db:
        db.executescript("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            login TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            is_admin INTEGER NOT NULL DEFAULT 0
        );
        CREATE TABLE IF NOT EXISTS cars (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            category TEXT NOT NULL,
            price INTEGER NOT NULL,
            specs TEXT NOT NULL,
            image_url TEXT NOT NULL,
            description TEXT NOT NULL,
            active INTEGER NOT NULL DEFAULT 1
        );
        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            car_id INTEGER NOT NULL,
            quantity INTEGER NOT NULL DEFAULT 1,
            status TEXT NOT NULL DEFAULT 'Yangi',
            delivery_address TEXT NOT NULL,
            latitude REAL,
            longitude REAL,
            payment_method TEXT NOT NULL DEFAULT 'Karta (demo)',
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(user_id) REFERENCES users(id),
            FOREIGN KEY(car_id) REFERENCES cars(id)
        );
        """)
        count = db.execute("SELECT COUNT(*) AS n FROM cars").fetchone()["n"]
        if count == 0:
            db.executemany(
                "INSERT INTO cars (name, category, price, specs, image_url, description) VALUES (?, ?, ?, ?, ?, ?)",
                SEED_CARS
            )
        # Admin account can be overridden through environment variables.
        admin_login = os.environ.get("DRIVEX_ADMIN_LOGIN", "admin")
        admin_password = os.environ.get("DRIVEX_ADMIN_PASSWORD", "ChangeMe123!")
        admin = db.execute("SELECT id FROM users WHERE login = ?", (admin_login,)).fetchone()
        if not admin:
            db.execute(
                "INSERT INTO users (login, password_hash, is_admin) VALUES (?, ?, 1)",
                (admin_login, generate_password_hash(admin_password))
            )

init_db()

@app.before_request
def require_registration_first():
    # First-time visitors must register before accessing the store.
    allowed = {"register", "login", "admin_register", "static"}
    if request.endpoint and request.endpoint not in allowed and "user_id" not in session:
        return redirect(url_for("register"))

def login_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if "user_id" not in session:
            flash("Davom etish uchun tizimga kiring.", "warning")
            return redirect(url_for("login", next=request.path))
        return fn(*args, **kwargs)
    return wrapper

def admin_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not session.get("is_admin"):
            abort(403)
        return fn(*args, **kwargs)
    return wrapper

@app.context_processor
def inject_globals():
    return {
        "categories": CATEGORIES,
        "cart_count": len(session.get("cart", [])),
        "current_user": session.get("login"),
        "is_admin": session.get("is_admin", False),
    }

@app.route("/")
def index():
    category = request.args.get("category", "")
    with get_db() as db:
        if category in CATEGORIES:
            cars = db.execute("SELECT * FROM cars WHERE active=1 AND category=? ORDER BY name COLLATE NOCASE", (category,)).fetchall()
        else:
            cars = db.execute("SELECT * FROM cars WHERE active=1 ORDER BY name COLLATE NOCASE").fetchall()
        category_groups = {}
        if not category:
            for key in CATEGORIES:
                category_groups[key] = db.execute(
                    "SELECT * FROM cars WHERE active=1 AND category=? ORDER BY name COLLATE NOCASE", (key,)
                ).fetchall()
    return render_template("index.html", cars=cars, selected_category=category, category_groups=category_groups if not category else {})

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        login = request.form.get("login", "").strip()
        password = request.form.get("password", "")
        if len(login) < 3:
            flash("Login kamida 3 ta belgidan iborat bo‘lsin.", "error")
        elif len(password) < 8:
            flash("Parol kamida 8 ta belgidan iborat bo‘lishi kerak.", "error")
        else:
            try:
                with get_db() as db:
                    db.execute(
                        "INSERT INTO users (login, password_hash) VALUES (?, ?)",
                        (login, generate_password_hash(password))
                    )
                with get_db() as db:
                    user = db.execute("SELECT * FROM users WHERE login = ?", (login,)).fetchone()
                session.clear()
                session["user_id"] = user["id"]
                session["login"] = user["login"]
                session["is_admin"] = bool(user["is_admin"])
                session["cart"] = []
                flash("Ro‘yxatdan o‘tish muvaffaqiyatli. DriveX’ga xush kelibsiz!", "success")
                return redirect(url_for("index"))
            except sqlite3.IntegrityError:
                flash("Bu login band. Boshqa login tanlang.", "error")
    return render_template("auth.html", mode="register")


@app.route("/admin/register", methods=["GET", "POST"])
def admin_register():
    # Admin enrollment is protected by a secret key configured on the server.
    if request.method == "POST":
        login_value = request.form.get("login", "").strip()
        password = request.form.get("password", "")
        enrollment_key = request.form.get("enrollment_key", "")
        expected_key = os.environ.get("DRIVEX_ADMIN_ENROLLMENT_KEY", "")
        if not expected_key:
            flash("Admin ro‘yxatdan o‘tishi serverda DRIVEX_ADMIN_ENROLLMENT_KEY sozlanmaguncha yopiq.", "error")
        elif enrollment_key != expected_key:
            flash("Admin ro‘yxatdan o‘tish kaliti noto‘g‘ri.", "error")
        elif len(login_value) < 3:
            flash("Admin login kamida 3 ta belgidan iborat bo‘lsin.", "error")
        elif len(password) < 12:
            flash("Admin paroli kamida 12 ta belgidan iborat bo‘lishi kerak.", "error")
        else:
            try:
                with get_db() as db:
                    db.execute(
                        "INSERT INTO users (login, password_hash, is_admin) VALUES (?, ?, 1)",
                        (login_value, generate_password_hash(password))
                    )
                flash("Admin hisobi yaratildi. Endi admin login orqali kiring.", "success")
                return redirect(url_for("login"))
            except sqlite3.IntegrityError:
                flash("Bu login band. Boshqa login tanlang.", "error")
    return render_template("auth.html", mode="admin_register")

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        login_value = request.form.get("login", "").strip()
        password = request.form.get("password", "")
        with get_db() as db:
            user = db.execute("SELECT * FROM users WHERE login=?", (login_value,)).fetchone()
        if user and check_password_hash(user["password_hash"], password):
            session.clear()
            session["user_id"] = user["id"]
            session["login"] = user["login"]
            session["is_admin"] = bool(user["is_admin"])
            session["cart"] = []
            flash("Xush kelibsiz!", "success")
            return redirect(url_for("admin_dashboard" if user["is_admin"] else "index"))
        flash("Login yoki parol noto‘g‘ri.", "error")
    return render_template("auth.html", mode="login")

@app.route("/logout")
def logout():
    session.clear()
    flash("Tizimdan chiqdingiz.", "success")
    return redirect(url_for("index"))

@app.route("/cart/add/<int:car_id>", methods=["POST"])
def add_to_cart(car_id):
    with get_db() as db:
        car = db.execute("SELECT id FROM cars WHERE id=? AND active=1", (car_id,)).fetchone()
    if not car:
        abort(404)
    cart = session.get("cart", [])
    cart.append(car_id)
    session["cart"] = cart
    flash("Mashina savatchaga qo‘shildi.", "success")
    return redirect(request.referrer or url_for("index"))

@app.route("/cart/remove/<int:index>", methods=["POST"])
def remove_from_cart(index):
    cart = session.get("cart", [])
    if 0 <= index < len(cart):
        cart.pop(index)
        session["cart"] = cart
    return redirect(url_for("cart"))

@app.route("/cart")
def cart():
    cart_ids = session.get("cart", [])
    cars = []
    total = 0
    with get_db() as db:
        for car_id in cart_ids:
            car = db.execute("SELECT * FROM cars WHERE id=? AND active=1", (car_id,)).fetchone()
            if car:
                cars.append(car)
                total += car["price"]
    return render_template("cart.html", cars=cars, total=total)

@app.route("/checkout", methods=["GET", "POST"])
@login_required
def checkout():
    cart_ids = session.get("cart", [])
    cars = []
    with get_db() as db:
        for car_id in cart_ids:
            car = db.execute("SELECT * FROM cars WHERE id=? AND active=1", (car_id,)).fetchone()
            if car:
                cars.append(car)
    if not cars:
        flash("Savatchangiz bo‘sh.", "warning")
        return redirect(url_for("cart"))
    total = sum(car["price"] for car in cars)
    if request.method == "POST":
        address = request.form.get("address", "").strip()
        lat = request.form.get("latitude", "").strip()
        lng = request.form.get("longitude", "").strip()
        # Demo-only format validation. Never store or transmit card number/CVV.
        card_number = re.sub(r"\s+", "", request.form.get("card_number", ""))
        if not re.fullmatch(r"\d{16}", card_number):
            flash("Demo tekshiruv: karta raqami 16 ta raqamdan iborat bo‘lishi kerak.", "error")
        elif not address:
            flash("Yetkazib berish manzilini kiriting yoki xaritadan belgilang.", "error")
        else:
            # This is not a real payment gateway; the card number is deliberately not stored.
            with get_db() as db:
                for car in cars:
                    db.execute(
                        """INSERT INTO orders (user_id, car_id, delivery_address, latitude, longitude, payment_method)
                           VALUES (?, ?, ?, ?, ?, 'Karta (demo - to‘lov amalga oshirilmagan)')""",
                        (session["user_id"], car["id"], address,
                         float(lat) if lat else None, float(lng) if lng else None)
                    )
            session["cart"] = []
            flash("Buyurtma demo rejimida yaratildi. Haqiqiy to‘lov amalga oshirilmadi.", "success")
            return redirect(url_for("my_orders"))
    return render_template("checkout.html", cars=cars, total=total)

@app.route("/orders")
@login_required
def my_orders():
    with get_db() as db:
        orders = db.execute("""
            SELECT orders.*, cars.name AS car_name, cars.image_url
            FROM orders JOIN cars ON cars.id=orders.car_id
            WHERE orders.user_id=? ORDER BY orders.id DESC
        """, (session["user_id"],)).fetchall()
    return render_template("orders.html", orders=orders, admin=False)

@app.route("/admin")
@login_required
@admin_required
def admin_dashboard():
    with get_db() as db:
        cars = db.execute("SELECT * FROM cars ORDER BY id DESC").fetchall()
        orders = db.execute("""
            SELECT orders.*, users.login, cars.name AS car_name
            FROM orders JOIN users ON users.id=orders.user_id
            JOIN cars ON cars.id=orders.car_id ORDER BY orders.id DESC
        """).fetchall()
    return render_template("admin.html", cars=cars, orders=orders)

@app.route("/admin/cars/add", methods=["POST"])
@login_required
@admin_required
def admin_add_car():
    name = request.form.get("name", "").strip()
    category = request.form.get("category", "")
    specs = request.form.get("specs", "").strip()
    image_url = request.form.get("image_url", "").strip()
    description = request.form.get("description", "").strip()
    try:
        price = int(request.form.get("price", "0"))
    except ValueError:
        price = 0
    if not name or category not in CATEGORIES or price <= 0 or not specs or not image_url:
        flash("Mashina ma’lumotlarini to‘liq va to‘g‘ri kiriting.", "error")
    else:
        with get_db() as db:
            db.execute(
                "INSERT INTO cars (name, category, price, specs, image_url, description) VALUES (?, ?, ?, ?, ?, ?)",
                (name, category, price, specs, image_url, description)
            )
        flash("Yangi mashina qo‘shildi.", "success")
    return redirect(url_for("admin_dashboard"))

@app.route("/admin/cars/<int:car_id>/delete", methods=["POST"])
@login_required
@admin_required
def admin_delete_car(car_id):
    with get_db() as db:
        db.execute("UPDATE cars SET active=0 WHERE id=?", (car_id,))
    flash("Mashina katalogdan yashirildi.", "success")
    return redirect(url_for("admin_dashboard"))

@app.route("/admin/orders/<int:order_id>/status", methods=["POST"])
@login_required
@admin_required
def admin_order_status(order_id):
    status = request.form.get("status", "")
    if status not in {"Yangi", "Tasdiqlandi", "Yetkazilmoqda", "Yakunlandi", "Bekor qilindi"}:
        flash("Noto‘g‘ri buyurtma holati.", "error")
    else:
        with get_db() as db:
            db.execute("UPDATE orders SET status=? WHERE id=?", (status, order_id))
        flash("Buyurtma holati yangilandi.", "success")
    return redirect(url_for("admin_dashboard"))

@app.errorhandler(403)
def forbidden(_):
    return render_template("message.html", title="Ruxsat yo‘q", message="Bu sahifa faqat admin uchun."), 403

if __name__ == "__main__":
    app.run(debug=os.environ.get("FLASK_DEBUG", "0") == "1")
