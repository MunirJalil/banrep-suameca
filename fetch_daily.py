#!/usr/bin/env python3
"""
Automated BanRep data pipeline — fetch key daily series and save to JSON.
Designed to run via cron job each morning.
"""
import json, urllib.request, os, sys
from datetime import datetime, timezone

BASE = "https://suameca.banrep.gov.co/estadisticas-economicas-back/rest/estadisticaEconomicaRestService"
DATA_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "banrep-suameca", "data")

# Key series to fetch daily
DAILY_SERIES = {
    "trm": {"id": 1, "label": "TRM"},
    "tpm": {"id": 59, "label": "Tasa de Política Monetaria"},
    "tib": {"id": 89, "label": "Tasa Interbancaria"},
    "tes_1y": {"id": 15272, "label": "TES Cero Cupón pesos 1 año"},
    "tes_5y": {"id": 15273, "label": "TES Cero Cupón pesos 5 años"},
    "tes_10y": {"id": 15274, "label": "TES Cero Cupón pesos 10 años"},
    "tes_uvr_1y": {"id": 15275, "label": "TES Cero Cupón UVR 1 año"},
    "tes_uvr_5y": {"id": 15276, "label": "TES Cero Cupón UVR 5 años"},
    "tes_uvr_10y": {"id": 15277, "label": "TES Cero Cupón UVR 10 años"},
    "colcap": {"id": 6, "label": "COLCAP"},
    "reserves": {"id": 15051, "label": "Reservas Internacionales"},
    "uvr": {"id": 850, "label": "UVR"},
}

def fetch(url):
    req = urllib.request.Request(url, headers={
        "Accept": "application/json",
        "User-Agent": "Mozilla/5.0",
        "Origin": "https://suameca.banrep.gov.co",
        "Referer": "https://suameca.banrep.gov.co/"
    })
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read().decode())

def main():
    os.makedirs(DATA_DIR, exist_ok=True)
    
    # Fetch all daily series in one API call
    ids = [str(s["id"]) for s in DAILY_SERIES.values()]
    ids_str = ",".join(ids)
    url = f"{BASE}/consultaInformacionSerieXTipoDato?idSerie={ids_str}&tipoDato=0&cantDatos=5"
    
    print(f"Fetching {len(ids)} series from BanRep Suameca...")
    data = fetch(url)
    
    # Parse results
    results = {}
    for series in data:
        if not isinstance(series, dict):
            continue
        sid = series.get("id")
        name = series.get("nombre", "")
        latest_date = series.get("fecha", "")
        latest_val = series.get("valor")
        series_data = series.get("data", [])
        
        # Find which key this maps to
        key = None
        for k, v in DAILY_SERIES.items():
            if v["id"] == sid:
                key = k
                break
        
        if key:
            results[key] = {
                "id": sid,
                "label": DAILY_SERIES[key]["label"],
                "name": name,
                "latest_date": latest_date,
                "latest_value": latest_val,
                "unit": series.get("unidadCorta", ""),
                "frequency": series.get("descripcionPeriodicidad", ""),
                "data_points": [
                    {
                        "date": datetime.fromtimestamp(p[0] / 1000, tz=timezone.utc).strftime("%Y-%m-%d"),
                        "value": p[1]
                    }
                    for p in series_data if isinstance(p, list) and len(p) >= 2
                ]
            }
            print(f"  {key}: {latest_val} ({latest_date})")
    
    # Save with timestamp
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    output = {
        "fetch_time": now,
        "source": "BanRep Suameca API",
        "series_count": len(results),
        "series": results
    }
    
    # Save latest snapshot
    snapshot_path = os.path.join(DATA_DIR, "daily_snapshot.json")
    with open(snapshot_path, "w") as f:
        json.dump(output, f, indent=2, ensure_ascii=False)
    print(f"\nSaved snapshot to {snapshot_path}")
    
    # Also save individual series files for easy access
    for key, val in results.items():
        path = os.path.join(DATA_DIR, f"series_{key}.json")
        with open(path, "w") as f:
            json.dump(val, f, indent=2, ensure_ascii=False)
    
    print(f"Saved {len(results)} individual series files")
    return results

if __name__ == "__main__":
    main()