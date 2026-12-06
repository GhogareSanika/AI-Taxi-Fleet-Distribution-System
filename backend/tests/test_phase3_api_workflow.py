"""Phase 3 tests: full FastAPI API suite, RBAC guards, and end-to-end allocation workflow."""

from fastapi.testclient import TestClient

from backend.app.database import SessionLocal
from backend.app.main import app
from backend.app.models.entities import (
    AllocationHistory,
    DemandPrediction,
    Driver,
    DriverAllocation,
    Notification,
    Zone,
)
from backend.app.seed import init_and_seed_database


def _login(client: TestClient, email: str, password: str) -> str:
    res = client.post("/api/auth/login", json={"email": email, "password": password})
    assert res.status_code == 200, res.text
    return res.json()["access_token"]


def test_rbac_guards_block_driver_from_admin_endpoints():
    init_and_seed_database(include_ncr_csv=False)
    client = TestClient(app)
    driver_token = _login(client, "driver@taxifleet.com", "driver123")
    headers = {"Authorization": f"Bearer {driver_token}"}

    for path in [
        "/api/dashboard/stats",
        "/api/drivers",
        "/api/rides",
        "/api/predictions/model-info",
        "/api/hotspots",
        "/api/allocations/history",
    ]:
        res = client.get(path, headers=headers)
        assert res.status_code == 403, f"Expected 403 for {path}, got {res.status_code}"

    res_post = client.post(
        "/api/predictions/generate",
        json={"target_date": "2026-12-07", "target_hour": 18},
        headers=headers,
    )
    assert res_post.status_code == 403


def test_dashboard_rides_predictions_hotspots_and_allocation_workflow():
    init_and_seed_database(include_ncr_csv=True)
    client = TestClient(app)
    admin_token = _login(client, "admin@taxifleet.com", "admin123")
    driver_token = _login(client, "driver@taxifleet.com", "driver123")
    admin_headers = {"Authorization": f"Bearer {admin_token}"}
    driver_headers = {"Authorization": f"Bearer {driver_token}"}

    # 1. Dashboard stats & data separation
    stats_all = client.get("/api/dashboard/stats?data_source=ALL", headers=admin_headers)
    assert stats_all.status_code == 200
    assert stats_all.json()["summary"]["total_drivers"] == 12
    assert stats_all.json()["summary"]["total_rides"] == 160621

    stats_pune = client.get("/api/dashboard/stats?data_source=SIMULATED_PUNE", headers=admin_headers)
    assert stats_pune.status_code == 200
    assert stats_pune.json()["summary"]["total_rides"] == 12

    analytics = client.get("/api/dashboard/analytics?data_source=HISTORICAL_NCR", headers=admin_headers)
    assert analytics.status_code == 200
    assert len(analytics.json()["hourly_demand"]) == 24
    assert len(analytics.json()["predicted_vs_historical"]) == 24

    # 2. Rides search & filtering
    rides_pune = client.get("/api/rides?data_source=SIMULATED_PUNE", headers=admin_headers)
    assert rides_pune.status_code == 200
    assert rides_pune.json()["total"] == 12

    rides_ncr = client.get("/api/rides?data_source=HISTORICAL_NCR&page_size=10", headers=admin_headers)
    assert rides_ncr.status_code == 200
    assert rides_ncr.json()["total"] == 160609
    assert len(rides_ncr.json()["items"]) == 10

    # 3. Predictions & Model Info
    model_info = client.get("/api/predictions/model-info", headers=admin_headers)
    assert model_info.status_code == 200
    assert model_info.json()["is_validated_on_pune"] is False

    pred_gen = client.post(
        "/api/predictions/generate",
        json={"target_date": "2026-12-07", "target_hour": 18, "event_type": "Normal Day"},
        headers=admin_headers,
    )
    assert pred_gen.status_code == 200
    pred_body = pred_gen.json()
    assert len(pred_body["predictions"]) == 10
    assert len(pred_body["hourly_forecast"]) == 24
    created_pred_ids = [p["id"] for p in pred_body["predictions"]]

    # 4. Hotspots
    hotspots = client.get("/api/hotspots?target_date=2026-12-07&target_hour=18", headers=admin_headers)
    assert hotspots.status_code == 200
    assert len(hotspots.json()["hotspots"]) == 10

    # 5. End-to-End Allocation Workflow (Recommend -> Admin Approve -> Driver Accept -> Admin Verify)
    rec = client.post(
        "/api/allocations/recommend",
        json={"target_date": "2026-12-07", "target_hour": 18, "event_type": "Normal Day"},
        headers=admin_headers,
    )
    assert rec.status_code == 200
    rec_data = rec.json()
    assert rec_data["total_recommended_moves"] >= 1

    # Pick DRV-101 (driver@taxifleet.com) and Hinjewadi IT Park (PUNE-HIN) for full roundtrip test
    with SessionLocal() as db:
        drv_101 = db.query(Driver).filter(Driver.driver_code == "DRV-101").first()
        hin_zone = db.query(Zone).filter(Zone.code == "PUNE-HIN").first()
        kot_zone = db.query(Zone).filter(Zone.code == "PUNE-KOT").first()
        drv_101_id = drv_101.id
        hin_zone_id = hin_zone.id
        kot_zone_id = kot_zone.id

    approve = client.post(
        "/api/allocations/approve",
        json={
            "driver_id": drv_101_id,
            "zone_id": hin_zone_id,
            "distance_km": 11.8,
            "reason": "Peak hour IT park shortage",
        },
        headers=admin_headers,
    )
    assert approve.status_code == 200
    alloc_id = approve.json()["allocation_id"]
    assert approve.json()["status"] == "PENDING_DRIVER"

    # Double-booking guard
    dup_approve = client.post(
        "/api/allocations/approve",
        json={"driver_id": drv_101_id, "zone_id": hin_zone_id},
        headers=admin_headers,
    )
    assert dup_approve.status_code == 409

    # Driver views dashboard and sees active PENDING_DRIVER allocation
    drv_me = client.get("/api/driver/me", headers=driver_headers)
    assert drv_me.status_code == 200
    assert drv_me.json()["active_allocation"]["id"] == alloc_id
    assert drv_me.json()["active_allocation"]["status"] == "PENDING_DRIVER"

    # Driver accepts allocation
    drv_accept = client.post(
        f"/api/driver/allocations/{alloc_id}/respond",
        json={"decision": "ACCEPT", "notes": "En route to Hinjewadi"},
        headers=driver_headers,
    )
    assert drv_accept.status_code == 200
    assert drv_accept.json()["status"] == "ACCEPTED"
    assert drv_accept.json()["current_zone_id"] == hin_zone_id

    # Admin verifies audit history and notification
    alloc_hist = client.get("/api/allocations/history", headers=admin_headers)
    assert alloc_hist.status_code == 200
    actions = [h["action"] for h in alloc_hist.json()["audit_history"]]
    assert "ADMIN_APPROVED" in actions
    assert "DRIVER_ACCEPTED" in actions

    admin_notifs = client.get("/api/notifications", headers=admin_headers)
    assert admin_notifs.status_code == 200
    assert any("Accepted Allocation" in n["title"] for n in admin_notifs.json())

    # Cleanup test mutations so seeded demo state stays pristine
    with SessionLocal() as db:
        db.query(Notification).filter(Notification.related_allocation_id == alloc_id).delete()
        db.query(AllocationHistory).filter(AllocationHistory.allocation_id == alloc_id).delete()
        db.query(DriverAllocation).filter(DriverAllocation.id == alloc_id).delete()
        db.query(DemandPrediction).filter(DemandPrediction.id.in_(created_pred_ids)).delete(synchronize_session=False)
        drv = db.query(Driver).filter(Driver.id == drv_101_id).first()
        if drv:
            drv.current_zone_id = kot_zone_id
            drv.status = "AVAILABLE"
        db.commit()
