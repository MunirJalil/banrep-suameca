#!/usr/bin/env python3
"""
Fetch the complete Suameca menu tree and extract all series/dashboard entries.
Then for each dashboard, find the corresponding series IDs.
"""
import json, urllib.request, re, time
import os

BASE = "https://suameca.banrep.gov.co/estadisticas-economicas-back/rest/estadisticaEconomicaRestService"
OUT_DIR = "/home/jarvis1976/.openclaw/workspace/banrep-suameca/data"
os.makedirs(OUT_DIR, exist_ok=True)

def fetch(url):
    req = urllib.request.Request(url, headers={
        "Accept": "application/json",
        "User-Agent": "Mozilla/5.0",
        "Origin": "https://suameca.banrep.gov.co",
        "Referer": "https://suameca.banrep.gov.co/"
    })
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return json.loads(resp.read().decode())
    except Exception as e:
        return {"error": str(e)}

def clean_name(s):
    return re.sub(r'<[^>]+>', '', s).strip() if s else ""

# 1. Fetch the full DASHBOARD tree
print("Fetching DASHBOARD menu tree...")
dashboard = fetch(f"{BASE}/consultaMenuXopcion?opcion=DASHBOARD")
print(f"Top-level items: {len(dashboard)}")

# Save it
with open(f"{OUT_DIR}/dashboard_tree.json", "w") as f:
    json.dump(dashboard, f, indent=2, ensure_ascii=False)

# 2. Recursively extract all dashboard entries
all_dashboards = []

def extract_dashboards(menu_item, path=""):
    item_id = menu_item.get("id", "?")
    name = clean_name(menu_item.get("nombre", ""))
    current_path = f"{path} > {name}" if path else name
    
    for d in menu_item.get("listaMenuDashBoard", []):
        all_dashboards.append({
            "dashboard_id": d.get("idDashBoard", "?"),
            "menu_id": item_id,
            "menu_path": current_path,
            "name": clean_name(d.get("nombre", "")),
            "url_slug": d.get("idUrl", ""),
            "url_encoded": d.get("UrlDashboard", ""),
            "info": d.get("informacionAdicional", ""),
        })
    
    for child in menu_item.get("menuHijos", []):
        extract_dashboards(child, current_path)

for item in dashboard:
    extract_dashboards(item)

print(f"Total dashboard entries: {len(all_dashboards)}")

# 3. Print the tree
def print_tree(item, indent=0):
    name = clean_name(item.get("nombre", ""))
    item_id = item.get("id", "?")
    dashboards = item.get("listaMenuDashBoard", [])
    prefix = "  " * indent
    print(f"{prefix}[{item_id}] {name} ({len(dashboards)} dashboards)")
    for d in dashboards:
        dname = clean_name(d.get("nombre", ""))
        print(f"{prefix}  -> [{d.get('idDashBoard')}] {dname[:70]}")
    for child in item.get("menuHijos", []):
        print_tree(child, indent + 1)

print("\n=== FULL MENU TREE ===")
for item in dashboard:
    print_tree(item, 0)

# 4. Print sample dashboards
print("\n=== Sample dashboards ===")
for d in all_dashboards[:30]:
    print(f"  [{d['dashboard_id']}] {d['name'][:50]} | info={d['info'][:30]} | slug={d['url_slug'][:40]}")

# 5. For each unique menu_id, fetch series via consultaMenuXId
print("\n=== Fetching series for all menu IDs ===")
unique_menu_ids = sorted(set(d["menu_id"] for d in all_dashboards))
print(f"Unique menu IDs to fetch: {len(unique_menu_ids)}")

all_series = []
menu_series_map = {}

for mid in unique_menu_ids:
    result = fetch(f"{BASE}/consultaMenuXId?idMenu={mid}")
    series = result.get("SERIES", []) if isinstance(result, dict) else []
    if series:
        print(f"  Menu {mid}: {len(series)} series")
        for s in series:
            sid = s.get("id", "?")
            sname = s.get("nombre", "?")
            freq = s.get("descripcionPeriodicidad", "?")
            unit = s.get("unidadCorta", "?")
            all_series.append({
                "id": sid,
                "nombre": sname,
                "frecuencia": freq,
                "unidad": unit,
                "menu_id": mid,
                "categoria_n1": s.get("categoriaNivel1", ""),
                "categoria_n2": s.get("categoriaNivel2", ""),
                "categoria_n3": s.get("categoriaNivel3", ""),
                "fecha_inicial": s.get("fechaInicial", ""),
                "fecha_final": s.get("fechaFinal", ""),
                "fuente": s.get("fuente", ""),
            })
            print(f"    [{sid}] {sname[:50]} ({freq})")
        menu_series_map[mid] = len(series)
    time.sleep(0.1)

print(f"\nTotal series found: {len(all_series)}")
print(f"Menus with series: {len(menu_series_map)}")

# Save everything
with open(f"{OUT_DIR}/all_dashboards.json", "w") as f:
    json.dump(all_dashboards, f, indent=2, ensure_ascii=False)

with open(f"{OUT_DIR}/all_series.json", "w") as f:
    json.dump(all_series, f, indent=2, ensure_ascii=False)

with open(f"{OUT_DIR}/menu_series_map.json", "w") as f:
    json.dump(menu_series_map, f, indent=2)

print(f"\nSaved to {OUT_DIR}/")