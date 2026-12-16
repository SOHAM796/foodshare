# 🍲 FoodShare – Surplus Food Redistribution Platform

**UN SDG 12 – Responsible Consumption & Production (Target 12.3: halve food waste by 2030)**

FoodShare is a full-stack web application that connects people and businesses who have surplus food
(restaurants, bakeries, caterers, households) with NGOs and individuals who need it — before it is wasted.

## Features
- User registration & secure login (hashed passwords, sessions)
- Donors list surplus food with servings, weight, location and pickup deadline
- Live browsing with search + category filter; expired listings auto-hide
- One-click claim (race-safe: a listing can only be claimed once) and contact reveal
- "My Activity" page: food I donated / food I claimed, remove my own listings
- Impact dashboard: meals rescued, kg saved, estimated CO₂e avoided, meals by category
- JSON endpoint: `GET /api/stats`

## Tech stack
| Layer | Technology |
|---|---|
| Frontend | HTML5, CSS3, JavaScript (Jinja2 templates) |
| Backend | Python 3, Flask |
| Database | SQLite |

## Run locally
```bash
git clone <your-repo-url>
cd foodshare
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
python seed.py                  # optional demo data (login: asha@demo.com / demo123)
python app.py                   # open http://127.0.0.1:5000
```

## Project structure
```
app.py            Flask app: routes, DB schema, business logic
seed.py           Optional demo data
templates/        HTML pages (Jinja2)
static/           style.css, script.js
requirements.txt
```

## Future scope
Map view & GPS distance, SMS/WhatsApp alerts, image upload, ratings, volunteer delivery, mobile app (PWA), AI-based demand prediction.
