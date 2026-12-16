"""Optional: load demo data so screenshots look good.  Run: python seed.py"""
from datetime import datetime, timedelta
import sqlite3
from werkzeug.security import generate_password_hash
from app import init_db, DB_PATH

init_db()
con = sqlite3.connect(DB_PATH)
users = [("Spice Garden Restaurant", "spice@demo.com", "9820000001"),
         ("Sunrise Bakery", "bakery@demo.com", "9820000002"),
         ("Asha Foundation (NGO)", "asha@demo.com", "9820000003")]
for n, e, p in users:
    con.execute("INSERT OR IGNORE INTO users(name,email,phone,password_hash) VALUES(?,?,?,?)",
                (n, e, p, generate_password_hash("demo123")))
now = datetime.now()
def t(h): return (now + timedelta(hours=h)).strftime("%Y-%m-%dT%H:%M")
items = [(1, "Veg biryani (party leftovers)", "Freshly cooked, packed in boxes", "Cooked Meals", 40, 12, "Andheri West, Mumbai", t(5)),
         (2, "Assorted bread & buns", "Baked today, unsold", "Bakery", 30, 6, "Bandra, Mumbai", t(8)),
         (1, "Dal & rice trays", "Sealed trays", "Cooked Meals", 25, 8, "Powai, Mumbai", t(4)),
         (2, "Milk & curd packets", "Expiring in 2 days", "Dairy", 20, 10, "Dadar, Mumbai", t(30)),
         (1, "Fresh vegetables crate", "Mixed seasonal vegetables", "Fruits & Vegetables", 50, 20, "Vashi, Navi Mumbai", t(24))]
for it in items:
    con.execute("INSERT INTO listings(donor_id,title,description,category,servings,weight_kg,location,pickup_by) VALUES(?,?,?,?,?,?,?,?)", it)
# a few already-rescued items to populate the dashboard
for it in [(2, "Sandwich platters", "", "Bakery", 35, 9, "Colaba", t(-6)), (1, "Pav bhaji", "", "Cooked Meals", 60, 18, "Kurla", t(-10)),
           (1, "Fruit boxes", "", "Fruits & Vegetables", 45, 15, "Thane", t(-20))]:
    con.execute("INSERT INTO listings(donor_id,title,description,category,servings,weight_kg,location,pickup_by,status,claimed_by,claimed_at) VALUES(?,?,?,?,?,?,?,?,'claimed',3,?)",
                (*it, now.isoformat(timespec="minutes")))
con.commit()
print("Demo data loaded. Login: asha@demo.com / demo123")
