import os
import sqlite3
from flask import Flask, render_template, request, redirect, url_for, g, abort
from model import predict_category, CATEGORIES

app = Flask(__name__)
DB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fixnow.db")
STATUSES = ["Pending", "Assigned", "Done"]
NAMES = ["Ramesh", "Suresh", "Amit", "Vikas", "Rahul", "Sanjay", "Deepak", "Manoj",
         "Anil", "Rajesh", "Pankaj", "Vijay", "Mohit", "Sunil", "Arun", "Naveen"]


def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DB)
        g.db.row_factory = sqlite3.Row
    return g.db


@app.teardown_appcontext
def close_db(e=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    db = sqlite3.connect(DB)
    db.executescript("""
    CREATE TABLE IF NOT EXISTS technicians(
        id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT, skill TEXT, phone TEXT);
    CREATE TABLE IF NOT EXISTS bookings(
        id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT, phone TEXT, address TEXT,
        complaint TEXT, category TEXT, technician_id INTEGER, status TEXT,
        created TEXT DEFAULT CURRENT_TIMESTAMP);
    """)
    if db.execute("SELECT COUNT(*) FROM technicians").fetchone()[0] == 0:
        n = 0
        for cat in CATEGORIES:
            for _ in range(2):
                db.execute(
                    "INSERT INTO technicians(name, skill, phone) VALUES (?,?,?)",
                    (NAMES[n % len(NAMES)], cat, "90000000%02d" % n),
                )
                n += 1
    db.commit()
    db.close()


init_db()


def auto_assign(db, category):
    row = db.execute(
        """SELECT t.id FROM technicians t
           LEFT JOIN bookings b ON b.technician_id = t.id AND b.status != 'Done'
           WHERE t.skill = ?
           GROUP BY t.id ORDER BY COUNT(b.id) ASC LIMIT 1""",
        (category,),
    ).fetchone()
    return row["id"] if row else None


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/book", methods=["POST"])
def book():
    f = request.form
    complaint = f["complaint"].strip()
    category = predict_category(complaint)
    db = get_db()
    tech_id = auto_assign(db, category)
    status = "Assigned" if tech_id else "Pending"
    cur = db.execute(
        """INSERT INTO bookings(name, phone, address, complaint, category, technician_id, status)
           VALUES (?,?,?,?,?,?,?)""",
        (f["name"], f["phone"], f["address"], complaint, category, tech_id, status),
    )
    db.commit()
    return redirect(url_for("success", booking_id=cur.lastrowid))


@app.route("/success/<int:booking_id>")
def success(booking_id):
    b = get_db().execute(
        """SELECT b.*, t.name AS tech_name, t.phone AS tech_phone
           FROM bookings b LEFT JOIN technicians t ON t.id = b.technician_id
           WHERE b.id = ?""",
        (booking_id,),
    ).fetchone()
    if b is None:
        abort(404)
    return render_template("success.html", b=b)


@app.route("/admin")
def admin():
    rows = get_db().execute(
        """SELECT b.*, t.name AS tech_name
           FROM bookings b LEFT JOIN technicians t ON t.id = b.technician_id
           ORDER BY b.id DESC"""
    ).fetchall()
    return render_template("admin.html", rows=rows, statuses=STATUSES)


@app.route("/admin/status/<int:booking_id>", methods=["POST"])
def update_status(booking_id):
    status = request.form["status"]
    if status in STATUSES:
        db = get_db()
        db.execute("UPDATE bookings SET status = ? WHERE id = ?", (status, booking_id))
        db.commit()
    return redirect(url_for("admin"))


if __name__ == "__main__":
    app.run(debug=True)
