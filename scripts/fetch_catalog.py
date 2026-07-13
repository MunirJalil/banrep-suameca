#!/usr/bin/env python3
"""
Fetch the MEGA MENU and CATALOGO_DATOS from Suameca.
These are the key endpoints discovered from Playwright interception.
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
        with urllib.request.urlopen(req, timeout=30) as resp:
            data = resp.read().decode()
            # Some endpoints return non-JSON (like consultaMegaMenu)
            try:
                return json.loads(data)
            except:
                return {"raw": data[:5000]}
    except Exception as e:
        return {"error": str(e)}

# 1. Fetch MEGA MENU
print("=== Fetching MEGA MENU ===")
mega_menu = fetch(f"{BASE}/consultaMegaMenu")
if "error" in mega_menu:
    print(f"Error: {mega_menu['error']}")
elif "raw" in mega_menu:
    print(f"Non-JSON response: {mega_menu['raw'][:200]}")
else:
    print(f"Mega menu items: {len(mega_menu) if isinstance(mega_menu, list) else 'unknown'}")
    if isinstance(mega_menu, list):
        for item in mega_menu[:20]:
            name = item.get("nombre", "?")
            item_id = item.get("id", "?")
            children = item.get("menuHijos", [])
            print(f"  [{item_id}] {name} ({len(children)} children)")
    with open("/home/jarvis1976/.openclaw/workspace/banrep-suameca/data/mega_menu.json", "w") as f:
        json.dump(mega_menu, f, indent=2, ensure_ascii=False)

# 2. Fetch CATALOGO_DATOS
print("\n=== Fetching CATALOGO_DATOS ===")
catalogo = fetch(f"{BASE}/consultaMenuXopcion?opcion=CATALOGO_DATOS")
if "error" in catalogo:
    print(f"Error: {catalogo['error']}")
else:
    count = len(catalogo) if isinstance(catalogo, list) else 0
    print(f"Catalogo items: {count}")
    if isinstance(catalogo, list):
        for item in catalogo[:30]:
            name = item.get("nombre", "?")
            item_id = item.get("id", "?")
            parent = item.get("idPadre", "?")
            children = item.get("menuHijos", [])
            dashboards = item.get("listaMenuDashBoard", [])
            enlace = item.get("enlace_pagina_externa", "")
            print(f"  [{item_id}] (parent={parent}) {name[:50]} | children={len(children)} dashboards={len(dashboards)} enlace={enlace[:30]}")
    with open("/home/jarvis1976/.openclaw/workspace/banrep-suameca/data/catalogo_datos.json", "w") as f:
        json.dump(catalogo, f, indent=2, ensure_ascii=False)

# 3. Also try consultaPropiedad endpoints
print("\n=== Fetching properties ===")
for key in ["URL_SERVIDOR_EXPORTACION", "URL_SERIE_HITORICO"]:
    result = fetch(f"{BASE}/consultaPropiedad?llave={key}")
    print(f"  {key}: {json.dumps(result)[:200]}")

# 4. Try other CATALOGO options
print("\n=== Trying other catalogo options ===")
for opt in ["CATALOGO", "CATALOGO_SERIES", "CATALOGO_TABLA", "TABLA_SERIES", 
            "DESCARGA_MULTIPLE", "SERIES_ACTIVAS", "ALL"]:
    result = fetch(f"{BASE}/consultaMenuXopcion?opcion={opt}")
    if result and isinstance(result, list) and len(result) > 0:
        print(f"  {opt}: {len(result)} items")
    elif result and "error" not in result and "raw" not in result:
        print(f"  {opt}: {json.dumps(result)[:100]}")
    time.sleep(0.1)