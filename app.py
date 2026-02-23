from flask import Flask, render_template, request, redirect, send_file
import sqlite3
import csv
import io
import matplotlib.pyplot as plt
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas

app = Flask(__name__)

# --------- DB Setup ---------
def init_db():
    conn = sqlite3.connect("expenses.db")
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS expenses(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            date TEXT,
            category TEXT,
            description TEXT,
            amount REAL
        )
    """)
    conn.commit()
    conn.close()

init_db()

# --------- Routes ---------
@app.route("/")
def index():
    return render_template("index.html")

@app.route("/paper")
def paper():
    return render_template("paper.html")

@app.route("/tracker")
def tracker():
    conn = sqlite3.connect("expenses.db")
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM expenses ORDER BY date DESC")
    rows = cursor.fetchall()
    conn.close()
    return render_template("tracker.html", expenses=rows)

@app.route("/add", methods=["POST"])
def add():
    date = request.form["date"]
    category = request.form["category"]
    description = request.form["description"]
    amount = float(request.form["amount"])
    conn = sqlite3.connect("expenses.db")
    cursor = conn.cursor()
    cursor.execute("INSERT INTO expenses(date, category, description, amount) VALUES (?, ?, ?, ?)",
                   (date, category, description, amount))
    conn.commit()
    conn.close()
    return redirect("/tracker")

# --------- CSV Export ---------
@app.route("/export/csv")
def export_csv():
    conn = sqlite3.connect("expenses.db")
    cursor = conn.cursor()
    cursor.execute("SELECT date, category, description, amount FROM expenses")
    rows = cursor.fetchall()
    conn.close()

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["Date", "Category", "Description", "Amount"])
    writer.writerows(rows)
    output.seek(0)
    return send_file(io.BytesIO(output.getvalue().encode()), mimetype="text/csv",
                     as_attachment=True, download_name="expenses.csv")

# --------- PDF Export ---------
@app.route("/export/pdf")
def export_pdf():
    conn = sqlite3.connect("expenses.db")
    cursor = conn.cursor()
    cursor.execute("SELECT date, category, description, amount FROM expenses")
    rows = cursor.fetchall()
    conn.close()

    pdf_buffer = io.BytesIO()
    c = canvas.Canvas(pdf_buffer, pagesize=letter)
    c.setFont("Helvetica", 12)
    c.drawString(30, 750, "Expense Report")
    c.line(30, 745, 550, 745)

    y = 720
    for row in rows:
        c.drawString(30, y, f"{row[0]} | {row[1]} | {row[2]} | ₹{row[3]:.2f}")
        y -= 20
        if y < 50:
            c.showPage()
            y = 750

    c.save()
    pdf_buffer.seek(0)
    return send_file(pdf_buffer, mimetype="application/pdf",
                     as_attachment=True, download_name="expenses.pdf")

# --------- Chart (Matplotlib) ---------
@app.route("/chart.png")
def chart():
    conn = sqlite3.connect("expenses.db")
    cursor = conn.cursor()
    cursor.execute("SELECT category, SUM(amount) FROM expenses GROUP BY category")
    data = cursor.fetchall()
    conn.close()

    categories = [row[0] for row in data]
    amounts = [row[1] for row in data]

    plt.figure(figsize=(5,5))
    plt.pie(amounts, labels=categories, autopct='%1.1f%%', startangle=140)
    plt.title("Expense Distribution by Category")

    img = io.BytesIO()
    plt.savefig(img, format="png")
    img.seek(0)
    plt.close()
    return send_file(img, mimetype="image/png")

if __name__ == "__main__":
    app.run(debug=True)
