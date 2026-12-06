"""Driver allocation engine (decoupled from the Random Forest demand predictor).

Uses:
- Predicted zone demand and demand level (HIGH / MEDIUM / LOW)
- Current available & assigned drivers per zone
- Active allocation lock (prevents assigning one driver to multiple active allocations)
- Haversine geographical distance between driver's current coordinates and target zone
"""

import math
from typing import Iterable


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Calculate great-circle distance in kilometers between two WGS84 coordinates."""
    radius_km = 6371.0
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    d_phi = math.radians(lat2 - lat1)
    d_lambda = math.radians(lon2 - lon1)
    a = (
        math.sin(d_phi / 2.0) ** 2
        + math.cos(phi1) * math.cos(phi2) * (math.sin(d_lambda / 2.0) ** 2)
    )
    return round(2.0 * radius_km * math.atan2(math.sqrt(a), math.sqrt(1.0 - a)), 2)


def calculate_required_drivers(predicted_demand: float, demand_level: str) -> int:
    """Translate predicted hourly zone demand into target driver headcount.

    Because NCR zone-tier hourly averages fall in ~0.5..9.0 rides/zone-tier/hour,
    we compute target fleet coverage as:
      - HIGH demand:   max(3, ceil(predicted_demand * 0.75))
      - MEDIUM demand: max(2, ceil(predicted_demand * 0.55))
      - LOW demand:    max(1, ceil(predicted_demand * 0.35))
    """
    if demand_level == "HIGH":
        return max(3, math.ceil(predicted_demand * 0.75))
    if demand_level == "MEDIUM":
        return max(2, math.ceil(predicted_demand * 0.55))
    return max(1, math.ceil(predicted_demand * 0.35))


def generate_allocation_plan(
    zone_forecasts: list[dict],
    drivers: list[dict],
    active_allocated_driver_ids: Iterable[int],
) -> dict:
    """Compute zone driver requirements and match eligible available drivers without double-booking."""
    locked_driver_ids = set(active_allocated_driver_ids)

    # Count current available and already-assigned drivers per zone
    available_by_zone: dict[int, list[dict]] = {}
    assigned_count_by_zone: dict[int, int] = {}
    for drv in drivers:
        zid = drv.get("current_zone_id")
        if drv["status"] == "AVAILABLE" and zid is not None:
            available_by_zone.setdefault(zid, []).append(drv)
        if drv["id"] in locked_driver_ids and drv.get("active_target_zone_id") is not None:
            tzid = drv["active_target_zone_id"]
            assigned_count_by_zone[tzid] = assigned_count_by_zone.get(tzid, 0) + 1

    zone_summaries = []
    shortage_zones = []
    surplus_zone_ids = set()

    for zf in zone_forecasts:
        zid = zf["zone_id"]
        avail_count = len(available_by_zone.get(zid, []))
        assigned_count = assigned_count_by_zone.get(zid, 0)
        required_count = calculate_required_drivers(
            zf["predicted_demand"], zf["demand_level"]
        )
        effective_supply = avail_count + assigned_count
        recommended_additional = max(0, required_count - effective_supply)

        summary = {
            "zone_id": zid,
            "zone_code": zf["zone_code"],
            "zone_name": zf["zone_name"],
            "latitude": zf["latitude"],
            "longitude": zf["longitude"],
            "predicted_demand": zf["predicted_demand"],
            "demand_level": zf["demand_level"],
            "available_drivers": avail_count,
            "assigned_drivers": assigned_count,
            "required_drivers": required_count,
            "recommended_additional_drivers": recommended_additional,
        }
        zone_summaries.append(summary)

        if recommended_additional > 0:
            shortage_zones.append(summary)
        elif effective_supply > required_count:
            surplus_zone_ids.add(zid)

    # Prioritize HIGH demand zones first, then largest shortage
    level_rank = {"HIGH": 0, "MEDIUM": 1, "LOW": 2}
    shortage_zones.sort(
        key=lambda z: (level_rank.get(z["demand_level"], 3), -z["recommended_additional_drivers"], -z["predicted_demand"])
    )

    # Candidate pool: AVAILABLE drivers NOT already locked in an active allocation.
    # Drivers in surplus/balanced zones are preferred first; if needed, drivers in
    # strictly lower-priority zones (e.g. LOW/MEDIUM) can be reallocated to HIGH demand zones.
    zone_rank_by_id = {
        z["zone_id"]: level_rank.get(z["demand_level"], 3) for z in zone_summaries
    }
    zone_demand_by_id = {
        z["zone_id"]: z["predicted_demand"] for z in zone_summaries
    }
    shortage_zone_ids = {z["zone_id"] for z in shortage_zones}
    all_eligible_drivers = [
        drv
        for drv in drivers
        if drv["status"] == "AVAILABLE" and drv["id"] not in locked_driver_ids
    ]

    used_driver_ids: set[int] = set()
    recommendations = []

    for zone in shortage_zones:
        needed = zone["recommended_additional_drivers"]
        target_rank = level_rank.get(zone["demand_level"], 3)
        target_is_unserved = (zone["available_drivers"] + zone["assigned_drivers"]) == 0
        # Rank remaining eligible candidates:
        # 0 = surplus zone, 1 = balanced zone, 2 = strictly lower demand tier,
        # 3 = rescue unserved (0-driver) higher-demand hotspot from lower-demand zone
        scored_candidates = []
        for drv in all_eligible_drivers:
            if drv["id"] in used_driver_ids:
                continue
            cur_zid = drv.get("current_zone_id")
            if cur_zid == zone["zone_id"]:
                continue
            if cur_zid in surplus_zone_ids:
                pool_tier = 0
            elif cur_zid not in shortage_zone_ids:
                pool_tier = 1
            elif zone_rank_by_id.get(cur_zid, 3) > target_rank:
                pool_tier = 2
            elif target_is_unserved and zone["predicted_demand"] > zone_demand_by_id.get(cur_zid, 0.0) + 0.5:
                pool_tier = 3
            else:
                # Do not drain a zone of equal or higher demand priority
                continue

            if drv.get("latitude") is not None and drv.get("longitude") is not None:
                dist_km = haversine_km(
                    drv["latitude"], drv["longitude"], zone["latitude"], zone["longitude"]
                )
            else:
                dist_km = 99.0
            scored_candidates.append((pool_tier, dist_km, drv))

        scored_candidates.sort(key=lambda item: (item[0], item[1]))

        for _is_surplus, dist_km, drv in scored_candidates[:needed]:
            used_driver_ids.add(drv["id"])
            recommendations.append(
                {
                    "driver_id": drv["id"],
                    "driver_code": drv["driver_code"],
                    "driver_name": drv["name"],
                    "from_zone_id": drv.get("current_zone_id"),
                    "from_zone_name": drv.get("current_zone_name", "Unassigned"),
                    "target_zone_id": zone["zone_id"],
                    "target_zone_code": zone["zone_code"],
                    "target_zone_name": zone["zone_name"],
                    "demand_level": zone["demand_level"],
                    "predicted_demand": zone["predicted_demand"],
                    "recommended_drivers_needed": zone["recommended_additional_drivers"],
                    "distance_km": dist_km,
                    "reason": (
                        f"{zone['zone_name']} has {zone['demand_level']} predicted demand "
                        f"({zone['predicted_demand']}), {zone['available_drivers']} available vs "
                        f"{zone['required_drivers']} required drivers. Nearest available driver "
                        f"({dist_km} km away)."
                    ),
                }
            )

    return {
        "zone_summaries": zone_summaries,
        "recommendations": recommendations,
        "total_recommended_moves": len(recommendations),
    }
