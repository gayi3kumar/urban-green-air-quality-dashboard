#!/usr/bin/env python3
import pandas as pd, json
from pathlib import Path
BASE = Path(__file__).resolve().parents[1]

def aggregate_green_cover(parks_geojson_path):
    with open(parks_geojson_path) as f:
        g = json.load(f)
    rows = []
    by_district = {}
    for feat in g["features"]:
        d = feat["properties"]["district"]
        by_district.setdefault(d, {"area_total":0, "trees_index":0, "parks":0})
        a = feat["properties"]["area_sq_m"]
        td = feat["properties"]["tree_density"]
        by_district[d]["area_total"] += a
        by_district[d]["trees_index"] += td * a
        by_district[d]["parks"] += 1
    for d,v in by_district.items():
        rows.append({
            "district": d,
            "parks_count": v["parks"],
            "park_area_sq_m": v["area_total"],
            "tree_density_index": round(v["trees_index"]/max(v["area_total"],1),3)
        })
    return pd.DataFrame(rows)

def aggregate_aqi(aq_csv_path):
    df = pd.read_csv(aq_csv_path, parse_dates=["timestamp"])
    overall = df.groupby("district")["pm25_aqi"].mean().rename("avg_aqi_overall")
    last24 = df[df["timestamp"] >= (df["timestamp"].max() - pd.Timedelta("24H"))]
    last24 = last24.groupby("district")["pm25_aqi"].mean().rename("avg_aqi_24h")
    return pd.concat([overall, last24], axis=1).reset_index()

def main():
    parks_df = aggregate_green_cover(BASE/"data"/"parks.geojson")
    aqi_df = aggregate_aqi(BASE/"data"/"air_quality.csv")
    pop_df = pd.read_csv(BASE/"data"/"population.csv")
    out = parks_df.merge(aqi_df, on="district", how="left").merge(pop_df, on="district", how="left")
    out["pop_in_good_air_%"] = ((50 - out["avg_aqi_overall"]).clip(lower=0)/50 * 100).round(1)
    out.to_csv(BASE/"data"/"district_kpis.csv", index=False)
    print("Wrote", BASE/"data"/"district_kpis.csv")

if __name__ == "__main__":
    main()
