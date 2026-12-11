# Expense Tracker — Personal Finance Management System

A full-stack, responsive personal finance web application built with **Python (Flask)**, **MySQL**, **HTML5/CSS3**, **JavaScript**, and **Chart.js**. Designed with a clean, minimalistic financial-dashboard aesthetic, light/dark themes, and strict per-user data isolation.

## Key Features

- **Authentication & Security:** Registration with password confirmation, salted password hashing (`Werkzeug`), session management (`Flask-Login`), CSRF protection (`Flask-WTF`), parameterized ORM queries, and strict per-user data isolation.
- **Dashboard & Live Analytics:** 6 financial summary cards (Total Balance, Total Income, Total Expenses, Total Savings, Monthly Budget, Remaining Budget), Income vs Expenses trends, category-wise expense distribution, and live updates on transaction changes.
- **Transaction Management:** Full CRUD, search by title, filter by category/type/date range, sort by date/amount, predefined categories (11 expense, 6 income) + custom category creation.
- **Budget Management:** Overall monthly and category-wise budgets with visual progress bars, 80% warning alerts, and >100% exceeded notifications.
- **Financial Analytics:** Daily, weekly, monthly, and yearly expense/income summaries, average daily spending, highest spending category, and Chart.js Pie, Bar, Line, and Doughnut charts.
- **Savings Goals:** Target amount, current saved amount, target completion date, progress bars, and automatic completion notifications.
- **Recurring Transactions:** Daily, weekly, monthly, and yearly schedules with idempotent generation (prevents duplicate entries).
- **Reports & Export:** Monthly/yearly summaries, category breakdowns, print-ready styling, and CSV export.
- **Settings & Preferences:** Profile management, password change, multi-currency support (defaulting to Indian Rupee `₹`), light/dark mode, notification preferences, and account deletion.

## Technology Stack

- **Frontend:** HTML5, CSS3, Vanilla JavaScript, Chart.js 4, Font Awesome 6
- **Backend:** Python, Flask, Flask-SQLAlchemy, Flask-Login, Flask-WTF
- **Database:** MySQL 8.0+ (PyMySQL driver)
- **Testing:** pytest

## Project Structure

```text
Expense Tracker/
├── app/
│   ├── __init__.py          # Flask app factory, context processors, error handlers
│   ├── config.py            # Environment configs (Development, Production, Testing)
│   ├── extensions.py        # Shared SQLAlchemy, LoginManager, CSRFProtect instances
│   ├── models/              # User, Category, Transaction, Budget, SavingsGoal, Recurring, Notification
│   ├── routes/              # Modular Blueprints (auth, dashboard, transactions, budgets, analytics, goals, recurring, reports, settings)
│   ├── services/            # Business logic (finance, budgets, categories, recurring, notifications)
│   ├── utils/               # Validators, formatters, constants
│   ├── templates/           # Jinja2 HTML5 templates
│   └── static/              # CSS (light/dark themes) and modular JavaScript
├── database/
│   └── schema.sql           # MySQL relational schema
├── tests/                   # pytest test suite
├── .env.example             # Environment variable template
├── requirements.txt         # Python dependencies
└── run.py                   # Application entry point
```

## Local Installation & Setup

### 1. Clone & Create Virtual Environment
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### 2. Configure MySQL Database
Run `database/schema.sql` in your MySQL server to create the `expense_tracker` database and tables:
```sql
SOURCE database/schema.sql;
```

### 3. Configure Environment Variables
Copy `.env.example` to `.env` and update your `SECRET_KEY` and MySQL credentials:
```powershell
Copy-Item .env.example .env
```
*(Optional: For quick local testing without a MySQL server running, set `DB_ENGINE=sqlite` in `.env`.)*

### 4. Run the Application
```powershell
python run.py
```
Open `http://127.0.0.1:5000` in your browser.

## Running Tests

```powershell
.\.venv\Scripts\python.exe -m pytest -v
```

## Production Deployment Notes
- Set `FLASK_ENV=production` and a strong random `SECRET_KEY` in environment variables.
- Serve behind a production WSGI server (e.g., `gunicorn` or `waitress`) with HTTPS enabled so `SESSION_COOKIE_SECURE=True` is enforced.

## Future Improvements
- Bank statement / UPI CSV import
- Receipt attachment uploads
- Multi-user shared household budgets
