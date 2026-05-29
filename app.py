"""
JustETF Screener – Borsa Italiana (XMIL)
App Streamlit per cercare ETF azionari con filtro per strategia
e download in formato XLSX.
"""

import time
from io import BytesIO

import pandas as pd
import streamlit as st

from scraper import EQUITY_STRATEGIES, fetch_etfs

# ─── Setup Playwright per Streamlit Cloud ─────────────────────────────────────
@st.cache_resource
def init_playwright():
    try:
        from setup_playwright import install_playwright_browser
        install_playwright_browser()
    except Exception as e:
        pass

init_playwright()


# ─── Configurazione pagina ────────────────────────────────────────────────────

st.set_page_config(
    page_title="JustETF Screener – Borsa Italiana",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ─── CSS personalizzato ───────────────────────────────────────────────────────

st.markdown(
    """
<style>
/* Font Google */
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');

html, body, [class*="css"] {
    font-family: 'Inter', sans-serif;
}

/* Sfondo principale */
.stApp {
    background: linear-gradient(135deg, #0f0c29 0%, #302b63 50%, #24243e 100%);
    min-height: 100vh;
}

/* Header hero */
.hero-header {
    background: linear-gradient(135deg, #1a1a2e 0%, #16213e 50%, #0f3460 100%);
    border: 1px solid rgba(99, 179, 237, 0.2);
    border-radius: 16px;
    padding: 2rem 2.5rem;
    margin-bottom: 1.5rem;
    box-shadow: 0 8px 32px rgba(0, 0, 0, 0.4),
                inset 0 1px 0 rgba(255, 255, 255, 0.05);
}

.hero-title {
    font-size: 2.4rem;
    font-weight: 700;
    background: linear-gradient(135deg, #63b3ed, #90cdf4, #bee3f8);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    background-clip: text;
    margin: 0;
    line-height: 1.2;
}

.hero-subtitle {
    font-size: 1.05rem;
    color: #a0aec0;
    margin-top: 0.5rem;
    font-weight: 400;
}

.hero-badge {
    display: inline-block;
    background: rgba(99, 179, 237, 0.15);
    border: 1px solid rgba(99, 179, 237, 0.3);
    color: #90cdf4;
    border-radius: 20px;
    padding: 3px 12px;
    font-size: 0.78rem;
    font-weight: 600;
    letter-spacing: 0.05em;
    margin-right: 8px;
    margin-top: 0.8rem;
}

/* Card metrica */
.metric-card {
    background: linear-gradient(135deg, #1a1a2e, #16213e);
    border: 1px solid rgba(99, 179, 237, 0.15);
    border-radius: 12px;
    padding: 1.2rem 1.5rem;
    text-align: center;
    box-shadow: 0 4px 15px rgba(0,0,0,0.3);
}
.metric-value {
    font-size: 2.2rem;
    font-weight: 700;
    color: #90cdf4;
    line-height: 1;
}
.metric-label {
    font-size: 0.8rem;
    color: #718096;
    margin-top: 0.3rem;
    text-transform: uppercase;
    letter-spacing: 0.08em;
}

/* Tabella dati */
.stDataFrame {
    border-radius: 12px !important;
    overflow: hidden !important;
}

/* Info banner */
.info-banner {
    background: linear-gradient(135deg, rgba(49,130,206,0.15), rgba(66,153,225,0.1));
    border: 1px solid rgba(99,179,237,0.25);
    border-radius: 10px;
    padding: 0.9rem 1.2rem;
    margin: 1rem 0;
    color: #bee3f8;
    font-size: 0.88rem;
}

.warning-banner {
    background: linear-gradient(135deg, rgba(237,137,54,0.15), rgba(237,137,54,0.08));
    border: 1px solid rgba(237,137,54,0.3);
    border-radius: 10px;
    padding: 0.9rem 1.2rem;
    margin: 1rem 0;
    color: #fbd38d;
    font-size: 0.88rem;
}

/* Pulsante download */
.stDownloadButton > button {
    background: linear-gradient(135deg, #2b6cb0, #2c5282) !important;
    color: white !important;
    border: none !important;
    border-radius: 10px !important;
    padding: 0.6rem 1.5rem !important;
    font-weight: 600 !important;
    font-size: 0.95rem !important;
    transition: all 0.3s ease !important;
    box-shadow: 0 4px 15px rgba(43,108,176,0.4) !important;
    width: 100% !important;
}
.stDownloadButton > button:hover {
    transform: translateY(-2px) !important;
    box-shadow: 0 6px 20px rgba(43,108,176,0.6) !important;
    background: linear-gradient(135deg, #3182ce, #2b6cb0) !important;
}

/* Pulsante primario */
.stButton > button[kind="primary"] {
    background: linear-gradient(135deg, #1e3a5f, #2d5a87) !important;
    color: #90cdf4 !important;
    border: 1px solid rgba(99,179,237,0.4) !important;
    border-radius: 10px !important;
    font-weight: 600 !important;
    transition: all 0.3s ease !important;
}
.stButton > button[kind="primary"]:hover {
    background: linear-gradient(135deg, #2a4a7f, #3d6a9f) !important;
    border-color: rgba(99,179,237,0.6) !important;
    transform: translateY(-1px) !important;
}

/* Sidebar */
section[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #1a1a2e 0%, #12122a 100%) !important;
    border-right: 1px solid rgba(99,179,237,0.1) !important;
}

/* Divisore */
hr {
    border-color: rgba(99,179,237,0.1) !important;
    margin: 1.5rem 0 !important;
}

/* Spinner */
.stSpinner > div {
    border-top-color: #63b3ed !important;
}

/* Status aggiornamento */
.update-status {
    font-size: 0.78rem;
    color: #718096;
    text-align: center;
    margin-top: 0.5rem;
}
</style>
""",
    unsafe_allow_html=True,
)

# ─── Stato sessione ───────────────────────────────────────────────────────────

if "df_raw" not in st.session_state:
    st.session_state.df_raw = pd.DataFrame()
if "last_strategy" not in st.session_state:
    st.session_state.last_strategy = None
if "last_update" not in st.session_state:
    st.session_state.last_update = None
if "is_loading" not in st.session_state:
    st.session_state.is_loading = False

# ─── HERO HEADER ─────────────────────────────────────────────────────────────

st.markdown(
    """
<div class="hero-header">
  <p class="hero-title">📈 JustETF Screener</p>
  <p class="hero-subtitle">
    Ricerca e scarica ETF azionari quotati su <strong style="color:#90cdf4">Borsa Italiana (XMIL)</strong>
  </p>
  <span class="hero-badge">📊 XMIL</span>
  <span class="hero-badge">🌍 Azionario</span>
  <span class="hero-badge">📥 Export XLSX</span>
</div>
""",
    unsafe_allow_html=True,
)

# ─── SIDEBAR ─────────────────────────────────────────────────────────────────

with st.sidebar:
    st.markdown(
        "<h2 style='color:#90cdf4; font-size:1.2rem; font-weight:700; margin-bottom:1rem;'>"
        "🎛️ Filtri</h2>",
        unsafe_allow_html=True,
    )

    strategy_label = st.selectbox(
        "📊 Strategia Azionaria",
        options=list(EQUITY_STRATEGIES.keys()),
        index=0,
        help="Filtra gli ETF per area geografica o strategia di investimento",
    )
    strategy_value = EQUITY_STRATEGIES[strategy_label]

    st.markdown("---")

    fetch_btn = st.button(
        "🔄 Carica / Aggiorna dati",
        type="primary",
        use_container_width=True,
        help="Recupera i dati aggiornati da JustETF",
    )

    st.markdown("---")

    st.markdown(
        """
<div style='color:#718096; font-size:0.8rem; line-height:1.6;'>
<b style='color:#a0aec0'>ℹ️ Come funziona:</b><br>
L'app apre JustETF in un browser nascosto, estrae i dati della tabella ETF e li visualizza qui.<br><br>
<b style='color:#a0aec0'>⏱️ Tempo atteso:</b><br>
~20–40 secondi per il caricamento
</div>
""",
        unsafe_allow_html=True,
    )

    st.markdown("---")
    st.markdown(
        "<div style='color:#4a5568; font-size:0.72rem; text-align:center;'>"
        "Fonte dati: <a href='https://www.justetf.com' target='_blank' "
        "style='color:#63b3ed;'>JustETF</a><br>"
        "Solo per uso personale"
        "</div>",
        unsafe_allow_html=True,
    )

# ─── LOGICA FETCH ─────────────────────────────────────────────────────────────

if fetch_btn:
    with st.spinner("⏳ Connessione a JustETF in corso... attendere ~30 secondi"):
        t0 = time.time()
        try:
            df = fetch_etfs(strategy_value)
            elapsed = time.time() - t0
            st.session_state.df_raw = df
            st.session_state.last_strategy = strategy_label
            st.session_state.last_update = time.strftime("%d/%m/%Y %H:%M:%S")
            if len(df) == 0:
                st.warning(
                    "⚠️ Nessun ETF trovato per questa strategia. "
                    "Prova con un filtro diverso o con 'Tutti'."
                )
            else:
                st.success(
                    f"✅ Caricati **{len(df):,}** ETF in {elapsed:.1f}s "
                    f"· Strategia: **{strategy_label}**"
                )
        except Exception as e:
            st.error(
                f"❌ Errore durante il caricamento: {e}\n\n"
                "Verifica la connessione internet e riprova."
            )

# ─── CONTENUTO PRINCIPALE ────────────────────────────────────────────────────

df = st.session_state.df_raw

if df.empty:
    # Stato iniziale – nessun dato ancora
    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        st.markdown(
            """
<div style='text-align:center; padding:3rem 2rem;
            background:linear-gradient(135deg,rgba(26,26,46,0.8),rgba(22,33,62,0.8));
            border:1px solid rgba(99,179,237,0.15); border-radius:16px; margin-top:2rem;'>
  <div style='font-size:4rem; margin-bottom:1rem;'>📊</div>
  <h3 style='color:#90cdf4; font-size:1.3rem; margin-bottom:0.5rem;'>
    Nessun dato caricato
  </h3>
  <p style='color:#718096; font-size:0.9rem;'>
    Seleziona una strategia azionaria dalla sidebar<br>
    e clicca <strong style='color:#90cdf4'>🔄 Carica / Aggiorna dati</strong>
  </p>
</div>
""",
            unsafe_allow_html=True,
        )
else:
    # ── Metriche ────────────────────────────────────────────────────────────
    m1, m2, m3, m4 = st.columns(4)
    with m1:
        st.markdown(
            f"<div class='metric-card'><div class='metric-value'>{len(df):,}</div>"
            f"<div class='metric-label'>ETF trovati</div></div>",
            unsafe_allow_html=True,
        )
    with m2:
        st.markdown(
            f"<div class='metric-card'><div class='metric-value'>XMIL</div>"
            f"<div class='metric-label'>Borsa</div></div>",
            unsafe_allow_html=True,
        )
    with m3:
        strat_short = strategy_label[:25]
        st.markdown(
            f"<div class='metric-card'><div class='metric-value' style='font-size:1.1rem'>{strat_short}</div>"
            f"<div class='metric-label'>Strategia</div></div>",
            unsafe_allow_html=True,
        )
    with m4:
        upd = st.session_state.last_update or "–"
        st.markdown(
            f"<div class='metric-card'><div class='metric-value' style='font-size:1rem'>{upd}</div>"
            f"<div class='metric-label'>Ultimo aggiornamento</div></div>",
            unsafe_allow_html=True,
        )

    st.markdown("<br>", unsafe_allow_html=True)

    # ── Filtro testuale ──────────────────────────────────────────────────────
    col_search, col_dl = st.columns([3, 1])

    with col_search:
        search_text = st.text_input(
            "🔍 Cerca per nome o ISIN",
            placeholder="Es: iShares, Vanguard, IE00B...",
            label_visibility="collapsed",
        )

    # Applica filtro testo
    df_filtered = df.copy()
    # Aggiungi colonna strategia
    df_filtered["strategia"] = strategy_label

    if search_text:
        mask = df_filtered["ISIN"].str.contains(search_text, case=False, na=False) | \
               df_filtered["Nome del Fondo"].str.contains(search_text, case=False, na=False) | \
               df_filtered["strategia"].str.contains(search_text, case=False, na=False)
        df_filtered = df_filtered[mask]

    with col_dl:
        # Genera XLSX
        def to_xlsx(dataframe: pd.DataFrame) -> bytes:
            output = BytesIO()
            with pd.ExcelWriter(output, engine="openpyxl") as writer:
                dataframe.to_excel(writer, index=False, sheet_name="ETF XMIL")
                ws = writer.sheets["ETF XMIL"]
                # Formattazione colonne
                ws.column_dimensions["A"].width = 16  # ISIN
                ws.column_dimensions["B"].width = 55  # Nome del Fondo
                ws.column_dimensions["C"].width = 25  # strategia
                # Header bold
                from openpyxl.styles import Font, PatternFill, Alignment
                header_fill = PatternFill("solid", fgColor="1E3A5F")
                for cell in ws[1]:
                    cell.font = Font(bold=True, color="90CAF9")
                    cell.fill = header_fill
                    cell.alignment = Alignment(horizontal="center")
            return output.getvalue()

        xlsx_bytes = to_xlsx(df_filtered)
        filename = f"ETF_XMIL_{strategy_label.replace(' ', '_').replace('/', '-')}_{time.strftime('%Y%m%d')}.xlsx"

        st.download_button(
            label=f"📥 Scarica XLSX ({len(df_filtered):,} ETF)",
            data=xlsx_bytes,
            file_name=filename,
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            use_container_width=True,
        )

    # ── Info banner ──────────────────────────────────────────────────────────
    if search_text and len(df_filtered) < len(df):
        st.markdown(
            f"<div class='info-banner'>🔍 Trovati <strong>{len(df_filtered)}</strong> risultati "
            f"su <strong>{len(df)}</strong> totali per: <em>{search_text}</em></div>",
            unsafe_allow_html=True,
        )

    if len(df) == 0:
        st.markdown(
            "<div class='warning-banner'>⚠️ La tabella è vuota. Il sito JustETF potrebbe aver "
            "cambiato struttura o la strategia selezionata non ha ETF su XMIL. "
            "Prova con 'Tutti'.</div>",
            unsafe_allow_html=True,
        )

    # ── Tabella dati ─────────────────────────────────────────────────────────
    st.markdown("### 📋 Lista ETF")

    df_display = df_filtered.reset_index(drop=True)
    df_display.index = df_display.index + 1  # Parte da 1

    st.dataframe(
        df_display,
        use_container_width=True,
        height=min(600, 60 + len(df_display) * 35),
        column_config={
            "ISIN": st.column_config.TextColumn(
                "ISIN",
                width="small",
                help="Codice identificativo internazionale del fondo",
            ),
            "Nome del Fondo": st.column_config.TextColumn(
                "Nome del Fondo",
                width="large",
                help="Nome completo del fondo ETF",
            ),
            "strategia": st.column_config.TextColumn(
                "strategia",
                width="medium",
                help="La strategia di investimento selezionata per questi ETF",
            ),
        },
    )

    st.markdown(
        f"<div class='update-status'>📅 Dati estratti: {st.session_state.last_update} "
        f"· Fonte: JustETF · Borsa: XMIL</div>",
        unsafe_allow_html=True,
    )
