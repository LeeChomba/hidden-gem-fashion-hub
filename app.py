import os, sqlite3, uuid
from pathlib import Path
from functools import wraps
from urllib.parse import quote
from flask import Flask, render_template, request, redirect, url_for, flash, session, abort
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename

BASE = Path(__file__).resolve().parent
DB = BASE / "hidden_gem.db"
UPLOADS = BASE / "static" / "uploads"
UPLOADS.mkdir(parents=True, exist_ok=True)

app = Flask(__name__)
app.config["SECRET_KEY"] = os.getenv("SECRET_KEY", "replace-this-before-deployment")
app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024
app.config["UPLOAD_FOLDER"] = str(UPLOADS)

WHATSAPP_NUMBERS = ["254732574883", "254704161956", "254757184124"]
WHATSAPP_GROUP = "https://chat.whatsapp.com/DmUGlWGyrsS3G6zNeX5haL?s=sh&p=a&iam=2"
CATEGORIES = ["Men", "Women", "Kids", "Clothe of the Week"]
ALLOWED = {"jpg", "jpeg", "png", "webp"}

def db():
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with db() as c:
        c.executescript("""
        CREATE TABLE IF NOT EXISTS users(
          id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL,
          phone TEXT UNIQUE NOT NULL, password TEXT NOT NULL,
          points INTEGER NOT NULL DEFAULT 0, created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS products(
          id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL,
          category TEXT NOT NULL, price REAL NOT NULL, description TEXT DEFAULT '',
          sizes TEXT DEFAULT '', image TEXT DEFAULT '', active INTEGER DEFAULT 1,
          created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS featured_admin(
          id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL,
          bio TEXT DEFAULT '', image TEXT DEFAULT '', active INTEGER DEFAULT 1,
          created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS orders(
          id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER,
          customer_name TEXT NOT NULL, phone TEXT NOT NULL, product_id INTEGER,
          product_name TEXT NOT NULL, quantity INTEGER NOT NULL DEFAULT 1,
          total REAL NOT NULL, status TEXT DEFAULT 'Pending',
          points_awarded INTEGER DEFAULT 0, created_at TEXT DEFAULT CURRENT_TIMESTAMP,
          FOREIGN KEY(user_id) REFERENCES users(id)
        );
        CREATE TABLE IF NOT EXISTS point_log(
          id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL,
          points INTEGER NOT NULL, reason TEXT NOT NULL,
          order_id INTEGER, created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY, value TEXT NOT NULL);
        """)
        defaults = {
          "brand_name": "HIDDEN GEM FASHION HUB 💯💥",
          "tagline": "Your style, your hidden gem.",
          "intro": "A tested and trusted online clothes shopping platform. We bring you stylish, affordable clothing for everyday wear, with new arrivals and special offers on available stock.",
          "delivery": "Delivery and collection options will be confirmed as you order. Errands and drop-shipping arrangements can be discussed with the team.",
          "admin_name": "Hidden Gem Team"
        }
        for k, v in defaults.items():
            c.execute("INSERT OR IGNORE INTO settings(key,value) VALUES(?,?)", (k,v))
        admin_user = os.getenv("ADMIN_USERNAME", "admin")
        admin_pass = os.getenv("ADMIN_PASSWORD", "Hidden3!")
        if not c.execute("SELECT id FROM users WHERE phone=?", ("ADMIN",)).fetchone():
            c.execute("INSERT INTO users(name,phone,password) VALUES(?,?,?)",
                      ("Administrator", "ADMIN", generate_password_hash(admin_pass)))

def setting(key):
    with db() as c:
        row = c.execute("SELECT value FROM settings WHERE key=?", (key,)).fetchone()
    return row["value"] if row else ""

def save_image(file):
    if not file or not file.filename:
        return ""
    ext = file.filename.rsplit(".", 1)[-1].lower() if "." in file.filename else ""
    if ext not in ALLOWED:
        raise ValueError("Use JPG, JPEG, PNG or WEBP images.")
    name = f"{uuid.uuid4().hex}.{ext}"
    file.save(UPLOADS / name)
    return name

def admin_required(fn):
    @wraps(fn)
    def wrapped(*args, **kwargs):
        if not session.get("admin"):
            return redirect(url_for("login"))
        return fn(*args, **kwargs)
    return wrapped

@app.context_processor
def common():
    return {"brand": setting("brand_name"), "group_link": WHATSAPP_GROUP,
            "wa_numbers": WHATSAPP_NUMBERS, "categories": CATEGORIES}

@app.route("/")
def home():
    with db() as c:
        products = c.execute("SELECT * FROM products WHERE active=1 ORDER BY created_at DESC LIMIT 8").fetchall()
        admin = c.execute("SELECT * FROM featured_admin WHERE active=1 ORDER BY id DESC LIMIT 1").fetchone()
    return render_template("index.html", products=products, featured=admin,
                           intro=setting("intro"), tagline=setting("tagline"),
                           delivery=setting("delivery"))

@app.route("/shop")
def shop():
    category = request.args.get("category", "")
    q = request.args.get("q", "").strip()
    sql, args = "SELECT * FROM products WHERE active=1", []
    if category in CATEGORIES:
        sql += " AND category=?"; args.append(category)
    if q:
        sql += " AND (name LIKE ? OR description LIKE ?)"
        args += [f"%{q}%", f"%{q}%"]
    sql += " ORDER BY created_at DESC"
    with db() as c: products = c.execute(sql, args).fetchall()
    return render_template("shop.html", products=products, selected=category, q=q)

@app.route("/product/<int:product_id>")
def product(product_id):
    with db() as c:
        item = c.execute("SELECT * FROM products WHERE id=? AND active=1", (product_id,)).fetchone()
    if not item: abort(404)
    return render_template("product.html", item=item)

@app.route("/register", methods=["GET","POST"])
def register():
    if request.method == "POST":
        name, phone, password = (request.form.get(x,"").strip() for x in ("name","phone","password"))
        phone = phone.replace(" ", "").replace("-", "")
        if not name or not phone or len(password) < 8:
            flash("Enter your name, phone number and a password of at least 8 characters.", "error")
        else:
            try:
                with db() as c:
                    c.execute("INSERT INTO users(name,phone,password) VALUES(?,?,?)",
                              (name, phone, generate_password_hash(password)))
                flash("Account created. You can now sign in.", "success")
                return redirect(url_for("login"))
            except sqlite3.IntegrityError:
                flash("That phone number already has an account.", "error")
    return render_template("auth.html", mode="register")

@app.route("/login", methods=["GET","POST"])
def login():
    if request.method == "POST":
        phone, password = request.form.get("phone","").strip(), request.form.get("password","")
        with db() as c:
            user = c.execute("SELECT * FROM users WHERE phone=?", (phone,)).fetchone()
        if user and check_password_hash(user["password"], password):
            session.clear()
            session["user_id"] = user["id"]
            session["admin"] = user["phone"] == "ADMIN"
            return redirect(url_for("dashboard") if session["admin"] else url_for("account"))
        flash("Incorrect phone number or password.", "error")
    return render_template("auth.html", mode="login")

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("home"))

@app.route("/account")
def account():
    if not session.get("user_id") or session.get("admin"): return redirect(url_for("login"))
    with db() as c:
        user = c.execute("SELECT * FROM users WHERE id=?", (session["user_id"],)).fetchone()
        logs = c.execute("SELECT * FROM point_log WHERE user_id=? ORDER BY id DESC", (user["id"],)).fetchall()
        orders = c.execute("SELECT * FROM orders WHERE user_id=? ORDER BY id DESC", (user["id"],)).fetchall()
    return render_template("account.html", user=user, logs=logs, orders=orders)

@app.route("/order/<int:product_id>", methods=["POST"])
def place_order(product_id):
    with db() as c:
        item = c.execute("SELECT * FROM products WHERE id=? AND active=1", (product_id,)).fetchone()
    if not item: abort(404)
    name = request.form.get("name","").strip()
    phone = request.form.get("phone","").strip()
    qty = max(1, min(20, int(request.form.get("quantity", 1))))
    if not name or not phone:
        flash("Please enter your name and phone number.", "error")
        return redirect(url_for("product", product_id=product_id))
    total = item["price"] * qty
    user_id = session.get("user_id") if not session.get("admin") else None
    with db() as c:
        cur = c.execute("""INSERT INTO orders(user_id,customer_name,phone,product_id,product_name,quantity,total)
                           VALUES(?,?,?,?,?,?,?)""",
                        (user_id,name,phone,product_id,item["name"],qty,total))
        order_id = cur.lastrowid
    msg = f"Hello Hidden Gem, I would like to order: {item['name']} | Quantity: {qty} | Price: KSh {total:,.2f} | Name: {name} | Phone: {phone} | Ref: HG{order_id}"
    chosen = request.form.get("contact", WHATSAPP_NUMBERS[0])
    if chosen not in WHATSAPP_NUMBERS: chosen = WHATSAPP_NUMBERS[0]
    wa = f"https://wa.me/{chosen}?text={quote(msg)}"
    return redirect(wa)

@app.route("/admin")
@admin_required
def dashboard():
    with db() as c:
        products = c.execute("SELECT * FROM products ORDER BY id DESC").fetchall()
        orders = c.execute("SELECT * FROM orders ORDER BY id DESC LIMIT 30").fetchall()
        users = c.execute("SELECT COUNT(*) n FROM users WHERE phone!='ADMIN'").fetchone()["n"]
        admins = c.execute("SELECT * FROM featured_admin ORDER BY id DESC").fetchall()
    return render_template("admin.html", products=products, orders=orders, users=users, admins=admins, intro=setting("intro"), tagline=setting("tagline"), delivery=setting("delivery"))

@app.route("/admin/product", methods=["POST"])
@admin_required
def add_product():
    try:
        image = save_image(request.files.get("image"))
        name = request.form["name"].strip()
        category = request.form["category"]
        price = float(request.form["price"])
        if not name or category not in CATEGORIES or price < 0: raise ValueError("Check product details.")
        with db() as c:
            c.execute("INSERT INTO products(name,category,price,description,sizes,image) VALUES(?,?,?,?,?,?)",
                      (name,category,price,request.form.get("description","").strip(),
                       request.form.get("sizes","").strip(),image))
        flash("Product added.", "success")
    except (ValueError, KeyError):
        flash("Product was not added. Check the details and image type.", "error")
    return redirect(url_for("dashboard"))

@app.route("/admin/product/<int:pid>/delete", methods=["POST"])
@admin_required
def delete_product(pid):
    with db() as c: c.execute("UPDATE products SET active=0 WHERE id=?", (pid,))
    flash("Product hidden from the shop.", "success")
    return redirect(url_for("dashboard"))

@app.route("/admin/featured", methods=["POST"])
@admin_required
def add_featured():
    try:
        image = save_image(request.files.get("image"))
        name = request.form["name"].strip()
        if not name: raise ValueError()
        with db() as c:
            c.execute("UPDATE featured_admin SET active=0")
            c.execute("INSERT INTO featured_admin(name,bio,image,active) VALUES(?,?,?,1)",
                      (name,request.form.get("bio","").strip(),image))
        flash("Featured admin updated. The previous feature is archived.", "success")
    except (ValueError, KeyError):
        flash("Enter a name and choose a valid image.", "error")
    return redirect(url_for("dashboard"))

@app.route("/admin/order/<int:oid>/confirm", methods=["POST"])
@admin_required
def confirm_order(oid):
    with db() as c:
        order = c.execute("SELECT * FROM orders WHERE id=?", (oid,)).fetchone()
        if order and order["status"] == "Pending":
            points = int(order["total"] // 100)  # 1 point for every KSh 100 spent
            c.execute("UPDATE orders SET status='Confirmed', points_awarded=? WHERE id=?", (points,oid))
            if order["user_id"] and points:
                c.execute("UPDATE users SET points=points+? WHERE id=?", (points,order["user_id"]))
                c.execute("INSERT INTO point_log(user_id,points,reason,order_id) VALUES(?,?,?,?)",
                          (order["user_id"],points,f"Confirmed order HG{oid}",oid))
    flash("Order confirmed. Eligible registered customer points have been credited.", "success")
    return redirect(url_for("dashboard"))

@app.route("/admin/settings", methods=["POST"])
@admin_required
def update_settings():
    with db() as c:
        for key in ("brand_name","tagline","intro","delivery"):
            c.execute("INSERT INTO settings(key,value) VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",
                      (key,request.form.get(key,"").strip()))
    flash("Website information updated.", "success")
    return redirect(url_for("dashboard"))

@app.errorhandler(413)
def too_large(_):
    flash("Image is too large. Maximum upload size is 5 MB.", "error")
    return redirect(request.referrer or url_for("home"))

if __name__ == "__main__":
    init_db()
    app.run(debug=os.getenv("FLASK_DEBUG","0") == "1")
