#!/usr/bin/env python3
"""
Walk the CATALOGO_DATOS tree recursively and fetch series for each leaf menu.
Also use consultaMenuXId with the catalog IDs (1000, 2000, etc.) to get series.
"""
import json, urllib.request, re, time

BASE = "https://suameca.banrep.gov.co/estadisticas-economicas-back/rest/estadisticaEconomicaRestService"

def fetch(url):
    req = urllib.request.Request(url, headers={
        "Accept": "application/json",
        "User-Agent": "Mozilla/5.0",
        "Origin": "https://suameca.banrep.gov.co",
        "Referer": "https://suameca.banrep.gov.co/"
    })
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            return json.loads(resp.read().decode())
    except Exception as e:
        return {"error": str(e)}

# Load CATALOGO_DATOS
with open("/home/jarvis1976/.openclaw/workspace/banrep-suameca/data/catalogo_datos.json") as f:
    catalogo = json.load(f)

# Recursively collect all menu IDs from the tree
all_menu_ids = []
all_enlaces = []

def walk_tree(items, path=""):
    for item in items:
        item_id = item.get("id", "?")
        name = re.sub(r'<[^>]+>', '', item.get("nombre", "")).strip()
        current_path = f"{path} > {name}" if path else name
        enlace = item.get("enlace_pagina_externa", "")
        children = item.get("menuHijos", [])
        dashboards = item.get("listaMenuDashBoard", [])
        
        all_menu_ids.append({"id": item_id, "path": current_path, "children": len(children), "dashboards": len(dashboards)})
        
        if enlace:
            all_enlaces.append({"id": item_id, "path": current_path, "enlace": enlace})
        
        if children:
            walk_tree(children, current_path)

walk_tree(catalogo)

print(f"Total menu items in CATALOGO tree: {len(all_menu_ids)}")
print(f"Menu items with enlaces: {len(all_enlaces)}")

# Print tree
print("\n=== CATALOGO TREE ===")
def print_tree(items, indent=0):
    for item in items:
        name = re.sub(r'<[^>]+>', '', item.get("nombre", "")).strip()
        item_id = item.get("id", "?")
        enlace = item.get("enlace_pagina_externa", "")
        children = item.get("menuHijos", [])
        dashboards = item.get("listaMenuDashBoard", [])
        prefix = "  " * indent
        enlace_str = f" → {enlace[:40]}" if enlace else ""
        print(f"{prefix}[{item_id}] {name}{enlace_str} ({len(children)}c, {len(dashboards)}d)")
        if children:
            print_tree(children, indent + 1)

print_tree(catalogo)

# Now fetch series for each menu ID using consultaMenuXId
print(f"\n=== Fetching series for {len(all_menu_ids)} menu IDs ===")
all_series = []

for i, m in enumerate(all_menu_ids):
    mid = m["id"]
    result = fetch(f"{BASE}/consultaMenuXId?idMenu={mid}")
    series = result.get("SERIES", []) if isinstance(result, dict) else []
    if series:
        for s in series:
            sid = s.get("id", "?")
            sname = s.get("nombre", "?")
            freq = s.get("descripcionPeriodicidad", "?")
            all_series.append({
                "id": sid,
                "nombre": sname,
                "frecuencia": freq,
                "unidad": s.get("unidadCorta", ""),
                "menu_id": mid,
                "menu_path": m["path"],
                "categoria_n1": s.get("categoriaNivel1", ""),
                "categoria_n2": s.get("categoriaNivel2", ""),
                "categoria_n3": s.get("categoriaNivel3", ""),
                "fecha_inicial": s.get("fechaInicial", ""),
                "fecha_final": s.get("fechaFinal", ""),
                "fuente": s.get("fuente", ""),
            })
        print(f"  [{i+1}/{len(all_menu_ids)}] Menu {mid} ({m['path'][:40]}): {len(series)} series")
    time.sleep(0.1)

print(f"\n=== Total series found: {len(all_series)} ===")

# Print all series
for s in all_series:
    print(f"  [{s['id']}] {s['nombre'][:50]} ({s['frecuencia']}) | {s['menu_path'][:40]}")

# Save
with open("/home/jarvis1976/.openclaw/workspace/banrep-suameca/data/all_series_catalog.json", "w") as f:
    json.dump(all_series, f, indent=2, ensure_ascii=False)

# Also create a search-friendly index
series_index = {}
for s in all_series:
    series_index[str(s["id"])] = {
        "nombre": s["nombre"],
        "frecuencia": s["frecuencia"],
        "unidad": s["unidad"],
        "menu_path": s["menu_path"],
    }

with open("/home/jarvis1976/.openclaw/workspace/banrep-suameca/data/series_index.json", "w") as f:
    json.dump(series_index, f, indent=2, ensure_ascii=False)

print(f"\nSaved {len(all_series)} series to banrep-suameca/data/")