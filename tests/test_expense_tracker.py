from datetime import date

from app.extensions import db
from app.models import Budget, Category, Notification, RecurringTransaction, SavingsGoal, Transaction, User
from app.services.recurring_service import process_due_recurring


def _register_and_login(client, email="alice@example.com", name="Alice", password="Password1"):
    client.post(
        "/register",
        data={
            "full_name": name,
            "email": email,
            "password": password,
            "confirm_password": password,
        },
        follow_redirects=True,
    )
    return client.post(
        "/login",
        data={"email": email, "password": password},
        follow_redirects=True,
    )


def test_auth_flow_and_protected_routes(client):
    # Protected route redirects when unauthenticated
    resp = client.get("/dashboard")
    assert resp.status_code == 302
    assert "/login" in resp.headers["Location"]

    # Register and login
    resp = _register_and_login(client)
    assert resp.status_code == 200
    assert b"Financial Dashboard" in resp.data

    # Duplicate registration fails
    client.post("/logout")
    dup = client.post(
        "/register",
        data={
            "full_name": "Alice 2",
            "email": "alice@example.com",
            "password": "Password1",
            "confirm_password": "Password1",
        },
    )
    assert b"already exists" in dup.data


def test_transaction_crud_and_savings_calculation(app, client):
    _register_and_login(client)
    with app.app_context():
        salary_cat = Category.query.filter_by(name="Salary", type="income").first()
        food_cat = Category.query.filter_by(name="Food and Dining", type="expense").first()
        today_str = date.today().isoformat()

        # Add income
        r1 = client.post(
            "/api/transactions",
            json={
                "title": "Monthly Salary",
                "amount": 50000,
                "type": "income",
                "category_id": salary_cat.id,
                "transaction_date": today_str,
                "payment_method": "Bank Transfer",
            },
        )
        assert r1.status_code == 201

        # Add expense
        r2 = client.post(
            "/api/transactions",
            json={
                "title": "Dinner",
                "amount": 1200,
                "type": "expense",
                "category_id": food_cat.id,
                "transaction_date": today_str,
                "payment_method": "UPI",
            },
        )
        assert r2.status_code == 201
        tx_id = r2.get_json()["transaction"]["id"]

        # Verify dashboard savings = 50000 - 1200 = 48800
        dash = client.get("/api/dashboard").get_json()
        assert dash["cards"]["total_income"] == 50000.0
        assert dash["cards"]["total_expenses"] == 1200.0
        assert dash["cards"]["total_savings"] == 48800.0

        # Edit expense
        upd = client.put(
            f"/api/transactions/{tx_id}",
            json={
                "title": "Team Dinner",
                "amount": 2000,
                "type": "expense",
                "category_id": food_cat.id,
                "transaction_date": today_str,
                "payment_method": "Credit Card",
            },
        )
        assert upd.status_code == 200
        assert upd.get_json()["transaction"]["amount"] == 2000.0

        # Search & filter
        filtered = client.get("/api/transactions?search=Team&type=expense").get_json()
        assert len(filtered["transactions"]) == 1

        # Delete expense
        deleted = client.delete(f"/api/transactions/{tx_id}")
        assert deleted.status_code == 200
        assert Transaction.query.count() == 1


def test_budget_alerts_and_deduplication(app, client):
    _register_and_login(client)
    today = date.today()
    with app.app_context():
        food_cat = Category.query.filter_by(name="Food and Dining", type="expense").first()

        # Set overall monthly budget to 10000
        client.post(
            "/budgets",
            data={"month": today.month, "year": today.year, "amount": "10000"},
            follow_redirects=True,
        )

        # Spend 8500 (85% -> triggers 80% warning)
        client.post(
            "/api/transactions",
            json={
                "title": "Groceries",
                "amount": 8500,
                "type": "expense",
                "category_id": food_cat.id,
                "transaction_date": today.isoformat(),
            },
        )
        assert Notification.query.filter_by(type="budget_warning").count() == 1

        # Spend another 2000 (105% -> triggers exceeded)
        client.post(
            "/api/transactions",
            json={
                "title": "Dining Out",
                "amount": 2000,
                "type": "expense",
                "category_id": food_cat.id,
                "transaction_date": today.isoformat(),
            },
        )
        assert Notification.query.filter_by(type="budget_exceeded").count() == 1


def test_savings_goal_and_recurring_idempotency(app, client):
    _register_and_login(client)
    today = date.today()
    with app.app_context():
        user = User.query.filter_by(email="alice@example.com").first()
        rent_cat = Category.query.filter_by(name="Rent and Housing", type="expense").first()

        # Create savings goal
        client.post(
            "/goals",
            data={
                "name": "Buy a Laptop",
                "target_amount": "60000",
                "current_amount": "25000",
                "target_date": today.isoformat(),
            },
        )
        goal = SavingsGoal.query.filter_by(user_id=user.id).first()
        assert goal.remaining_amount == 35000.0

        # Contribute remaining 35000 -> completes goal
        client.post(f"/goals/{goal.id}/contribute", data={"amount": "35000"})
        db.session.refresh(goal)
        assert goal.status == "completed"
        assert goal.progress_percent == 100.0

        # Recurring rule due today should generate once even if called twice
        rule = RecurringTransaction(
            user_id=user.id,
            category_id=rent_cat.id,
            title="Monthly Rent",
            amount=12000,
            type="expense",
            frequency="monthly",
            start_date=today,
            next_run_date=today,
            is_active=True,
        )
        db.session.add(rule)
        db.session.commit()

        assert process_due_recurring(user, as_of=today) == 1
        assert process_due_recurring(user, as_of=today) == 0


def test_user_data_isolation(app, client):
    # User A creates a transaction
    _register_and_login(client, email="usera@example.com", name="User A")
    with app.app_context():
        food_cat = Category.query.filter_by(name="Food and Dining", type="expense").first()
        r = client.post(
            "/api/transactions",
            json={
                "title": "User A Secret",
                "amount": 500,
                "type": "expense",
                "category_id": food_cat.id,
                "transaction_date": date.today().isoformat(),
            },
        )
        tx_id = r.get_json()["transaction"]["id"]

    client.post("/logout")

    # User B logs in and tries to access/delete User A's transaction
    _register_and_login(client, email="userb@example.com", name="User B")
    assert len(client.get("/api/transactions").get_json()["transactions"]) == 0
    assert client.delete(f"/api/transactions/{tx_id}").status_code == 404
    assert client.put(f"/api/transactions/{tx_id}", json={"title": "Hack"}).status_code == 404

    # CSV export and analytics return 200 cleanly
    assert client.get("/reports/export/csv").status_code == 200
    assert client.get("/api/analytics").status_code == 200
