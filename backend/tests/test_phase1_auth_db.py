"""Phase 1 tests: database schema, idempotent seeding, and role-based authentication."""

from fastapi.testclient import TestClient
from sqlalchemy import inspect

from backend.app.database import SessionLocal, engine
from backend.app.main import app
from backend.app.models.entities import Driver, Ride, User, Zone
from backend.app.seed import init_and_seed_database


def test_tables_exist_and_seed_is_idempotent():
    summary1 = init_and_seed_database(include_ncr_csv=True)
    summary2 = init_and_seed_database(include_ncr_csv=True)

    inspector = inspect(engine)
    table_names = set(inspector.get_table_names())
    expected_tables = {
        "users",
        "drivers",
        "zones",
        "rides",
        "demand_predictions",
        "driver_allocations",
        "allocation_history",
        "notifications",
    }
    assert expected_tables.issubset(table_names)
    assert summary1["pune_zones"] == 10
    assert summary1["pune_drivers"] == 12
    assert summary2["historical_ncr_rides"] == summary1["historical_ncr_rides"]

    with SessionLocal() as db:
        assert db.query(Zone).filter(Zone.city == "Pune").count() == 10
        assert db.query(Driver).count() == 12
        assert db.query(User).filter(User.email == "admin@taxifleet.com").count() == 1
        assert db.query(User).filter(User.email == "driver@taxifleet.com").count() == 1
        assert db.query(Ride).filter(Ride.data_source == "SIMULATED_PUNE").count() == 12
        assert db.query(Ride).filter(Ride.data_source == "HISTORICAL_NCR").count() == 160609


def test_auth_login_me_and_server_logout():
    init_and_seed_database(include_ncr_csv=False)
    client = TestClient(app)

    # Admin login
    admin_res = client.post(
        "/api/auth/login",
        json={"email": "admin@taxifleet.com", "password": "admin123"},
    )
    assert admin_res.status_code == 200
    admin_data = admin_res.json()
    assert admin_data["user"]["role"] == "ADMIN"
    admin_token = admin_data["access_token"]

    # Driver login
    driver_res = client.post(
        "/api/auth/login",
        json={"email": "driver@taxifleet.com", "password": "driver123"},
    )
    assert driver_res.status_code == 200
    driver_data = driver_res.json()
    assert driver_data["user"]["role"] == "DRIVER"
    assert driver_data["user"]["driver_code"] == "DRV-101"

    # Bad password
    bad_res = client.post(
        "/api/auth/login",
        json={"email": "admin@taxifleet.com", "password": "wrong"},
    )
    assert bad_res.status_code == 401

    # /me succeeds with valid token
    me_res = client.get(
        "/api/auth/me",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert me_res.status_code == 200
    assert me_res.json()["email"] == "admin@taxifleet.com"

    # Logout invalidates token server-side
    logout_res = client.post(
        "/api/auth/logout",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert logout_res.status_code == 200

    me_after = client.get(
        "/api/auth/me",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert me_after.status_code == 401
