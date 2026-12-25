# BanRep Suameca — Colombia Economic Data Fetcher

Fetch any economic series from Banco de la República (BanRep) Colombia's [Suameca portal](https://suameca.banrep.gov.co) via a reverse-engineered REST API. No authentication required — just direct API calls.

## Features

- **255 series** across 6 categories (interest rates, inflation, FX, external sector, economic activity, public sector)
- **CLI tool** for searching, listing, and fetching data
- **Daily pipeline** for automated snapshots of key series
- **No API key needed** — BanRep's API is open
- **Multiple output formats**: table, CSV, JSON

## Installation

```bash
git clone https://github.com/MunirJalil/banrep-suameca.git
cd banrep-suameca
pip install -r requirements.txt
```

## Usage

### Search for series
```bash
python3 fetch_banrep.py --search "TES"
python3 fetch_banrep.py --search "inflación"
python3 fetch_banrep.py --search "TRM"
```

### List all series (optionally by category)
```bash
python3 fetch_banrep.py --list
python3 fetch_banrep.py --list --category "Tasas de interés"
```

### Get series metadata
```bash
python3 fetch_banrep.py --info 15274
```

### Fetch data points
```bash
# Last 30 data points in table format
python3 fetch_banrep.py --series 15274 --last 30

# Multiple series in CSV format
python3 fetch_banrep.py --series 15272,15273,15274 --last 100 --format csv

# JSON format for programmatic use
python3 fetch_banrep.py --series 1 --last 365 --format json
```

### Daily pipeline (automated snapshot)
```bash
python3 fetch_daily.py
```
Fetches 12 key series in one API call: TRM, TPM, TIB, TES (6 tenors), COLCAP, Reserves, UVR.
Saves to `data/daily_snapshot.json` and individual series files.

## Key Series IDs

| ID | Name | Frequency |
|----|------|-----------|
| 1 | TRM (daily FX rate) | Daily |
| 59 | TPM (policy rate) | Daily |
| 89 | TIB (interbank rate) | Daily |
| 241 | IBR (benchmark rate) | Daily |
| 6 | COLCAP (stock index) | Daily |
| 850 | UVR (real value unit) | Daily |
| 15051 | International reserves | Monthly |
| 15272 | TES Cero Cupón pesos 1Y | Daily |
| 15273 | TES Cero Cupón pesos 5Y | Daily |
| 15274 | TES Cero Cupón pesos 10Y | Daily |
| 15275 | TES Cero Cupón UVR 1Y | Daily |
| 15276 | TES Cero Cupón UVR 5Y | Daily |
| 15277 | TES Cero Cupón UVR 10Y | Daily |
| 15000 | IPC (consumer price index) | Monthly |
| 15270 | Inflación total | Monthly |
| 853 | Meta de inflación | Annual |
| 15271 | PIB (GDP growth) | Quarterly |
| 15312 | Tasa de desempleo | Monthly |
| 15313 | Tasa de ocupación | Monthly |
| 15136 | Balanza de pagos cta corriente | Quarterly |

## API Reference

**Base URL**: `https://suameca.banrep.gov.co/estadisticas-economicas-back/rest/estadisticaEconomicaRestService`

**Endpoints**:
- `consultaMenuXopcion?opcion=CATALOGO_DATOS` — Full catalog tree
- `consultaMenuXId?idMenu={menu_id}` — Series metadata for a menu
- `consultaInformacionSerieXTipoDato?idSerie={ids}&tipoDato=0&cantDatos={n}` — Series data
- `consultaSerieActiva?idSeries={id}` — Active series info

**Headers required**:
```
Accept: application/json
Origin: https://suameca.banrep.gov.co
Referer: https://suameca.banrep.gov.co/
```

## Publication Lag

- **Daily series** (TES, TRM, policy rate): published same day or next day
- **Monthly series** (IPC, inflation): ~5-7 business days after period end
- **Quarterly series** (PIB, balance of payments): ~6-8 weeks after quarter end

## Data Files

- `data/all_series_catalog.json` — 255 series with metadata
- `data/catalogo_datos.json` — Full hierarchical catalog tree
- `data/daily_snapshot.json` — Latest daily pipeline output

## License

MIT

## Disclaimer

This is an unofficial tool. The API was reverse-engineered from the public Suameca web portal. BanRep may change their API at any time without notice.