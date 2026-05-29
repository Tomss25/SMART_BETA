# Script post-deploy per installare Playwright Chromium su Streamlit Cloud
import subprocess
import sys

def install_playwright_browser():
    """Installa il browser Chromium per Playwright."""
    try:
        result = subprocess.run(
            [sys.executable, "-m", "playwright", "install", "chromium"],
            capture_output=True,
            text=True,
            timeout=300,
        )
        if result.returncode == 0:
            print("✅ Playwright Chromium installato con successo")
        else:
            print(f"⚠️ Playwright install output: {result.stderr}")
    except Exception as e:
        print(f"❌ Errore installazione Playwright: {e}")

if __name__ == "__main__":
    install_playwright_browser()
