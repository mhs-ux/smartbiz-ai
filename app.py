from flask import Flask, render_template, request
import sqlite3
import pandas as pd
from sklearn.linear_model import LinearRegression
import numpy as np

app = Flask(__name__)

def get_db():
    return sqlite3.connect("database.db")

# ---------------- DASHBOARD ----------------
@app.route("/")
def index():
    db = get_db()

    sales_total = db.execute("SELECT SUM(amount) FROM sales").fetchone()[0] or 0
    products = db.execute("SELECT COUNT(*) FROM products").fetchone()[0]
    customers = db.execute("SELECT COUNT(*) FROM customers").fetchone()[0]

    products_list = db.execute("SELECT * FROM products").fetchall()

    # Top product
    top = db.execute("""
        SELECT product_id, SUM(quantity) as total 
        FROM sales 
        GROUP BY product_id 
        ORDER BY total DESC LIMIT 1
    """).fetchone()

    top_product = f"Product {top[0]}" if top else "N/A"

    sales_data = db.execute("SELECT product_id, SUM(amount) FROM sales GROUP BY product_id").fetchall()

    labels = [f"Product {row[0]}" for row in sales_data]
    values = [row[1] for row in sales_data]

    chart_data = {"labels": labels, "values": values}

    return render_template("index.html",
                           sales=sales_total,
                           products=products,
                           customers=customers,
                           chart_data=chart_data,
                           products_list=products_list,
                           top_product=top_product)

# ---------------- INVENTORY ----------------
@app.route("/inventory", methods=["GET", "POST"])
def inventory():
    db = get_db()

    if request.method == "POST":
        name = request.form["name"]
        stock = request.form["stock"]
        price = request.form["price"]

        db.execute("INSERT INTO products (name, stock, price) VALUES (?, ?, ?)", (name, stock, price))
        db.commit()

    products = db.execute("SELECT * FROM products").fetchall()
    return render_template("inventory.html", products=products)

# ---------------- SALES ----------------
@app.route("/sales", methods=["GET", "POST"])
def sales():
    db = get_db()

    if request.method == "POST":
        product_id = request.form["product_id"]
        quantity = int(request.form["quantity"])
        paid = int(request.form["paid"])

        product = db.execute("SELECT price, stock FROM products WHERE id=?", (product_id,)).fetchone()

        if product:
            price, stock = product
            total = price * quantity

            if stock >= quantity:
                db.execute("INSERT INTO sales (product_id, quantity, amount, paid) VALUES (?, ?, ?, ?)",
                           (product_id, quantity, total, paid))
                db.execute("UPDATE products SET stock = stock - ? WHERE id=?", (quantity, product_id))
                db.commit()

    sales = db.execute("SELECT * FROM sales").fetchall()
    products = db.execute("SELECT * FROM products").fetchall()

    return render_template("sales.html", sales=sales, products=products)

# ---------------- CUSTOMERS ----------------
@app.route("/customers", methods=["GET", "POST"])
def customers():
    db = get_db()

    if request.method == "POST":
        name = request.form["name"]
        phone = request.form["phone"]

        db.execute("INSERT INTO customers (name, phone) VALUES (?, ?)", (name, phone))
        db.commit()

    customers = db.execute("SELECT * FROM customers").fetchall()
    return render_template("customers.html", customers=customers)

# ---------------- AI INSIGHTS ----------------
@app.route("/insights")
def insights():
    db = get_db()
    data = db.execute("SELECT amount FROM sales").fetchall()

    if len(data) < 2:
        return "Not enough data for prediction"

    sales = [row[0] for row in data]

    X = np.array(range(len(sales))).reshape(-1, 1)
    y = np.array(sales)

    model = LinearRegression()
    model.fit(X, y)

    next_day = model.predict([[len(sales)]])[0]

    return f"Predicted next sale amount: Rs {round(next_day,2)}"

# ---------------- RUN ----------------
if __name__ == "__main__":
    app.run()