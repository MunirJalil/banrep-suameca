#!/usr/bin/env python3
"""
Use Playwright to load actual Suameca series pages and intercept the API calls
that fetch series data. This will tell us how the SPA maps page URLs to series IDs.
"""
import json, asyncio, re
from playwright.async_api import async_playwright

async def main():
    api_calls = []
    
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context(
            user_agent="Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            extra_http_headers={"Accept-Language": "es-CO,es;q=0.9,en;q=0.8"}
        )
        page = await context.new_page()
        
        async def handle_response(response):
            url = response.url
            if "estadisticaEconomicaRestService" in url or "/estadisticas-economicas-back/" in url:
                try:
                    body = await response.json()
                    api_calls.append({"url": url, "status": response.status, "body": body})
                    print(f"  API: {url[:120]}")
                except:
                    api_calls.append({"url": url, "status": response.status, "body": None})
                    print(f"  API (non-JSON): {url[:120]}")
        
        page.on("response", handle_response)
        
        # Try the known URL pattern from Google search results
        test_urls = [
            "https://suameca.banrep.gov.co/estadisticas-economicas/informacionSerie/1/tasa_cambio_peso_colombiano_trm_dolar_usd",
            "https://suameca.banrep.gov.co/estadisticas-economicas/informacionSerie/850/unidad_valor_real_uvr",
            "https://suameca.banrep.gov.co/estadisticas-economicas/informacionSerie/15274/tasa_interes_cero_cupon_tes_pesos_10_anos",
        ]
        
        for url in test_urls:
            api_calls.clear()
            print(f"\n=== Loading: {url.split('/')[-1]} ===")
            try:
                await page.goto(url, wait_until="networkidle", timeout=20000)
                await page.wait_for_timeout(5000)
                
                print(f"  API calls: {len(api_calls)}")
                for call in api_calls:
                    print(f"    [{call['status']}] {call['url'][:150]}")
                    if call["body"]:
                        # Look for series IDs in the response
                        body_str = json.dumps(call["body"])
                        ids = re.findall(r'"id"\s*:\s*(\d+)', body_str)
                        if ids:
                            print(f"      IDs found: {ids[:10]}")
            except Exception as e:
                print(f"  Error: {e}")
        
        # Also try the catalogo page
        api_calls.clear()
        print(f"\n=== Loading catalogo page ===")
        try:
            await page.goto("https://suameca.banrep.gov.co/estadisticas-economicas/catalogo", wait_until="networkidle", timeout=20000)
            await page.wait_for_timeout(5000)
            print(f"  API calls: {len(api_calls)}")
            for call in api_calls:
                print(f"    [{call['status']}] {call['url'][:150]}")
        except Exception as e:
            print(f"  Error: {e}")
        
        # Try the descarga-multiple page
        api_calls.clear()
        print(f"\n=== Loading descarga-multiple page ===")
        try:
            await page.goto("https://suameca.banrep.gov.co/descarga-multiple-de-datos/", wait_until="networkidle", timeout=20000)
            await page.wait_for_timeout(5000)
            print(f"  API calls: {len(api_calls)}")
            for call in api_calls:
                print(f"    [{call['status']}] {call['url'][:150]}")
                if call["body"]:
                    body_str = json.dumps(call["body"])
                    if len(body_str) > 100:
                        print(f"      Body: {body_str[:200]}")
        except Exception as e:
            print(f"  Error: {e}")
        
        # Save all API calls
        with open("/tmp/suameca_series_api_calls.json", "w") as f:
            json.dump(api_calls, f, indent=2, ensure_ascii=False)
        
        await browser.close()

asyncio.run(main())