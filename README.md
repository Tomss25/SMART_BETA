# JustETF Screener – Borsa Italiana (XMIL)

Web app Streamlit per cercare **ETF azionari quotati su Borsa Italiana (XMIL)**, con filtro per strategia azionaria e download in formato **XLSX**.

---

## 🚀 Funzionalità

- 🔍 Filtro per **Strategia Azionaria** (Globale, Europa, USA, Emergenti, ESG, Dividendi, ecc.)
- 📋 Tabella interattiva con **ISIN** e **Nome del Fondo**
- 🔎 Ricerca testuale per nome o ISIN
- 📥 **Download XLSX** con un click
- ⏱️ Aggiornamento dati in tempo reale da JustETF

---

## 🖥️ Avvio locale

### Prerequisiti

- Python 3.10+
- pip

### Installazione

```bash
# 1. Clona il repository
git clone https://github.com/<tuo-username>/scarico-justetf.git
cd scarico-justetf

# 2. Installa le dipendenze
pip install -r requirements.txt

# 3. Installa il browser Chromium (necessario per Playwright)
python -m playwright install chromium

# 4. Avvia l'app
streamlit run app.py
```

L'app si apre automaticamente su **http://localhost:8501**

---

## ☁️ Deploy su Streamlit Cloud

1. **Carica su GitHub** questo progetto (con tutti i file)
2. Vai su [share.streamlit.io](https://share.streamlit.io)
3. Connetti il tuo repository GitHub
4. Imposta:
   - **Main file**: `app.py`
   - **Python version**: 3.10 o superiore
5. Clicca **Deploy**

> ⚠️ Al primo avvio, l'installazione di Chromium può richiedere ~2 minuti

---

## 📁 Struttura file

```
scarico-justetf/
├── app.py              # App Streamlit principale
├── scraper.py          # Logica di scraping (Playwright)
├── requirements.txt    # Dipendenze Python
├── packages.txt        # Dipendenze sistema (Streamlit Cloud)
├── setup_playwright.py # Script installazione browser
├── .streamlit/
│   └── config.toml     # Tema dark e configurazione
└── README.md
```

---

## ⚙️ Come funziona lo scraping

L'app usa **Playwright** (browser headless Chromium) per:
1. Aprire JustETF in background
2. Accettare i cookie
3. Attendere il caricamento della tabella ETF
4. Estrarre **ISIN** e **Nome del Fondo**
5. Gestire la paginazione automaticamente

> 🕒 Il caricamento richiede ~20-40 secondi perché apre un vero browser

---

## ⚖️ Note legali

- I dati provengono da **JustETF** (www.justetf.com)
- L'app è per **uso personale** e didattico
- Rispetta i [Termini di Servizio di JustETF](https://www.justetf.com/it/terms-of-use.html)

---

## 🛠️ Tecnologie usate

| Libreria | Scopo |
|----------|-------|
| `streamlit` | Interfaccia web |
| `playwright` | Scraping browser headless |
| `beautifulsoup4` | Parsing HTML |
| `pandas` | Gestione dati |
| `openpyxl` | Export XLSX |
