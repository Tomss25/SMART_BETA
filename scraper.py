"""
JustETF Scraper – recupera ETF azionari quotati su Borsa Italiana (XMIL).
Usa Playwright (browser headless) per gestire il sito dinamico.

Struttura HTML rilevata (maggio 2026):
  - Tabella:   id="etfsTable"  (DataTables)
  - Righe:     <tr class="odd|even" role="row">
  - Col 0:     checkbox
  - Col 1:     <a class="link" href="/it/etf-profile.html?isin=XXXX">Nome Fondo</a>
  - Col 7+:    ISIN come testo nella cella
  - Next btn:  id="etfsTable_next"  (classe "disabled" sull'ultima pagina)
  - Totale:    "Vista da 1 a 25 di 1.232 elementi"  (#etfsTable_info)
"""

import asyncio
import concurrent.futures
import re

import pandas as pd
from bs4 import BeautifulSoup

try:
    from playwright.async_api import async_playwright
    PLAYWRIGHT_AVAILABLE = True
except ImportError:
    PLAYWRIGHT_AVAILABLE = False

# ─── Strategia Azionaria ──────────────────────────────────────────────────────

EQUITY_STRATEGIES = {
    "Tutti": "",
    "value": "Value",
    "bassa capitalizzazione": "Small Cap",
    "momentum": "Momentum Strategy",
    "bassa volatilità/rischio ponderato": "Minimum Variance Strategy",
    "fondamentali/qualità": "Fundamental",
    "eguale ponderazione": "Equal Weight Strategy",
    "dividendi": "Dividend",
    "strategia multi-fattore": "Multi Factor",
    "growth": "Growth",
}

BASE_URL = "https://www.justetf.com/it/search.html"

# Classi riga pubblicitaria da saltare
_AD_CLASSES = {"wAd", "highlighted-isin-ad", "etf-ad-row"}
# Pattern ISIN
_ISIN_RE = re.compile(r"^[A-Z]{2}[A-Z0-9]{9}[0-9]$")


# ─── Parser HTML ─────────────────────────────────────────────────────────────

def _parse_page(html: str) -> list[dict]:
    """Estrae righe ETF dall'HTML di una singola pagina JustETF."""
    soup = BeautifulSoup(html, "html.parser")
    rows_out: list[dict] = []

    # Trova tabella per ID
    table = soup.find("table", id="etfsTable")
    if table is None:
        # Fallback: cerca tabella con "Nome del Fondo" negli header
        for t in soup.find_all("table"):
            if "Nome del Fondo" in [th.get_text(strip=True) for th in t.find_all("th")]:
                table = t
                break
    if table is None:
        return rows_out

    for tr in table.find_all("tr", role="row"):
        # Salta righe pubblicitarie
        if set(tr.get("class", [])) & _AD_CLASSES:
            continue
        tds = tr.find_all("td")
        if len(tds) < 3:
            continue

        # Nome: tds[1] → <a class="link">
        name = None
        link_tag = tds[1].find("a", class_="link")
        if link_tag:
            name = link_tag.get_text(strip=True)
        if not name:
            name = tds[1].get_text(strip=True)

        # ISIN: prima cerca come testo nelle celle
        isin = None
        for td in tds:
            txt = td.get_text(strip=True)
            if _ISIN_RE.match(txt):
                isin = txt
                break
        # Fallback: estrailo dall'URL del link (?isin=XXXX)
        if isin is None and link_tag:
            href = link_tag.get("href", "")
            m = re.search(r"isin=([A-Z]{2}[A-Z0-9]{9}[0-9])", href)
            if m:
                isin = m.group(1)

        if isin and name:
            rows_out.append({"ISIN": isin, "Nome del Fondo": name})

    return rows_out


# ─── Playwright scraper (async) ───────────────────────────────────────────────

async def _scrape_async(equity_strategy: str = "") -> pd.DataFrame:
    """Apre JustETF in headless Chromium e raccoglie tutti gli ETF paginando."""

    params = "search=ETFS&ls=XMIL&assetClass=class-equity&resetPage=true"
    if equity_strategy:
        params += f"&equityStrategy={equity_strategy}"
    url = f"{BASE_URL}?{params}"

    all_rows: list[dict] = []

    async with async_playwright() as p:
        browser = await p.chromium.launch(
            headless=True,
            args=["--no-sandbox", "--disable-dev-shm-usage",
                  "--disable-gpu", "--disable-setuid-sandbox"],
        )
        ctx = await browser.new_context(
            user_agent=(
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/124.0.0.0 Safari/537.36"
            ),
            locale="it-IT",
            viewport={"width": 1440, "height": 900},
        )
        page = await ctx.new_page()

        # ── Naviga ────────────────────────────────────────────────────────────
        await page.goto(url, wait_until="domcontentloaded", timeout=60_000)

        # ── Accetta cookie (se presente il banner) ────────────────────────────
        try:
            await page.wait_for_selector(
                "button[data-testid='uc-accept-all-button']", timeout=5_000
            )
            await page.click("button[data-testid='uc-accept-all-button']")
            await page.wait_for_timeout(1_000)
        except Exception:
            pass

        # ── Aspetta tabella ───────────────────────────────────────────────────
        try:
            await page.wait_for_selector("#etfsTable", timeout=25_000)
        except Exception:
            await page.wait_for_timeout(6_000)

        # ── Paginazione DataTables ────────────────────────────────────────────
        # next btn: id="etfsTable_next"
        # disabled sull'ultima pagina → class contiene "disabled"
        MAX_PAGES = 100  # sicurezza (1232 ETF / 25 per pagina = ~50 pagine)
        seen_isins: set[str] = set()

        for page_num in range(1, MAX_PAGES + 1):
            # Breve attesa per caricamento pagina DataTables
            await page.wait_for_timeout(1_200)

            html = await page.content()
            rows = _parse_page(html)

            # Deduplicazione in tempo reale
            new_rows = [r for r in rows if r["ISIN"] not in seen_isins]
            if not new_rows and page_num > 1:
                break  # Nessun nuovo dato = fine
            for r in new_rows:
                seen_isins.add(r["ISIN"])
            all_rows.extend(new_rows)

            # Premi "next" se non è disabilitato
            try:
                next_btn = page.locator("#etfsTable_next")
                cls = await next_btn.get_attribute("class") or ""
                if "disabled" in cls:
                    break  # Ultima pagina
                await next_btn.click()
            except Exception:
                break  # Bottone non trovato → fine

        await browser.close()

    df = pd.DataFrame(all_rows)
    return df


# ─── Wrapper sincrono (thread dedicato) ──────────────────────────────────────

def _run_in_thread(equity_strategy: str) -> pd.DataFrame:
    """Esegue l'async scraper in un thread con il suo event loop."""
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    try:
        return loop.run_until_complete(_scrape_async(equity_strategy))
    finally:
        loop.close()


def fetch_etfs(equity_strategy: str = "") -> pd.DataFrame:
    """
    Recupera ETF azionari da JustETF (XMIL) con paginazione completa.
    Filtra opzionalmente per strategia azionaria.
    Restituisce DataFrame con colonne: ISIN, Nome del Fondo.
    """
    if not PLAYWRIGHT_AVAILABLE:
        raise ImportError(
            "Playwright non installato.\n"
            "Esegui: pip install playwright && python -m playwright install chromium"
        )
    with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
        future = pool.submit(_run_in_thread, equity_strategy)
        return future.result(timeout=600)  # max 10 minuti
