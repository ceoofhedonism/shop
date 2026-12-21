from app import app
from models import db, Category, Product, User
from werkzeug.security import generate_password_hash

with app.app_context():
    db.drop_all()
    db.create_all()

    categories = ["Смартфоны", "Ноутбуки", "Телевизоры", "Наушники", "Мониторы"]
    cat_objs = {}
    for name in categories:
        c = Category(name=name)
        db.session.add(c)
        db.session.flush()
        cat_objs[name] = c

    products = [
        ("iPhone 15 128GB", "Смартфоны", 79990, 10),
        ("Samsung Galaxy S24", "Смартфоны", 69990, 8),
        ("Xiaomi Redmi Note 13", "Смартфоны", 19990, 25),
        ('MacBook Air M3 13"', "Ноутбуки", 119990, 5),
        ("ASUS Vivobook 15", "Ноутбуки", 45990, 12),
        ("Lenovo IdeaPad 3", "Ноутбуки", 32990, 15),
        ('Samsung 55" Crystal UHD', "Телевизоры", 49990, 6),
        ('LG 65" OLED', "Телевизоры", 149990, 3),
        ("Sony WH-1000XM5", "Наушники", 29990, 20),
        ("AirPods Pro 2", "Наушники", 21990, 18),
        ('Dell UltraSharp 27"', "Мониторы", 34990, 7),
        ('AOC 24" IPS', "Мониторы", 12990, 14),
    ]
    for name, cat, price, stock in products:
        db.session.add(Product(name=name, category_id=cat_objs[cat].id,
                               price=price, stock=stock))

    admin = User(username="admin",
                 password_hash=generate_password_hash("admin123"))
    db.session.add(admin)

    db.session.commit()
    print("База данных заполнена. Логин: admin / admin123")
