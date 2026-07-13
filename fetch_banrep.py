#!/usr/bin/env python3
"""
BanRep Suameca CLI — Fetch any series from Banco de la República's Suameca portal.

Usage:
  python3 fetch_banrep.py --series 15274 --last 100              # Last 100 data points
  python3 fetch_banrep.py --series 15274 --last 30 --format csv  # CSV output
  python3 fetch_banrep.py --series 15274 --last 30 --format json # JSON output
  python3 fetch_banrep.py --search "TES"                          # Search by keyword
  python3 fetch_banrep.py --search "inflación"                    # Search in Spanish
  python3 fetch_banrep.py --list                                  # List all series
  python3 fetch_banrep.py --list --category "Tasas de interés"   # Filter by category
  python3 fetch_banrep.py --info 15274                            # Series metadata only
  python3 fetch_banrep.py --series 15274,15273,15272 --last 5   # Multiple series at once

API Documentation:
  Base URL: https://suameca.banrep.gov.co/estadisticas-economicas-back/rest/estadisticaEconomicaRestService
  
  Endpoints:
  - consultaMenuXopcion?opcion=CATALOGO_DATOS  → Full catalog tree
  - consultaMenuXId?idMenu={menu_id}           → Series metadata for a menu
  - consultaInformacionSerieXTipoDato?idSerie={ids}&tipoDato=0&cantDatos={n}  → Series data
  
  tipoDato: 0=latest N, 1=all available
  cantDatos: number of data points to fetch
"""
import argparse, json, csv, sys, os, re, urllib.request, urllib.parse
from datetime import datetime

BASE = "https://suameca.banrep.gov.co/estadisticas-economicas-back/rest/estadisticaEconomicaRestService"
CATALOG_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "banrep-suameca", "data", "all_series_catalog.json")

def fetch_json(url):
    """Fetch JSON from an API endpoint."""
    req = urllib.request.Request(url, headers={
        "Accept": "application/json",
        "User-Agent": "Mozilla/5.0",
        "Origin": "https://suameca.banrep.gov.co",
        "Referer": "https://suameca.banrep.gov.co/"
    })
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read().decode())

def fetch_series_data(series_ids, n=100):
    """Fetch data for one or more series IDs."""
    ids_str = ",".join(str(sid) for sid in series_ids)
    url = f"{BASE}/consultaInformacionSerieXTipoDato?idSerie={ids_str}&tipoDato=0&cantDatos={n}"
    return fetch_json(url)

def fetch_series_info(series_id):
    """Fetch metadata for a single series."""
    url = f"{BASE}/consultaSerieActiva?idSeries={series_id}"
    return fetch_json(url)

def load_catalog():
    """Load the local series catalog."""
    if not os.path.exists(CATALOG_PATH):
        print(f"Error: Catalog file not found at {CATALOG_PATH}", file=sys.stderr)
        print("Run the catalog builder first: python3 scripts/_walk_catalog.py", file=sys.stderr)
        sys.exit(1)
    with open(CATALOG_PATH) as f:
        return json.load(f)

def search_series(keyword, catalog=None):
    """Search the catalog for series matching a keyword."""
    if catalog is None:
        catalog = load_catalog()
    keyword_lower = keyword.lower()
    results = []
    for s in catalog:
        if (keyword_lower in s["nombre"].lower() or 
            keyword_lower in s.get("categoria_n1", "").lower() or
            keyword_lower in s.get("categoria_n2", "").lower() or
            keyword_lower in s.get("categoria_n3", "").lower() or
            keyword_lower in s.get("menu_path", "").lower()):
            results.append(s)
    return results

def list_series(category=None, catalog=None):
    """List all series, optionally filtered by category."""
    if catalog is None:
        catalog = load_catalog()
    if category:
        cat_lower = category.lower()
        catalog = [s for s in catalog if cat_lower in s.get("categoria_n1", "").lower()]
    return catalog

def _parse_data_point(timestamp_ms, value):
    """Convert a [timestamp_ms, value] pair to (date_string, value)."""
    from datetime import datetime, timezone
    dt = datetime.fromtimestamp(timestamp_ms / 1000, tz=timezone.utc)
    return dt.strftime("%Y-%m-%d"), value

def format_csv(data, series_info=None):
    """Format series data as CSV."""
    if isinstance(data, dict):
        data = [data]
    
    writer = csv.writer(sys.stdout)
    writer.writerow(["series_id", "series_name", "date", "value"])
    
    for series in data:
        if not isinstance(series, dict):
            continue
        sid = series.get("id", "?")
        name = series.get("nombre", "")
        series_data = series.get("data", [])
        for point in series_data:
            if isinstance(point, list) and len(point) >= 2:
                date_str, val = _parse_data_point(point[0], point[1])
                writer.writerow([sid, name, date_str, val])

def format_json_output(data):
    """Format as pretty JSON."""
    print(json.dumps(data, indent=2, ensure_ascii=False))

def format_table(data):
    """Format as a simple text table."""
    if isinstance(data, dict):
        data = [data]
    
    for series in data:
        if not isinstance(series, dict):
            continue
        sid = series.get("id", "?")
        name = series.get("nombre", "?")[:50]
        unit = series.get("unidadCorta", "")
        freq = series.get("descripcionPeriodicidad", "")
        latest_date = series.get("fecha", "?")
        latest_val = series.get("valor", "?")
        
        print(f"\n[{sid}] {name}")
        print(f"    Frecuencia: {freq} | Unidad: {unit} | Último: {latest_val} ({latest_date})")
        print(f"    {'Fecha':12s}  {'Valor':>12s}")
        print(f"    {'─'*12}  {'─'*12}")
        
        series_data = series.get("data", [])
        for point in series_data:
            if isinstance(point, list) and len(point) >= 2:
                date_str, val = _parse_data_point(point[0], point[1])
                if val is not None:
                    print(f"    {date_str:12s}  {val:>12.4f}")

def main():
    parser = argparse.ArgumentParser(
        description="Fetch data from Banco de la República Suameca portal",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__
    )
    
    parser.add_argument("--series", "-s", type=str, help="Series ID(s), comma-separated (e.g., 15274 or 15274,15273)")
    parser.add_argument("--last", "-n", type=int, default=30, help="Number of data points to fetch (default: 30)")
    parser.add_argument("--format", "-f", choices=["json", "csv", "table"], default="table", help="Output format (default: table)")
    parser.add_argument("--search", type=str, help="Search for series by keyword")
    parser.add_argument("--list", action="store_true", help="List all available series")
    parser.add_argument("--category", "-c", type=str, help="Filter by category (used with --list)")
    parser.add_argument("--info", "-i", type=int, help="Show metadata for a series ID")
    
    args = parser.parse_args()
    
    # Search mode
    if args.search:
        results = search_series(args.search)
        if not results:
            print(f"No series found matching '{args.search}'")
            sys.exit(0)
        print(f"Found {len(results)} series matching '{args.search}':\n")
        for s in results:
            print(f"  [{s['id']}] {s['nombre']}")
            print(f"        Frecuencia: {s['frecuencia']} | Unidad: {s['unidad']}")
            print(f"        Categoría: {s.get('categoria_n1', '')} > {s.get('categoria_n2', '')}")
            print(f"        Menu: {s.get('menu_path', '')}")
            print()
        sys.exit(0)
    
    # List mode
    if args.list:
        results = list_series(args.category)
        if args.category:
            print(f"Series in category '{args.category}' ({len(results)} total):\n")
        else:
            print(f"All available series ({len(results)} total):\n")
        
        # Group by category
        categories = {}
        for s in results:
            cat = s.get("categoria_n1", "Other")
            if cat not in categories:
                categories[cat] = []
            categories[cat].append(s)
        
        for cat in sorted(categories.keys()):
            print(f"=== {cat} ===")
            for s in categories[cat]:
                print(f"  [{s['id']}] {s['nombre'][:60]} ({s['frecuencia']})")
            print()
        sys.exit(0)
    
    # Info mode — try API first, fall back to catalog
    if args.info:
        info = fetch_series_info(args.info)
        if info and isinstance(info, list) and info:
            for s in info:
                print(f"Series ID: {s.get('id', '?')}")
                print(f"  Name: {s.get('nombre', '?')}")
                print(f"  Category: {s.get('categoria', '?')} > {s.get('subcategoria', '?')}")
                print(f"  Unit: {s.get('unidad', '?')}")
                print(f"  Frequency: {s.get('descripcionPeriodicidad', '?')}")
                print(f"  Source: {s.get('fuente', '?')}")
                print(f"  Start date: {s.get('fechaInicial', '?')}")
                print(f"  End date: {s.get('fechaFinal', '?')}")
                print(f"  Last value: {s.get('valor', '?')} ({s.get('fecha', '?')})")
                print(f"  Geography: {s.get('geografia', '?')}")
                print(f"  Description: {s.get('descripcion', '?')[:200]}")
        else:
            # Fall back to catalog
            catalog = load_catalog()
            match = next((s for s in catalog if s["id"] == args.info), None)
            if match:
                print(f"Series ID: {match['id']}")
                print(f"  Name: {match['nombre']}")
                print(f"  Category: {match.get('categoria_n1', '?')} > {match.get('categoria_n2', '?')}")
                print(f"  Unit: {match.get('unidad', '?')}")
                print(f"  Frequency: {match.get('frecuencia', '?')}")
                print(f"  Source: {match.get('fuente', '?')}")
                print(f"  Start date: {match.get('fecha_inicial', '?')}")
                print(f"  End date: {match.get('fecha_final', '?')}")
                print(f"  Menu: {match.get('menu_path', '?')}")
            else:
                print(f"Series {args.info} not found in catalog or API.")
        sys.exit(0)
    
    # Fetch mode
    if args.series:
        ids = [int(s.strip()) for s in args.series.split(",")]
        data = fetch_series_data(ids, args.last)
        
        if args.format == "json":
            format_json_output(data)
        elif args.format == "csv":
            format_csv(data)
        else:
            format_table(data)
        sys.exit(0)
    
    # No arguments — show help
    parser.print_help()

if __name__ == "__main__":
    main()