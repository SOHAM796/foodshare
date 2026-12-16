"""FoodShare - surplus food redistribution platform (SDG 12: Responsible Consumption).
Stack: Flask (Python) + SQLite + HTML/CSS/JavaScript."""
import os
import sqlite3
from datetime import datetime
from functools import wraps

from flask import (Flask, flash, g, jsonify, redirect, render_template,
                   request, session, url_for)
from werkzeug.security import check_password_hash, generate_password_hash

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "change-this-in-production")
DB_PATH = os.path.join(os.path.dirname(__file__), "foodshare.db")
CATEGORIES = ["Cooked Meals", "Bakery", "Fruits & Vegetables", "Packaged Food", "Dairy", "Other"]

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  name TEXT NOT NULL,
  email TEXT NOT NULL UNIQUE,
  phone TEXT,
  password_hash TEXT NOT NULL,
  created_at TEXT DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS listings (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  donor_id INTEGER NOT NULL REFERENCES users(id),
  title TEXT NOT NULL,
  description TEXT,
  category TEXT NOT NULL,
  servings INTEGER NOT NULL,
  weight_kg REAL NOT NULL DEFAULT 0,
  location TEXT NOT NULL,
  pickup_by TEXT NOT NULL,
  status TEXT NOT NULL DEFAULT 'available',   -- available | claimed
  claimed_by INTEGER REFERENCES users(id),
  claimed_at TEXT,
  created_at TEXT DEFAULT CURRENT_TIMESTAMP
);
"""


def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DB_PATH)
        g.db.row_factory = sqlite3.Row
    return g.db


@app.teardown_appcontext
def close_db(_exc):
    db = g.pop("db", None)
    if db:
        db.close()


def init_db():
    with sqlite3.connect(DB_PATH) as con:
        con.executescript(SCHEMA)


def login_required(view):
    @wraps(view)
    def wrapped(*a, **kw):
        if "user_id" not in session:
            flash("Please log in to continue.", "warn")
            return redirect(url_for("login", next=request.path))
        return view(*a, **kw)
    return wrapped


@app.context_processor
def inject_user():
    return {"current_user": session.get("user_name"), "categories": CATEGORIES}


def stats():
    db = get_db()
    row = db.execute(
        "SELECT COUNT(*) c, COALESCE(SUM(servings),0) s, COALESCE(SUM(weight_kg),0) w "
        "FROM listings WHERE status='claimed'").fetchone()
    return {
        "claimed": row["c"], "meals": row["s"], "kg": round(row["w"], 1),
        "co2": round(row["w"] * 2.5, 1),  # approx. 2.5 kg CO2e avoided per kg food rescued
        "active": db.execute("SELECT COUNT(*) FROM listings WHERE status='available' AND pickup_by > ?",
                             (datetime.now().strftime("%Y-%m-%dT%H:%M"),)).fetchone()[0],
        "donors": db.execute("SELECT COUNT(DISTINCT donor_id) FROM listings").fetchone()[0],
    }


# ---------- Pages ----------
@app.route("/")
def index():
    return render_template("index.html", s=stats())


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form["name"].strip()
        email = request.form["email"].strip().lower()
        phone = request.form.get("phone", "").strip()
        pw = request.form["password"]
        if not name or "@" not in email or len(pw) < 6:
            flash("Enter a name, a valid email and a password of 6+ characters.", "error")
            return render_template("register.html")
        try:
            get_db().execute("INSERT INTO users(name,email,phone,password_hash) VALUES(?,?,?,?)",
                             (name, email, phone, generate_password_hash(pw)))
            get_db().commit()
        except sqlite3.IntegrityError:
            flash("That email is already registered.", "error")
            return render_template("register.html")
        flash("Account created! Please log in.", "success")
        return redirect(url_for("login"))
    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        user = get_db().execute("SELECT * FROM users WHERE email=?",
                                (request.form["email"].strip().lower(),)).fetchone()
        if user and check_password_hash(user["password_hash"], request.form["password"]):
            session.clear()
            session["user_id"], session["user_name"] = user["id"], user["name"]
            return redirect(request.args.get("next") or url_for("browse"))
        flash("Invalid email or password.", "error")
    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("index"))


@app.route("/browse")
def browse():
    q = request.args.get("q", "").strip()
    cat = request.args.get("category", "")
    sql = ("SELECT l.*, u.name donor_name FROM listings l JOIN users u ON u.id=l.donor_id "
           "WHERE l.status='available' AND l.pickup_by > ?")
    args = [datetime.now().strftime("%Y-%m-%dT%H:%M")]
    if q:
        sql += " AND (l.title LIKE ? OR l.location LIKE ? OR l.description LIKE ?)"
        args += [f"%{q}%"] * 3
    if cat in CATEGORIES:
        sql += " AND l.category=?"
        args.append(cat)
    sql += " ORDER BY l.pickup_by ASC"
    items = get_db().execute(sql, args).fetchall()
    return render_template("browse.html", items=items, q=q, cat=cat)


@app.route("/post", methods=["GET", "POST"])
@login_required
def post():
    if request.method == "POST":
        f = request.form
        try:
            servings, weight = int(f["servings"]), float(f.get("weight_kg") or 0)
            assert servings > 0 and weight >= 0 and f["category"] in CATEGORIES
            assert f["pickup_by"] > datetime.now().strftime("%Y-%m-%dT%H:%M")
        except (ValueError, AssertionError, KeyError):
            flash("Please check your inputs (servings > 0 and pickup time in the future).", "error")
            return render_template("post.html", f=f)
        get_db().execute(
            "INSERT INTO listings(donor_id,title,description,category,servings,weight_kg,location,pickup_by) "
            "VALUES(?,?,?,?,?,?,?,?)",
            (session["user_id"], f["title"].strip(), f.get("description", "").strip(), f["category"],
             servings, weight, f["location"].strip(), f["pickup_by"]))
        get_db().commit()
        flash("Your surplus food is now listed. Thank you for reducing waste!", "success")
        return redirect(url_for("my_activity"))
    return render_template("post.html", f={})


@app.route("/claim/<int:lid>", methods=["POST"])
@login_required
def claim(lid):
    db = get_db()
    row = db.execute("SELECT * FROM listings WHERE id=?", (lid,)).fetchone()
    if not row or row["status"] != "available":
        flash("Sorry, this item is no longer available.", "error")
    elif row["donor_id"] == session["user_id"]:
        flash("You cannot claim your own listing.", "error")
    else:
        db.execute("UPDATE listings SET status='claimed', claimed_by=?, claimed_at=? WHERE id=?",
                   (session["user_id"], datetime.now().isoformat(timespec="minutes"), lid))
        db.commit()
        flash("Claimed! Contact details of the donor are in My Activity.", "success")
    return redirect(url_for("my_activity"))


@app.route("/delete/<int:lid>", methods=["POST"])
@login_required
def delete(lid):
    db = get_db()
    db.execute("DELETE FROM listings WHERE id=? AND donor_id=? AND status='available'",
               (lid, session["user_id"]))
    db.commit()
    flash("Listing removed.", "success")
    return redirect(url_for("my_activity"))


@app.route("/my")
@login_required
def my_activity():
    db, uid = get_db(), session["user_id"]
    posted = db.execute("SELECT l.*, u.name claimer, u.phone claimer_phone FROM listings l "
                        "LEFT JOIN users u ON u.id=l.claimed_by WHERE l.donor_id=? ORDER BY l.id DESC", (uid,)).fetchall()
    claimed = db.execute("SELECT l.*, u.name donor_name, u.phone donor_phone, u.email donor_email FROM listings l "
                         "JOIN users u ON u.id=l.donor_id WHERE l.claimed_by=? ORDER BY l.claimed_at DESC", (uid,)).fetchall()
    return render_template("my.html", posted=posted, claimed=claimed)


@app.route("/dashboard")
def dashboard():
    rows = get_db().execute(
        "SELECT category, COALESCE(SUM(servings),0) meals FROM listings WHERE status='claimed' "
        "GROUP BY category ORDER BY meals DESC").fetchall()
    return render_template("dashboard.html", s=stats(), by_cat=rows)


@app.route("/api/stats")
def api_stats():
    return jsonify(stats())


if __name__ == "__main__":
    init_db()
    app.run(debug=True)
