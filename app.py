from flask import Flask, render_template, request, redirect, url_for, session, flash
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from flask_migrate import Migrate
from werkzeug.security import generate_password_hash, check_password_hash
from config import Config
from models import db, User, Category, Product, Sale, SaleItem

app = Flask(__name__)
app.config.from_object(Config)

db.init_app(app)
migrate = Migrate(app, db)

login_manager = LoginManager(app)
login_manager.login_view = "login"

@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))

@app.route("/")
def index():
    category_id = request.args.get("category", type=int)
    search = request.args.get("q", "").strip()
    query = Product.query
    if category_id:
        query = query.filter_by(category_id=category_id)
    if search:
        query = query.filter(Product.name.ilike(f"%{search}%"))
    products = query.order_by(Product.name).all()
    categories = Category.query.order_by(Category.name).all()
    return render_template("index.html", products=products, categories=categories,
                           current_category=category_id, search=search)

@app.route("/add-to-cart/<int:product_id>")
def add_to_cart(product_id):
    product = Product.query.get_or_404(product_id)
    if product.stock <= 0:
        flash("Товара нет в наличии", "warning")
        return redirect(url_for("index"))
    cart = session.get("cart", {})
    key = str(product_id)
    cart[key] = cart.get(key, 0) + 1
    session["cart"] = cart
    flash(f"«{product.name}» добавлен в корзину", "success")
    return redirect(url_for("index"))

@app.route("/cart")
def cart():
    cart_data = session.get("cart", {})
    items = []
    total = 0
    for pid, qty in cart_data.items():
        product = Product.query.get(int(pid))
        if product:
            subtotal = float(product.price) * qty
            total += subtotal
            items.append({"product": product, "quantity": qty, "subtotal": subtotal})
    return render_template("cart.html", items=items, total=total)

@app.route("/checkout", methods=["POST"])
def checkout():
    cart_data = session.get("cart", {})
    if not cart_data:
        flash("Корзина пуста", "warning")
        return redirect(url_for("cart"))
    customer_name = request.form.get("customer_name", "").strip()
    if not customer_name:
        flash("Укажите имя покупателя", "warning")
        return redirect(url_for("cart"))
    sale = Sale(customer_name=customer_name, total=0)
    db.session.add(sale)
    db.session.flush()
    total = 0
    for pid, qty in cart_data.items():
        product = Product.query.get(int(pid))
        if not product or product.stock < qty:
            db.session.rollback()
            flash(f"Недостаточно товара «{product.name if product else pid}»", "danger")
            return redirect(url_for("cart"))
        product.stock -= qty
        price = float(product.price)
        total += price * qty
        db.session.add(SaleItem(sale_id=sale.id, product_id=product.id,
                                quantity=qty, price=price))
    sale.total = total
    db.session.commit()
    session.pop("cart", None)
    flash(f"Продажа оформлена. Сумма: {total:.2f} ₽", "success")
    return redirect(url_for("index"))

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        user = User.query.filter_by(username=request.form["username"]).first()
        if user and check_password_hash(user.password_hash, request.form["password"]):
            login_user(user)
            return redirect(url_for("admin_products"))
        flash("Неверный логин или пароль", "danger")
    return render_template("login.html")

@app.route("/logout")
@login_required
def logout():
    logout_user()
    return redirect(url_for("index"))

@app.route("/admin/products", methods=["GET", "POST"])
@login_required
def admin_products():
    if request.method == "POST":
        name = request.form["name"].strip()
        price = float(request.form["price"])
        stock = int(request.form["stock"])
        category_id = int(request.form["category_id"])
        product = Product(name=name, price=price, stock=stock, category_id=category_id)
        db.session.add(product)
        db.session.commit()
        flash("Товар добавлен", "success")
        return redirect(url_for("admin_products"))
    products = Product.query.order_by(Product.id.desc()).all()
    categories = Category.query.all()
    return render_template("admin/products.html", products=products, categories=categories)

@app.route("/admin/sales")
@login_required
def admin_sales():
    sales = Sale.query.order_by(Sale.created_at.desc()).all()
    return render_template("admin/sales.html", sales=sales)

if __name__ == "__main__":
    app.run(debug=True)
