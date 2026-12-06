# Demand Thresholds & Geographic Context Documentation

## 1. Historical Dataset & Model Configuration
- **Dataset:** `ncr_rides_final_event_dataset_2024.csv` (160,609 historical NCR ride records from 2024-01-01 to 2024-12-30 across 176 pickup locations).
- **Aggregation:** Pickup locations are grouped into 5 balanced volume tiers (`Tier1_Low` through `Tier5_Peak`) and aggregated into a zero-filled `(Date, hour, zone_tier)` demand grid.
- **Model:** `RandomForestRegressor(n_estimators=30, max_depth=8, random_state=42)` trained on an 80/20 train/test split using calendar, cyclical hour, weekend, peak-hour, event, and zone-tier features.

## 2. Demand Classification Thresholds (LOW / MEDIUM / HIGH)
Demand thresholds are **not** hardcoded arbitrarily; they are computed directly from the held-out NCR test-split prediction distribution in `ml/train_model.py` and stored in `ml/models/model_metadata.json`:
- **LOW:** `predicted_demand < P40` (below the 40th percentile of test-set predictions)
- **MEDIUM:** `P40 <= predicted_demand < P75` (between the 40th and 75th percentiles)
- **HIGH:** `predicted_demand >= P75` (at or above the 75th percentile)

## 3. NCR Model vs. Pune Pilot Simulation Boundary
- The Random Forest model is trained and evaluated **only on NCR historical rides**.
- It is **not validated** on actual Pune ride data.
- For the Pune pilot demonstration, Pune zones are mapped to NCR volume tiers with clearly labelled scenario weights (`context_type = "SIMULATED_PUNE_SCENARIO"`), while simulated Pune driver coordinates and demonstration rides (`data_source = "SIMULATED_PUNE"`) are stored separately from historical NCR records (`data_source = "HISTORICAL_NCR"`).
