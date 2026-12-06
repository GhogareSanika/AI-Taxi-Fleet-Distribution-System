"""Phase 6 end-to-end tests: Driver CRUD, ride updates, notifications, and rejection flows."""

from fastapi.testclient import TestClient

from backend.app.database import SessionLocal
from backend.app.main import app
from backend.app.models.entities import (
    AllocationHistory,
    Driver,
    DriverAllocation,
    Notification,
    Ride,
    Zone,
)
from backend.app.seed import init_and_seed_database


def _login(client: TestClient, email: str, password: str) -> str:
    res = client.post("/api/auth/login", json={"email": email, "password": password})
    assert res.status_code == 200, res.text
    return res.json()["access_token"]


def test_driver_crud_ride_status_and_rejection_flows():
    init_and_seed_database(include_ncr_csv=False)
    client = TestClient(app)
    admin_headers = {"Authorization": f"Bearer {_login(client, 'admin@taxifleet.com', 'admin123')}"}
    driver_headers = {"Authorization": f"Bearer {_login(client, 'driver@taxifleet.com', 'driver123')}"}

    temp_drv_id = None
    cleanup_alloc_ids = []
    assigned_ride_id = None
    drv_101_id = None
    kot_id = None

    try:
        with SessionLocal() as db:
            # Ensure clean starting state for test driver code
            db.query(Driver).filter(Driver.driver_code == "DRV-TEST-999").delete()
            db.commit()

            kot = db.query(Zone).filter(Zone.code == "PUNE-KOT").first()
            hin = db.query(Zone).filter(Zone.code == "PUNE-HIN").first()
            drv_101 = db.query(Driver).filter(Driver.driver_code == "DRV-101").first()
            drv_101.status = "AVAILABLE"
            drv_101.current_zone_id = kot.id
            db.commit()

            assigned_ride = (
                db.query(Ride)
                .filter(Ride.driver_id == drv_101.id, Ride.booking_status == "Assigned")
                .first()
            )
            kot_id, hin_id, drv_101_id = kot.id, hin.id, drv_101.id
            assigned_ride_id = assigned_ride.id if assigned_ride else None

        # 1. Admin creates and updates a temporary driver
        create_res = client.post(
            "/api/drivers",
            json={
                "driver_code": "DRV-TEST-999",
                "name": "Test Driver 999",
                "phone": "+91-99999-99999",
                "vehicle_type": "Go Sedan",
                "vehicle_number": "MH-12-TEST-999",
                "status": "AVAILABLE",
                "current_zone_id": kot_id,
                "rating": 4.8,
            },
            headers=admin_headers,
        )
        assert create_res.status_code == 201, create_res.text
        temp_drv_id = create_res.json()["id"]

        upd_res = client.put(
            f"/api/drivers/{temp_drv_id}",
            json={"vehicle_type": "Premier Sedan", "status": "OFFLINE"},
            headers=admin_headers,
        )
        assert upd_res.status_code == 200
        assert upd_res.json()["vehicle_type"] == "Premier Sedan"
        assert upd_res.json()["status"] == "OFFLINE"

        # 2. Admin rejects an allocation recommendation
        rej_res = client.post(
            "/api/allocations/reject",
            json={"driver_id": drv_101_id, "zone_id": hin_id, "reason": "Test admin rejection"},
            headers=admin_headers,
        )
        assert rej_res.status_code == 200
        rej_alloc_id = rej_res.json()["allocation_id"]
        cleanup_alloc_ids.append(rej_alloc_id)
        assert rej_res.json()["status"] == "ADMIN_REJECTED"

        # 3. Driver toggles status OFFLINE -> AVAILABLE
        off_res = client.patch("/api/driver/status", json={"status": "OFFLINE"}, headers=driver_headers)
        assert off_res.status_code == 200
        assert off_res.json()["status"] == "OFFLINE"

        on_res = client.patch("/api/driver/status", json={"status": "AVAILABLE"}, headers=driver_headers)
        assert on_res.status_code == 200
        assert on_res.json()["status"] == "AVAILABLE"

        # 4. Driver updates assigned ride status: Assigned -> In Progress (BUSY) -> Completed (AVAILABLE)
        if assigned_ride_id is not None:
            r_prog = client.patch(
                f"/api/driver/rides/{assigned_ride_id}/status",
                json={"booking_status": "In Progress"},
                headers=driver_headers,
            )
            assert r_prog.status_code == 200
            assert r_prog.json()["booking_status"] == "In Progress"

            r_done = client.patch(
                f"/api/driver/rides/{assigned_ride_id}/status",
                json={"booking_status": "Completed"},
                headers=driver_headers,
            )
            assert r_done.status_code == 200
            assert r_done.json()["booking_status"] == "Completed"

        # 5. Admin approves and Driver REJECTS allocation
        app2 = client.post(
            "/api/allocations/approve",
            json={"driver_id": drv_101_id, "zone_id": hin_id, "reason": "Test driver reject flow"},
            headers=admin_headers,
        )
        assert app2.status_code == 200, app2.text
        alloc2_id = app2.json()["allocation_id"]
        cleanup_alloc_ids.append(alloc2_id)

        drv_rej = client.post(
            f"/api/driver/allocations/{alloc2_id}/respond",
            json={"decision": "REJECT", "notes": "Low fuel"},
            headers=driver_headers,
        )
        assert drv_rej.status_code == 200
        assert drv_rej.json()["status"] == "REJECTED"
    finally:
        with SessionLocal() as db:
            if cleanup_alloc_ids:
                db.query(Notification).filter(
                    Notification.related_allocation_id.in_(cleanup_alloc_ids)
                ).delete(synchronize_session=False)
                db.query(AllocationHistory).filter(
                    AllocationHistory.allocation_id.in_(cleanup_alloc_ids)
                ).delete(synchronize_session=False)
                db.query(DriverAllocation).filter(
                    DriverAllocation.id.in_(cleanup_alloc_ids)
                ).delete(synchronize_session=False)
            if temp_drv_id is not None:
                db.query(Driver).filter(Driver.id == temp_drv_id).delete()
            if assigned_ride_id is not None:
                ride = db.query(Ride).filter(Ride.id == assigned_ride_id).first()
                if ride:
                    ride.booking_status = "Assigned"
            if drv_101_id is not None:
                drv = db.query(Driver).filter(Driver.id == drv_101_id).first()
                if drv:
                    drv.status = "AVAILABLE"
                    drv.current_zone_id = kot_id
            db.commit()
