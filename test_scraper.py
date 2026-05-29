"""
Scopre come JustETF applica il filtro 'Strategia Azionaria':
- Cerca i filtri nella sidebar
- Clicca uno (es. Europa)
- Cattura l'URL risultante e i parametri
"""
import asyncio
from playwright.async_api import async_playwright

async def test():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False)  # visibile per debug
        ctx = await browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/124.0 Safari/537.36",
            locale="it-IT",
            viewport={"width": 1440, "height": 900},
        )
        page = await ctx.new_page()

        # Intercetta tutte le richieste di rete
        requests_log = []
        page.on("request", lambda req: requests_log.append(req.url) if "search" in req.url.lower() else None)

        url = "https://www.justetf.com/it/search.html?search=ETFS&ls=XMIL&assetClass=class-equity&resetPage=true"
        print(f"Navigando: {url}")
        await page.goto(url, wait_until="domcontentloaded", timeout=60000)

        # Cookie
        try:
            await page.wait_for_selector("button[data-testid='uc-accept-all-button']", timeout=5000)
            await page.click("button[data-testid='uc-accept-all-button']")
            print("Cookie accettati")
        except:
            pass

        await page.wait_for_selector("#etfsTable", timeout=25000)
        print(f"URL iniziale: {page.url}")
        print(f"Titolo: {await page.title()}")

        # Cerca tutti i link/button nella sidebar che contengono testo strategia
        print("\n--- Cerca filtri strategia nella pagina ---")

        # Prova a trovare il filtro "Strategia azionaria" 
        strategy_selectors = [
            "text=Europa",
            "text=Nord America",
            "text=Mercati Emergenti",
            "[class*='strategy']",
            "[class*='filter'] a",
            ".filter-section a",
            "aside a",
            ".sidebar a",
        ]

        for sel in strategy_selectors:
            try:
                els = await page.locator(sel).all()
                if els:
                    print(f"\nTrovati {len(els)} elementi con '{sel}':")
                    for el in els[:5]:
                        txt = await el.inner_text()
                        href = await el.get_attribute("href") or ""
                        cls = await el.get_attribute("class") or ""
                        print(f"  testo='{txt.strip()[:40]}' href='{href[:80]}' class='{cls[:40]}'")
            except:
                pass

        # Cerca tutti i link che contengono parametri URL interessanti
        print("\n--- Link con parametri strategy/equity ---")
        all_links = await page.locator("a[href*='equity'], a[href*='strategy'], a[href*='Strategy']").all()
        print(f"Link trovati: {len(all_links)}")
        for lnk in all_links[:15]:
            txt = await lnk.inner_text()
            href = await lnk.get_attribute("href") or ""
            print(f"  '{txt.strip()[:30]}' -> {href[:120]}")

        # Prova a cliccare "Europa" se esiste
        print("\n--- Provo a cliccare 'Europa' ---")
        try:
            europa = page.locator("text=Europa").first
            await europa.click(timeout=3000)
            await page.wait_for_timeout(3000)
            new_url = page.url
            print(f"URL dopo click Europa: {new_url}")
        except Exception as e:
            print(f"Click Europa fallito: {e}")

        # Mostra le richieste di rete catturate
        print("\n--- Richieste di rete relative a 'search' ---")
        for r in requests_log[:20]:
            print(f"  {r[:150]}")

        await page.wait_for_timeout(3000)
        await browser.close()

asyncio.run(test())
