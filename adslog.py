import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
from datetime import datetime, timedelta
from io import BytesIO
import uuid

# ==========================================
# CONFIGURAÇÃO DA PÁGINA
# ==========================================
st.set_page_config(
    page_title="AdsLog v3.2 - Mercado Ads & Shopee Ads",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ==========================================
# ESTADOS INICIAIS (TEMA & PÁGINA ATUAL)
# ==========================================
if "tema_escuro" not in st.session_state:
    st.session_state.tema_escuro = False
if "pagina_atual" not in st.session_state:
    st.session_state.pagina_atual = "Registrar Alteração"

def aplicar_tema(escuro: bool):
    if escuro:
        bg_app = "#0F172A"
        bg_card = "#1E293B"
        bg_sidebar = "#0B1120"
        border_color = "#334155"
        text_primary = "#F8FAFC"
        text_secondary = "#CBD5E1"
        input_bg = "#0F172A"
        input_border = "#475569"
        sidebar_text = "#F8FAFC"
    else:
        bg_app = "#F4F6F9"
        bg_card = "#FFFFFF"
        bg_sidebar = "#2b2f36"
        border_color = "#E2E8F0"
        text_primary = "#0F172A"
        text_secondary = "#475569"
        input_bg = "#FFFFFF"
        input_border = "#CBD5E1"
        sidebar_text = "#FFFFFF"

    st.markdown(f"""
    <style>
        .stApp, [data-testid="stAppViewContainer"], [data-testid="stHeader"] {{
            background-color: {bg_app} !important;
            color: {text_primary} !important;
        }}
        h1, h2, h3, h4, h5, h6, p, span, label, li, div {{
            color: {text_primary};
        }}
        .stCaption, [data-testid="stCaptionContainer"] * {{
            color: {text_secondary} !important;
        }}
        [data-testid="stSidebar"] {{
            background-color: {bg_sidebar} !important;
            border-right: 1px solid {border_color};
        }}
        [data-testid="stSidebar"] * {{
            color: {sidebar_text} !important;
        }}
        [data-testid="stSidebar"] input,
        [data-testid="stSidebar"] select {{
            color: #0F172A !important;
        }}
        [data-testid="stSidebar"] [data-baseweb="select"] > div {{
            background-color: rgba(255, 255, 255, 0.12) !important;
            border-color: rgba(255, 255, 255, 0.28) !important;
        }}
        [data-testid="stSidebar"] [data-baseweb="select"] * {{
            color: #FFFFFF !important;
        }}
        .kpi-card {{
            background-color: {bg_card};
            padding: 18px 20px;
            border-radius: 10px;
            border: 1px solid {border_color};
            box-shadow: 0 1px 3px rgba(0,0,0,0.06);
        }}
        .kpi-title {{
            font-size: 13px;
            color: {text_secondary} !important;
            font-weight: 500;
            margin-bottom: 6px;
        }}
        .kpi-value {{
            font-size: 24px;
            font-weight: 700;
            color: {text_primary} !important;
        }}
        .kpi-sub {{
            font-size: 12px;
            color: {text_secondary} !important;
            margin-top: 4px;
        }}
        div[data-testid="stVerticalBlockBorderWrapper"] {{
            background-color: {bg_card} !important;
            border-radius: 10px;
            border: 1px solid {border_color} !important;
            padding: 4px;
        }}
        .stTextInput input, .stTextArea textarea, .stDateInput input, .stNumberInput input {{
            background-color: {input_bg} !important;
            color: {text_primary} !important;
            border: 1px solid {input_border} !important;
        }}
        [data-baseweb="select"] > div {{
            background-color: {input_bg} !important;
            color: {text_primary} !important;
            border-color: {input_border} !important;
        }}
        [data-testid="stMetricValue"] * {{
            color: {text_primary} !important;
        }}
        [data-testid="stMetricLabel"] * {{
            color: {text_secondary} !important;
        }}
    </style>
    """, unsafe_allow_html=True)

# ==========================================
# CONSTANTES & REGRAS DE NEGÓCIO
# ==========================================
CANAIS = ["Mercado Ads", "Shopee Ads"]

MENU_OPCOES = [
    "Registrar Alteração",
    "Anúncios da Campanha",
    "Histórico / Log de Mudanças",
    "Análise Antes x Depois",
    "Win Rate / Padrões",
    "Importar Métricas (CSV)",
]

TIPOS_CAMPANHA = [
    "Nova campanha",
    "Orçamento",
    "Meta de ROAS",
    "Pausa / Ativação",
]

TIPOS_ANUNCIO = [
    "Novo anúncio",
    "Preço de Venda",
    "Criativo / Foto de Capa",
    "Título / SEO",
    "Estoque / Reposição",
    "Atualização de Métricas",
    "Pausa / Ativação",
]

FATORES_EXTERNOS_OPCOES = [
    "Cupom / Liquidação",
    "Ruptura de estoque",
    "Alteração de preço",
    "Mudança de foto de capa",
    "Data dupla (11.11 / 12.12)",
]

CHANGELOG_COLS = [
    "id", "data_hora", "canal", "nivel", "campanha", "anuncio_id_sku",
    "tipo_alteracao", "valor_antes", "valor_depois", "meta_roas", "acos_calc_pct",
    "preco_venda", "margem_pct", "fatores_externos", "data_revisao",
    "hipotese", "status_decisao", "observacao_avaliacao"
]

ANUNCIOS_COLS = [
    "id", "canal", "campanha", "anuncio_id_sku", "titulo_anuncio",
    "preco_venda", "margem_pct", "meta_roas", "roas_atual", "acos_atual_pct",
    "gasto", "receita", "pedidos", "status_anuncio", "diagnostico", "observacao"
]

METRICAS_COLS = [
    "data", "canal", "campanha", "gasto", "receita", "pedidos",
    "impressoes", "cliques", "receita_organica"
]

def calc_acos(roas: float) -> float:
    return round(100.0 / roas, 2) if roas and roas > 0 else 0.0

def gerar_diagnostico_anuncio(roas_atual: float, meta_roas: float) -> str:
    if meta_roas <= 0 or roas_atual <= 0:
        return "⚪ Sem dados suficientes"
    ratio = roas_atual / meta_roas
    if ratio >= 1.3:
        return "🟢 Escalar / Testar aumento de preço"
    elif ratio >= 0.9:
        return "🟡 Manter / Observar"
    elif ratio >= 0.7:
        return "🟠 Revisar Criativo / Título / CTR"
    else:
        return "🔴 Rever Preço ou Pausar (drenando verba)"

def gerar_excel(df: pd.DataFrame, nome_aba: str = "Dados") -> bytes:
    output = BytesIO()
    df_exp = df.drop(columns=["dt"], errors="ignore").copy()
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        df_exp.to_excel(writer, index=False, sheet_name=nome_aba[:31])
    return output.getvalue()

# ==========================================
# CONEXÃO GOOGLE SHEETS
# ==========================================
def get_gsheet_client():
    try:
        import gspread
        from google.oauth2.service_account import Credentials
        if "gcp_service_account" not in st.secrets or "sheet_id" not in st.secrets:
            return None, None
        scopes = [
            "https://www.googleapis.com/auth/spreadsheets",
            "https://www.googleapis.com/auth/drive",
        ]
        creds = Credentials.from_service_account_info(
            dict(st.secrets["gcp_service_account"]), scopes=scopes
        )
        gc = gspread.authorize(creds)
        return gc, st.secrets["sheet_id"]
    except Exception:
        return None, None

def carregar_dados_exemplo():
    hoje = datetime.now()
    log_data = [
        {
            "id": "1",
            "data_hora": (hoje - timedelta(days=2)).strftime("%Y-%m-%d %H:%M"),
            "canal": "Mercado Ads",
            "nivel": "Campanha",
            "campanha": "Product Ads - Linha Beleza",
            "anuncio_id_sku": "Todos",
            "tipo_alteracao": "Meta de ROAS",
            "valor_antes": "8.0x",
            "valor_depois": "10.0x",
            "meta_roas": 10.0,
            "acos_calc_pct": calc_acos(10.0),
            "preco_venda": 0.0,
            "margem_pct": 0.0,
            "fatores_externos": "",
            "data_revisao": (hoje + timedelta(days=8)).strftime("%Y-%m-%d"),
            "hipotese": "Aumentar eficiência da campanha mantendo margem",
            "status_decisao": "Em Avaliação",
            "observacao_avaliacao": ""
        },
        {
            "id": "2",
            "data_hora": (hoje - timedelta(days=5)).strftime("%Y-%m-%d %H:%M"),
            "canal": "Mercado Ads",
            "nivel": "Anúncio",
            "campanha": "Product Ads - Linha Beleza",
            "anuncio_id_sku": "MLB-123456",
            "tipo_alteracao": "Preço de Venda",
            "valor_antes": "R$ 49,90",
            "valor_depois": "R$ 54,90",
            "meta_roas": 10.0,
            "acos_calc_pct": calc_acos(10.0),
            "preco_venda": 54.90,
            "margem_pct": 34.0,
            "fatores_externos": "Alteração de preço",
            "data_revisao": (hoje + timedelta(days=5)).strftime("%Y-%m-%d"),
            "hipotese": "Testar teto de preço aproveitando ROAS 20x",
            "status_decisao": "Em Avaliação",
            "observacao_avaliacao": ""
        },
        {
            "id": "3",
            "data_hora": (hoje - timedelta(days=9)).strftime("%Y-%m-%d %H:%M"),
            "canal": "Shopee Ads",
            "nivel": "Campanha",
            "campanha": "Descoberta - Kits",
            "tipo_alteracao": "Orçamento",
            "anuncio_id_sku": "Todos",
            "valor_antes": "R$ 120,00",
            "valor_depois": "R$ 200,00",
            "meta_roas": 8.0,
            "acos_calc_pct": calc_acos(8.0),
            "preco_venda": 0.0,
            "margem_pct": 0.0,
            "fatores_externos": "",
            "data_revisao": (hoje - timedelta(days=2)).strftime("%Y-%m-%d"),
            "hipotese": "Escalar volume de pedidos",
            "status_decisao": "Manter",
            "observacao_avaliacao": "Volume subiu mantendo ROAS acima da meta"
        },
    ]

    anuncios_data = [
        {
            "id": "A1",
            "canal": "Mercado Ads",
            "campanha": "Product Ads - Linha Beleza",
            "anuncio_id_sku": "MLB-123456",
            "titulo_anuncio": "Kit Manicure Profissional",
            "preco_venda": 54.90,
            "margem_pct": 34.0,
            "meta_roas": 10.0,
            "roas_atual": 20.0,
            "acos_atual_pct": calc_acos(20.0),
            "gasto": 150.0,
            "receita": 3000.0,
            "pedidos": 55,
            "status_anuncio": "Ativo",
            "diagnostico": gerar_diagnostico_anuncio(20.0, 10.0),
            "observacao": "Campeão — testando subida de preço"
        },
        {
            "id": "A2",
            "canal": "Mercado Ads",
            "campanha": "Product Ads - Linha Beleza",
            "anuncio_id_sku": "MLB-654321",
            "titulo_anuncio": "Lixa Elétrica Portátil",
            "preco_venda": 89.90,
            "margem_pct": 28.0,
            "meta_roas": 10.0,
            "roas_atual": 10.2,
            "acos_atual_pct": calc_acos(10.2),
            "gasto": 210.0,
            "receita": 2142.0,
            "pedidos": 24,
            "status_anuncio": "Ativo",
            "diagnostico": gerar_diagnostico_anuncio(10.2, 10.0),
            "observacao": "Estável na meta"
        },
        {
            "id": "A3",
            "canal": "Mercado Ads",
            "campanha": "Product Ads - Linha Beleza",
            "anuncio_id_sku": "MLB-789012",
            "titulo_anuncio": "Kit Pincéis Nail Art",
            "preco_venda": 39.90,
            "margem_pct": 30.0,
            "meta_roas": 10.0,
            "roas_atual": 5.0,
            "acos_atual_pct": calc_acos(5.0),
            "gasto": 180.0,
            "receita": 900.0,
            "pedidos": 22,
            "status_anuncio": "Ativo",
            "diagnostico": gerar_diagnostico_anuncio(5.0, 10.0),
            "observacao": "Avaliar se preço passou do teto ou trocar capa"
        },
        {
            "id": "A4",
            "canal": "Shopee Ads",
            "campanha": "Descoberta - Kits",
            "anuncio_id_sku": "SHP-KIT-01",
            "titulo_anuncio": "Kit Alongamento Unhas Gel",
            "preco_venda": 69.90,
            "margem_pct": 35.0,
            "meta_roas": 8.0,
            "roas_atual": 11.5,
            "acos_atual_pct": calc_acos(11.5),
            "gasto": 200.0,
            "receita": 2300.0,
            "pedidos": 33,
            "status_anuncio": "Ativo",
            "diagnostico": gerar_diagnostico_anuncio(11.5, 8.0),
            "observacao": "Bom candidato para subir preço"
        },
    ]

    data_alt = (hoje - timedelta(days=9)).date()
    metricas = []
    for i in range(-14, 7):
        d = data_alt + timedelta(days=i)
        gasto, receita, pedidos = (120, 960, 14) if i < 0 else (200, 1780, 26)
        metricas.append({
            "data": d.strftime("%Y-%m-%d"),
            "canal": "Shopee Ads",
            "campanha": "Descoberta - Kits",
            "gasto": float(gasto),
            "receita": float(receita),
            "pedidos": int(pedidos),
            "impressoes": 15000 if i < 0 else 24000,
            "cliques": 320 if i < 0 else 530,
            "receita_organica": 450.0,
        })

    return pd.DataFrame(log_data), pd.DataFrame(anuncios_data), pd.DataFrame(metricas)

def ensure_cols(df: pd.DataFrame, cols: list) -> pd.DataFrame:
    for c in cols:
        if c not in df.columns:
            df[c] = ""
    return df

def load_data():
    gc, sheet_id = get_gsheet_client()
    if gc and sheet_id:
        try:
            sh = gc.open_by_key(sheet_id)
            ws_log = sh.worksheet("change_log")
            ws_anu = sh.worksheet("anuncios_campanha")
            ws_met = sh.worksheet("metricas_diarias")
            df_log = pd.DataFrame(ws_log.get_all_records())
            df_anu = pd.DataFrame(ws_anu.get_all_records())
            df_met = pd.DataFrame(ws_met.get_all_records())
            df_log = ensure_cols(df_log, CHANGELOG_COLS) if not df_log.empty else pd.DataFrame(columns=CHANGELOG_COLS)
            df_anu = ensure_cols(df_anu, ANUNCIOS_COLS) if not df_anu.empty else pd.DataFrame(columns=ANUNCIOS_COLS)
            df_met = ensure_cols(df_met, METRICAS_COLS) if not df_met.empty else pd.DataFrame(columns=METRICAS_COLS)
            return df_log, df_anu, df_met, True
        except Exception as e:
            st.sidebar.warning(f"Erro ao ler Sheets: {e}")

    if "demo_log" not in st.session_state:
        st.session_state.demo_log, st.session_state.demo_anu, st.session_state.demo_met = carregar_dados_exemplo()
    return (
        st.session_state.demo_log.copy(),
        st.session_state.demo_anu.copy(),
        st.session_state.demo_met.copy(),
        False,
    )

def save_row(tab_name: str, row: dict, cols: list, session_key: str, conectado: bool):
    if conectado:
        gc, sheet_id = get_gsheet_client()
        sh = gc.open_by_key(sheet_id)
        ws = sh.worksheet(tab_name)
        ws.append_row([row.get(c, "") for c in cols])
    else:
        st.session_state[session_key] = pd.concat(
            [pd.DataFrame([row]), st.session_state[session_key]], ignore_index=True
        )

def upsert_anuncio_com_historico(row_a: dict, df_anu_atual: pd.DataFrame, conectado: bool):
    """Atualiza o anúncio em anuncios_campanha sem duplicar E grava o snapshot no change_log."""
    hoje_str = datetime.now().strftime("%Y-%m-%d %H:%M")
    dias_padrao = 10 if row_a["canal"] == "Mercado Ads" else 7
    data_rev_str = (datetime.now().date() + timedelta(days=dias_padrao)).strftime("%Y-%m-%d")

    existente = df_anu_atual[
        (df_anu_atual["canal"].astype(str) == str(row_a["canal"])) &
        (df_anu_atual["campanha"].astype(str) == str(row_a["campanha"])) &
        (df_anu_atual["anuncio_id_sku"].astype(str).str.strip().str.lower() == str(row_a["anuncio_id_sku"]).strip().lower())
    ] if not df_anu_atual.empty else pd.DataFrame()

    if not existente.empty:
        ant = existente.iloc[0]
        row_a["id"] = str(ant["id"])
        delta_ped = int(row_a["pedidos"]) - int(float(ant.get("pedidos", 0) or 0))
        sinal = "+" if delta_ped >= 0 else ""

        log_hist = {
            "id": str(uuid.uuid4())[:8],
            "data_hora": hoje_str,
            "canal": row_a["canal"],
            "nivel": "Anúncio",
            "campanha": row_a["campanha"],
            "anuncio_id_sku": row_a["anuncio_id_sku"],
            "tipo_alteracao": "Atualização de Métricas",
            "valor_antes": f"{int(float(ant.get('pedidos', 0) or 0))} ped. | ROAS {float(ant.get('roas_atual', 0) or 0):.1f}x | R$ {float(ant.get('preco_venda', 0) or 0):.2f}",
            "valor_depois": f"{int(row_a['pedidos'])} ped. ({sinal}{delta_ped}) | ROAS {row_a['roas_atual']:.1f}x | R$ {row_a['preco_venda']:.2f}",
            "meta_roas": float(row_a["meta_roas"]),
            "acos_calc_pct": float(row_a["acos_atual_pct"]),
            "preco_venda": float(row_a["preco_venda"]),
            "margem_pct": float(row_a["margem_pct"]),
            "fatores_externos": "",
            "data_revisao": data_rev_str,
            "hipotese": row_a["observacao"] or "Atualização de anúncio (histórico preservado automaticamente)",
            "status_decisao": "Em Avaliação",
            "observacao_avaliacao": f"Variação de pedidos: {sinal}{delta_ped} (Meta ROAS: {float(ant.get('meta_roas', 0) or 0):.1f}x → {row_a['meta_roas']:.1f}x)"
        }
        save_row("change_log", log_hist, CHANGELOG_COLS, "demo_log", conectado)

        if conectado:
            gc, sheet_id = get_gsheet_client()
            sh = gc.open_by_key(sheet_id)
            ws = sh.worksheet("anuncios_campanha")
            df_sheet = pd.DataFrame(ws.get_all_records())
            idx = df_sheet.index[df_sheet["id"].astype(str) == str(row_a["id"])].tolist()
            if idx:
                sheet_row = idx[0] + 2
                ws.update(f"A{sheet_row}", [[row_a.get(c, "") for c in ANUNCIOS_COLS]])
        else:
            mask = st.session_state.demo_anu["id"].astype(str) == str(row_a["id"])
            for c in ANUNCIOS_COLS:
                st.session_state.demo_anu.loc[mask, c] = row_a.get(c, "")
        return "atualizado"
    else:
        save_row("anuncios_campanha", row_a, ANUNCIOS_COLS, "demo_anu", conectado)
        log_novo = {
            "id": str(uuid.uuid4())[:8],
            "data_hora": hoje_str,
            "canal": row_a["canal"],
            "nivel": "Anúncio",
            "campanha": row_a["campanha"],
            "anuncio_id_sku": row_a["anuncio_id_sku"],
            "tipo_alteracao": "Novo anúncio",
            "valor_antes": "Inicial",
            "valor_depois": f"{int(row_a['pedidos'])} ped. | ROAS {row_a['roas_atual']:.1f}x | R$ {row_a['preco_venda']:.2f}",
            "meta_roas": float(row_a["meta_roas"]),
            "acos_calc_pct": float(row_a["acos_atual_pct"]),
            "preco_venda": float(row_a["preco_venda"]),
            "margem_pct": float(row_a["margem_pct"]),
            "fatores_externos": "",
            "data_revisao": data_rev_str,
            "hipotese": row_a["observacao"] or "Cadastro inicial do anúncio na campanha",
            "status_decisao": "Em Avaliação",
            "observacao_avaliacao": ""
        }
        save_row("change_log", log_novo, CHANGELOG_COLS, "demo_log", conectado)
        return "criado"

def update_change_status(row_id: str, novo_status: str, obs: str, conectado: bool):
    if conectado:
        gc, sheet_id = get_gsheet_client()
        sh = gc.open_by_key(sheet_id)
        ws = sh.worksheet("change_log")
        df = pd.DataFrame(ws.get_all_records())
        idx = df.index[df["id"].astype(str) == str(row_id)].tolist()
        if idx:
            sheet_row = idx[0] + 2
            ws.update_cell(sheet_row, CHANGELOG_COLS.index("status_decisao") + 1, novo_status)
            ws.update_cell(sheet_row, CHANGELOG_COLS.index("observacao_avaliacao") + 1, obs)
    else:
        mask = st.session_state.demo_log["id"].astype(str) == str(row_id)
        st.session_state.demo_log.loc[mask, "status_decisao"] = novo_status
        st.session_state.demo_log.loc[mask, "observacao_avaliacao"] = obs

# ==========================================
# SIDEBAR
# ==========================================
with st.sidebar:
    st.markdown("### 📈 AdsLog `v3.2`")
    st.caption("Mercado Ads & Shopee Ads")

    janela_dias = st.selectbox(
        "Janela de Análise",
        [7, 14, 30],
        format_func=lambda x: f"{x} dias Antes vs {x} dias Depois",
    )

    st.divider()

    idx_menu = (
        MENU_OPCOES.index(st.session_state.pagina_atual)
        if st.session_state.pagina_atual in MENU_OPCOES
        else 0
    )
    menu_selecionado = st.radio("Navegação", MENU_OPCOES, index=idx_menu)
    if st.session_state.pagina_atual != "Conexão Google Sheets" or menu_selecionado != MENU_OPCOES[idx_menu]:
        st.session_state.pagina_atual = menu_selecionado

    st.divider()

    canal_ativo = st.radio("Canal de Análise", CANAIS)

    st.divider()

    df_log, df_anu, df_met, sheets_conectado = load_data()
    if sheets_conectado:
        st.markdown(
            "<div style='font-size:13px; line-height:1.8;'>"
            "🟢 <strong>Modo Produção</strong><br>"
            "<span style='opacity:0.85; font-size:12px;'>Planilha conectada</span>"
            "</div>",
            unsafe_allow_html=True,
        )
    else:
        st.markdown(
            "<div style='font-size:13px; line-height:1.8;'>"
            "🔴 <strong>Modo Demo</strong><br>"
            "<span style='opacity:0.85; font-size:12px;'>Produção desconectada</span>"
            "</div>",
            unsafe_allow_html=True,
        )

aplicar_tema(st.session_state.tema_escuro)

# Prepara dados
if not df_log.empty:
    df_log["dt"] = pd.to_datetime(df_log["data_hora"], errors="coerce")
    df_log = df_log.sort_values("dt", ascending=False)
if not df_anu.empty:
    for col in ["preco_venda", "margem_pct", "meta_roas", "roas_atual", "acos_atual_pct", "gasto", "receita", "pedidos"]:
        df_anu[col] = pd.to_numeric(df_anu[col], errors="coerce").fillna(0)
if not df_met.empty:
    df_met["dt"] = pd.to_datetime(df_met["data"], errors="coerce")
    for col in ["gasto", "receita", "pedidos", "impressoes", "cliques", "receita_organica"]:
        df_met[col] = pd.to_numeric(df_met[col], errors="coerce").fillna(0)

df_log_f = df_log[df_log["canal"] == canal_ativo].copy() if not df_log.empty else df_log.copy()
df_anu_f = df_anu[df_anu["canal"] == canal_ativo].copy() if not df_anu.empty else df_anu.copy()
df_met_f = df_met[df_met["canal"] == canal_ativo].copy() if not df_met.empty else df_met.copy()

campanhas_unicas_canal = sorted(
    set(
        (df_log_f["campanha"].dropna().astype(str).tolist() if not df_log_f.empty else []) +
        (df_anu_f["campanha"].dropna().astype(str).tolist() if not df_anu_f.empty else [])
    )
)

# ==========================================
# CABEÇALHO SUPERIOR
# ==========================================
titulos_pagina = {
    "Registrar Alteração": ("Controle de Alterações de Campanhas", f"Análise independente — **{canal_ativo}**"),
    "Anúncios da Campanha": ("Anúncios dentro da Campanha", f"Diagnóstico de ROAS, ACOS e Preço — **{canal_ativo}**"),
    "Histórico / Log de Mudanças": ("Histórico / Log de Mudanças", f"Registro completo — **{canal_ativo}**"),
    "Análise Antes x Depois": ("Análise Comparativa: Antes x Depois", f"Impacto das alterações — **{canal_ativo}**"),
    "Win Rate / Padrões": ("Win Rate / O que mais funciona", f"Taxa de acerto por tipo de alteração — **{canal_ativo}**"),
    "Importar Métricas (CSV)": ("Importar Métricas Diárias", "Leitura automática de CSV (Mercado Livre / Shopee)"),
    "Conexão Google Sheets": ("Configuração do Google Sheets", "Conecte sua planilha para ativar o Modo Produção"),
}
titulo_atual, subtitulo_atual = titulos_pagina.get(st.session_state.pagina_atual, ("AdsLog", ""))

col_head_esq, col_head_tema, col_head_sheets = st.columns([3.4, 1.0, 1.2], vertical_alignment="center")
with col_head_esq:
    st.title(titulo_atual)
    st.caption(subtitulo_atual)
with col_head_tema:
    novo_tema = st.toggle("🌙 Modo Escuro", value=st.session_state.tema_escuro)
    if novo_tema != st.session_state.tema_escuro:
        st.session_state.tema_escuro = novo_tema
        st.rerun()
with col_head_sheets:
    if st.button("⚙️ Google Sheets", use_container_width=True):
        st.session_state.pagina_atual = "Conexão Google Sheets"
        st.rerun()

st.divider()

# ==========================================
# FUNÇÕES AUXILIARES
# ==========================================
def calcular_antes_depois(df_metricas, campanha, data_alteracao, dias=7, margem_pct=30.0):
    if df_metricas.empty:
        return None
    sub = df_metricas[df_metricas["campanha"] == campanha].copy()
    if sub.empty:
        return None
    data_ref = pd.to_datetime(data_alteracao).normalize()
    antes = sub[(sub["dt"] >= data_ref - pd.Timedelta(days=dias)) & (sub["dt"] < data_ref)]
    depois = sub[(sub["dt"] >= data_ref) & (sub["dt"] < data_ref + pd.Timedelta(days=dias))]

    def agg(d):
        g = d["gasto"].sum()
        r = d["receita"].sum()
        org = d["receita_organica"].sum() if "receita_organica" in d.columns else 0.0
        p = int(d["pedidos"].sum())
        imp = d["impressoes"].sum()
        cli = d["cliques"].sum()
        roas = (r / g) if g > 0 else 0.0
        acos = (g / r * 100) if r > 0 else 0.0
        tacos = (g / (r + org) * 100) if (r + org) > 0 else 0.0
        ctr = (cli / imp * 100) if imp > 0 else 0.0
        cpc = (g / cli) if cli > 0 else 0.0
        lucro = (r * (margem_pct / 100.0)) - g
        return {
            "gasto": g, "receita": r, "pedidos": p, "roas": roas,
            "acos": acos, "tacos": tacos, "ctr": ctr, "cpc": cpc, "lucro": lucro
        }

    return {"antes": agg(antes), "depois": agg(depois), "serie": sub.sort_values("dt")}

def plot_impacto(serie_df, data_alteracao, titulo_alt="", escuro=False):
    data_ref = pd.to_datetime(data_alteracao)
    bg = "#1E293B" if escuro else "#FFFFFF"
    grid = "#334155" if escuro else "#F1F5F9"
    font_color = "#F8FAFC" if escuro else "#0F172A"
    line_color = "#60A5FA" if escuro else "#2b2f36"

    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=serie_df["dt"], y=serie_df["receita"],
        mode="lines+markers",
        name="Receita (R$)",
        line=dict(color=line_color, width=2.5),
        marker=dict(size=6)
    ))
    fig.add_vline(x=data_ref, line_dash="dash", line_color="#94A3B8")
    fig.add_annotation(
        x=data_ref,
        y=serie_df["receita"].max() * 1.05 if not serie_df.empty else 0,
        text=f"{data_ref.strftime('%d/%m')} - Alteração<br>{titulo_alt}",
        showarrow=False,
        bgcolor=bg,
        bordercolor=grid,
        borderwidth=1,
        font=dict(size=10, color=font_color),
    )
    fig.update_layout(
        height=240,
        margin=dict(l=10, r=10, t=30, b=10),
        plot_bgcolor=bg,
        paper_bgcolor=bg,
        font=dict(color=font_color),
        yaxis=dict(gridcolor=grid, title="Receita (R$)"),
        xaxis=dict(gridcolor=grid),
        showlegend=False,
    )
    return fig

pagina = st.session_state.pagina_atual
is_dark = st.session_state.tema_escuro
hoje_date = datetime.now().date()

# ==========================================
# PÁGINA 1: REGISTRAR ALTERAÇÃO (100% DINÂMICO)
# ==========================================
if pagina == "Registrar Alteração":
    if not df_log_f.empty:
        em_av = df_log_f[df_log_f["status_decisao"] == "Em Avaliação"].copy()
        if not em_av.empty:
            em_av["dias_desde"] = (pd.Timestamp(hoje_date) - em_av["dt"].dt.normalize()).dt.days
            recentes = em_av[em_av["dias_desde"] < 5]
            pendentes_rev = em_av[pd.to_datetime(em_av["data_revisao"], errors="coerce").dt.date <= hoje_date]
            if not pendentes_rev.empty:
                st.warning(f"⏰ **Revisões pendentes hoje ({len(pendentes_rev)}):** " + ", ".join(pendentes_rev["campanha"].unique().tolist()[:3]))
            if not recentes.empty:
                st.info(f"⏳ **Trava de ansiedade ({len(recentes)} em maturação < 5 dias):** evite mexer novamente em " + ", ".join(recentes["campanha"].unique().tolist()[:3]))

    total_mod = len(df_log_f)
    total_anu = len(df_anu_f)
    n_alerta = len(df_anu_f[df_anu_f["diagnostico"].astype(str).str.contains("🔴")]) if not df_anu_f.empty else 0
    n_escalar = len(df_anu_f[df_anu_f["diagnostico"].astype(str).str.contains("🟢")]) if not df_anu_f.empty else 0

    k1, k2, k3, k4 = st.columns(4)
    k1.markdown(f"""<div class="kpi-card"><div class="kpi-title">Alterações ({canal_ativo})</div>
        <div class="kpi-value">{total_mod}</div><div class="kpi-sub">Campanhas e anúncios</div></div>""", unsafe_allow_html=True)
    k2.markdown(f"""<div class="kpi-card"><div class="kpi-title">Anúncios Monitorados</div>
        <div class="kpi-value">{total_anu}</div><div class="kpi-sub">Dentro das campanhas</div></div>""", unsafe_allow_html=True)
    k3.markdown(f"""<div class="kpi-card"><div class="kpi-title">🟢 Prontos p/ Escalar / Preço</div>
        <div class="kpi-value">{n_escalar}</div><div class="kpi-sub">ROAS ≥ 1.3x da meta</div></div>""", unsafe_allow_html=True)
    k4.markdown(f"""<div class="kpi-card"><div class="kpi-title">🔴 Em Alerta</div>
        <div class="kpi-value">{n_alerta}</div><div class="kpi-sub">Abaixo de 0.7x da meta</div></div>""", unsafe_allow_html=True)

    st.write("")
    col_form, col_destaque = st.columns([1.05, 1.25], gap="medium")

    with col_form:
        with st.container(border=True):
            st.subheader(f"📝 Nova Alteração — {canal_ativo}")

            # Seletores fora do form para atualizar os campos imediatamente
            nivel = st.radio("O que você alterou?", ["Campanha", "Anúncio"], horizontal=True)
            if nivel == "Campanha":
                tipo_alt = st.selectbox("Tipo de Alteração", TIPOS_CAMPANHA, key="tipo_camp_dyn")
            else:
                tipo_alt = st.selectbox("Tipo de Alteração", TIPOS_ANUNCIO, key="tipo_anu_dyn")

            with st.form("form_nova_alteracao", clear_on_submit=True):
                val_antes = ""
                val_depois = ""
                meta_roas_in = 0.0
                preco_in = 0.0
                margem_in = 0.0
                anuncio_sku = "Todos"
                acos_info_txt = ""

                # ======================================
                # ESCOPO: CAMPANHA
                # ======================================
                if nivel == "Campanha":
                    if tipo_alt == "Nova campanha":
                        campanha_input = st.text_input(
                            "Nome da Nova Campanha",
                            placeholder="Ex.: Product Ads - Linha Beleza" if canal_ativo == "Mercado Ads" else "Ex.: Descoberta - Kits"
                        )
                        c_o, c_r = st.columns(2)
                        orc_ini = c_o.number_input("Orçamento Diário Inicial (R$)", min_value=0.0, value=50.0, step=10.0)
                        meta_roas_in = c_r.number_input("Meta de ROAS Inicial (x)", min_value=0.0, max_value=200.0, value=10.0, step=0.5)
                        val_antes = "Nova"
                        val_depois = f"R$ {orc_ini:,.2f}/dia"
                        acos_previsto = calc_acos(meta_roas_in)
                        acos_info_txt = f"🎯 **ACOS equivalente automático:** `{acos_previsto:.2f}%` (100 ÷ ROAS {meta_roas_in:.1f}x)"
                    else:
                        opcoes_camp_reg = campanhas_unicas_canal + ["+ Digitar nova campanha"]
                        camp_esc = st.selectbox("Selecione a Campanha", opcoes_camp_reg)
                        if camp_esc == "+ Digitar nova campanha":
                            campanha_input = st.text_input("Nome da Nova Campanha")
                        else:
                            campanha_input = camp_esc

                        if tipo_alt == "Orçamento":
                            c_a, c_b = st.columns(2)
                            orc_ant = c_a.number_input("Orçamento Diário Anterior (R$)", min_value=0.0, value=100.0, step=10.0)
                            orc_novo = c_b.number_input("Novo Orçamento Diário (R$)", min_value=0.0, value=150.0, step=10.0)
                            meta_roas_in = st.number_input("Meta de ROAS Atual (x)", min_value=0.0, max_value=200.0, value=10.0, step=0.5)
                            val_antes = f"R$ {orc_ant:,.2f}/dia"
                            val_depois = f"R$ {orc_novo:,.2f}/dia"
                            acos_previsto = calc_acos(meta_roas_in)
                            acos_info_txt = f"🎯 **ACOS equivalente atual:** `{acos_previsto:.2f}%` (100 ÷ ROAS {meta_roas_in:.1f}x)"

                        elif tipo_alt == "Meta de ROAS":
                            c_a, c_b = st.columns(2)
                            roas_ant = c_a.number_input("Meta de ROAS Anterior (x)", min_value=0.0, max_value=200.0, value=8.0, step=0.5)
                            roas_novo = c_b.number_input("Nova Meta de ROAS (x)", min_value=0.0, max_value=200.0, value=10.0, step=0.5)
                            meta_roas_in = roas_novo
                            acos_ant = calc_acos(roas_ant)
                            acos_previsto = calc_acos(roas_novo)
                            val_antes = f"{roas_ant:.1f}x"
                            val_depois = f"{roas_novo:.1f}x"
                            acos_info_txt = f"🎯 **ACOS automático:** `{acos_ant:.2f}%` → `{acos_previsto:.2f}%`"

                        elif tipo_alt == "Pausa / Ativação":
                            acao_pausa = st.radio("Ação", ["Pausar campanha", "Ativar campanha"], horizontal=True)
                            val_antes = "Ativa" if acao_pausa == "Pausar campanha" else "Pausada"
                            val_depois = "Pausada" if acao_pausa == "Pausar campanha" else "Ativa"
                            acos_previsto = 0.0

                # ======================================
                # ESCOPO: ANÚNCIO (ESPELHO ML / SHOPEE)
                # ======================================
                else:
                    opcoes_camp_reg = campanhas_unicas_canal + ["+ Digitar nova campanha"]
                    camp_esc_reg = st.selectbox("Campanha", opcoes_camp_reg)
                    if camp_esc_reg == "+ Digitar nova campanha":
                        campanha_input = st.text_input("Nome da Nova Campanha")
                    else:
                        campanha_input = camp_esc_reg

                    # Tenta listar anúncios já vinculados à campanha escolhida
                    skus_camp = []
                    if not df_anu_f.empty and camp_esc_reg in df_anu_f["campanha"].values:
                        skus_camp = sorted(df_anu_f[df_anu_f["campanha"] == camp_esc_reg]["anuncio_id_sku"].dropna().unique().tolist())

                    if tipo_alt == "Novo anúncio" or not skus_camp:
                        anuncio_sku = st.text_input("ID do Anúncio / SKU", placeholder="Ex.: MLB-123456 ou SHP-KIT-01")
                    else:
                        sku_esc = st.selectbox("Anúncio / SKU", skus_camp + ["+ Digitar novo SKU"])
                        anuncio_sku = st.text_input("Novo ID do Anúncio / SKU") if sku_esc == "+ Digitar novo SKU" else sku_esc

                    if tipo_alt == "Novo anúncio":
                        c_p, c_m, c_r = st.columns(3)
                        preco_in = c_p.number_input("Preço Inicial (R$)", min_value=0.0, value=49.90, step=1.0)
                        margem_in = c_m.number_input("Margem Bruta (%)", min_value=0.0, max_value=100.0, value=30.0, step=1.0)
                        meta_roas_in = c_r.number_input("Meta de ROAS (x)", min_value=0.0, max_value=200.0, value=10.0, step=0.5)
                        val_antes = "Novo"
                        val_depois = f"R$ {preco_in:,.2f}"
                        acos_previsto = calc_acos(meta_roas_in)
                        acos_info_txt = f"🎯 **ACOS equivalente automático:** `{acos_previsto:.2f}%`"

                    elif tipo_alt == "Preço de Venda":
                        c_a, c_b = st.columns(2)
                        p_ant = c_a.number_input("Preço Anterior (R$)", min_value=0.0, value=49.90, step=1.0)
                        p_novo = c_b.number_input("Novo Preço (R$)", min_value=0.0, value=54.90, step=1.0)
                        c_m, c_r = st.columns(2)
                        margem_in = c_m.number_input("Margem Bruta (%)", min_value=0.0, max_value=100.0, value=30.0, step=1.0)
                        meta_roas_in = c_r.number_input("Meta de ROAS (x)", min_value=0.0, max_value=200.0, value=10.0, step=0.5)
                        preco_in = p_novo
                        val_antes = f"R$ {p_ant:,.2f}"
                        val_depois = f"R$ {p_novo:,.2f}"
                        acos_previsto = calc_acos(meta_roas_in)
                        acos_info_txt = f"🎯 **ACOS equivalente automático:** `{acos_previsto:.2f}%`"

                    elif tipo_alt == "Criativo / Foto de Capa":
                        val_antes = st.text_input("Criativo / Capa Anterior", placeholder="Ex.: Foto fundo branco simples")
                        val_depois = st.text_input("Novo Criativo / Capa", placeholder="Ex.: Foto ambientada com selo de kit")
                        meta_roas_in = st.number_input("Meta de ROAS (x)", min_value=0.0, max_value=200.0, value=10.0, step=0.5)
                        acos_previsto = calc_acos(meta_roas_in)
                        acos_info_txt = f"🎯 **ACOS equivalente automático:** `{acos_previsto:.2f}%`"

                    elif tipo_alt == "Título / SEO":
                        val_antes = st.text_input("Título Anterior", placeholder="Ex.: Kit Manicure 5 peças")
                        val_depois = st.text_input("Novo Título", placeholder="Ex.: Kit Manicure Profissional Unhas Gel 5 peças")
                        meta_roas_in = st.number_input("Meta de ROAS (x)", min_value=0.0, max_value=200.0, value=10.0, step=0.5)
                        acos_previsto = calc_acos(meta_roas_in)
                        acos_info_txt = f"🎯 **ACOS equivalente automático:** `{acos_previsto:.2f}%`"

                    elif tipo_alt == "Estoque / Reposição":
                        c_a, c_b = st.columns(2)
                        e_ant = c_a.number_input("Estoque Anterior (un.)", min_value=0, value=0, step=1)
                        e_novo = c_b.number_input("Novo Estoque (un.)", min_value=0, value=50, step=1)
                        val_antes = f"{e_ant} un."
                        val_depois = f"{e_novo} un."
                        acos_previsto = 0.0

                    elif tipo_alt == "Atualização de Métricas":
                        c_a, c_b = st.columns(2)
                        val_antes = c_a.text_input("Resumo Anterior", placeholder="Ex.: 8 ped. | ROAS 15x")
                        val_depois = c_b.text_input("Novo Resumo", placeholder="Ex.: 28 ped. | ROAS 6x")
                        meta_roas_in = st.number_input("Meta de ROAS (x)", min_value=0.0, max_value=200.0, value=10.0, step=0.5)
                        acos_previsto = calc_acos(meta_roas_in)
                        acos_info_txt = f"🎯 **ACOS equivalente automático:** `{acos_previsto:.2f}%`"

                    elif tipo_alt == "Pausa / Ativação":
                        acao_pausa = st.radio("Ação", ["Pausar anúncio", "Ativar anúncio"], horizontal=True)
                        val_antes = "Ativo" if acao_pausa == "Pausar anúncio" else "Pausado"
                        val_depois = "Pausado" if acao_pausa == "Pausar anúncio" else "Ativo"
                        acos_previsto = 0.0

                if acos_info_txt:
                    st.caption(acos_info_txt)

                fatores = st.multiselect("Fatores Externos (Contexto)", FATORES_EXTERNOS_OPCOES)
                hipotese = st.text_area("Hipótese / Motivo", placeholder="Descreva o motivo da alteração (ou da pausa/ativação)")

                c_d1, c_d2 = st.columns(2)
                data_alt_manual = c_d1.date_input("Data da Alteração", value=hoje_date)
                dias_padrao = 10 if canal_ativo == "Mercado Ads" else 7
                data_rev = c_d2.date_input("Data de Revisão", value=hoje_date + timedelta(days=dias_padrao))

                submitted = st.form_submit_button("💾 Salvar Alteração", use_container_width=True, type="primary")
                if submitted:
                    if not str(campanha_input).strip():
                        st.error("Informe o nome da campanha.")
                    else:
                        novo_registro = {
                            "id": str(uuid.uuid4())[:8],
                            "data_hora": datetime.combine(data_alt_manual, datetime.now().time()).strftime("%Y-%m-%d %H:%M"),
                            "canal": canal_ativo,
                            "nivel": nivel,
                            "campanha": str(campanha_input).strip(),
                            "anuncio_id_sku": str(anuncio_sku).strip() if nivel == "Anúncio" else "Todos",
                            "tipo_alteracao": tipo_alt,
                            "valor_antes": str(val_antes).strip(),
                            "valor_depois": str(val_depois).strip(),
                            "meta_roas": float(meta_roas_in),
                            "acos_calc_pct": float(acos_previsto),
                            "preco_venda": float(preco_in),
                            "margem_pct": float(margem_in),
                            "fatores_externos": ", ".join(fatores),
                            "data_revisao": data_rev.strftime("%Y-%m-%d"),
                            "hipotese": hipotese.strip(),
                            "status_decisao": "Em Avaliação",
                            "observacao_avaliacao": ""
                        }
                        save_row("change_log", novo_registro, CHANGELOG_COLS, "demo_log", sheets_conectado)
                        st.success("✅ Alteração salva com sucesso!")
                        st.rerun()

    with col_destaque:
        with st.container(border=True):
            st.subheader(f"🚦 Resumo de Anúncios — {canal_ativo}")
            if not df_anu_f.empty:
                st.caption("ACOS calculado automaticamente (`100 ÷ ROAS`) e diagnóstico comparando com a **Meta de ROAS**.")
                st.dataframe(
                    df_anu_f[[
                        "campanha", "anuncio_id_sku", "preco_venda",
                        "meta_roas", "roas_atual", "acos_atual_pct", "diagnostico"
                    ]],
                    use_container_width=True,
                    hide_index=True,
                    column_config={
                        "campanha": "Campanha",
                        "anuncio_id_sku": "Anúncio / SKU",
                        "preco_venda": st.column_config.NumberColumn("Preço (R$)", format="R$ %.2f"),
                        "meta_roas": st.column_config.NumberColumn("Meta ROAS", format="%.1fx"),
                        "roas_atual": st.column_config.NumberColumn("ROAS Atual", format="%.1fx"),
                        "acos_atual_pct": st.column_config.NumberColumn("ACOS Auto (%)", format="%.1f%%"),
                        "diagnostico": "Dica / Status",
                    }
                )
                if st.button("Gerenciar / Adicionar Anúncios →"):
                    st.session_state.pagina_atual = "Anúncios da Campanha"
                    st.rerun()
            else:
                st.info("Cadastre seus anúncios na aba **Anúncios da Campanha** para ver o semáforo automático.")

    st.write("")
    with st.container(border=True):
        c_tit, c_exp = st.columns([3.5, 1.2], vertical_alignment="center")
        c_tit.subheader(f"🗂️ Histórico Recente — {canal_ativo}")
        if not df_log_f.empty:
            c_exp.download_button(
                label="📥 Exportar para Excel",
                data=gerar_excel(df_log_f, nome_aba=canal_ativo.replace(" ", "_")),
                file_name=f"adslog_{canal_ativo.lower().replace(' ', '_')}_{hoje_date}.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                use_container_width=True,
            )
            exibir = df_log_f[[
                "data_hora", "nivel", "campanha", "anuncio_id_sku", "tipo_alteracao",
                "valor_antes", "valor_depois", "meta_roas", "acos_calc_pct", "status_decisao"
            ]].head(15)
            st.dataframe(
                exibir,
                use_container_width=True,
                hide_index=True,
                column_config={
                    "data_hora": "Data/Hora",
                    "nivel": "Nível",
                    "campanha": "Campanha",
                    "anuncio_id_sku": "Anúncio/SKU",
                    "tipo_alteracao": "Tipo",
                    "valor_antes": "Antes",
                    "valor_depois": "Depois",
                    "meta_roas": st.column_config.NumberColumn("Meta ROAS", format="%.1fx"),
                    "acos_calc_pct": st.column_config.NumberColumn("ACOS Auto", format="%.1f%%"),
                    "status_decisao": "Status",
                }
            )
        else:
            st.caption("Nenhuma alteração registrada ainda para este canal.")

# ==========================================
# PÁGINA 2: ANÚNCIOS DA CAMPANHA
# ==========================================
elif pagina == "Anúncios da Campanha":
    c_form_a, c_list_a = st.columns([1.0, 1.4], gap="medium")

    with c_form_a:
        with st.container(border=True):
            st.subheader("➕ Adicionar / Atualizar Anúncio")
            st.caption("Se o SKU já existir na campanha, ele atualiza a foto atual e **salva automaticamente a variação no histórico**.")

            opcoes_camp = campanhas_unicas_canal + ["+ Digitar nova campanha"]
            camp_sel_form = st.selectbox("Selecione a Campanha", opcoes_camp, key="camp_sel_anuncio")
            if camp_sel_form == "+ Digitar nova campanha":
                camp_a = st.text_input("Nome da Nova Campanha", placeholder="Ex.: Product Ads - Linha Beleza")
            else:
                camp_a = camp_sel_form

            with st.form("form_anuncio", clear_on_submit=True):
                sku_a = st.text_input("ID do Anúncio / SKU", placeholder="Ex.: MLB-123456")
                titulo_a = st.text_input("Título curto", placeholder="Ex.: Kit Manicure Profissional")
                p1, p2 = st.columns(2)
                preco_a = p1.number_input("Preço de Venda (R$)", min_value=0.0, value=49.90, step=1.0)
                margem_a = p2.number_input("Margem Bruta (%)", min_value=0.0, max_value=100.0, value=30.0, step=1.0)
                r1, r2 = st.columns(2)
                meta_a = r1.number_input("Meta de ROAS (x)", min_value=0.0, value=10.0, step=0.5)
                roas_a = r2.number_input("ROAS Atual (x)", min_value=0.0, value=10.0, step=0.5)
                g1, g2, g3 = st.columns(3)
                gasto_a = g1.number_input("Gasto (R$)", min_value=0.0, value=0.0, step=10.0)
                receita_a = g2.number_input("Receita (R$)", min_value=0.0, value=0.0, step=50.0)
                pedidos_a = g3.number_input("Pedidos", min_value=0, value=0, step=1)
                status_a = st.selectbox("Status do Anúncio", ["Ativo", "Pausado", "Em Observação"])
                obs_a = st.text_input("Observação", placeholder="Ex.: Subir preço após fechar semana")

                if st.form_submit_button("💾 Salvar / Atualizar Anúncio", use_container_width=True, type="primary"):
                    if not str(camp_a).strip() or not sku_a.strip():
                        st.error("Informe Campanha e ID/SKU.")
                    else:
                        acos_a = calc_acos(roas_a)
                        diag_a = gerar_diagnostico_anuncio(roas_a, meta_a)
                        row_a = {
                            "id": str(uuid.uuid4())[:8],
                            "canal": canal_ativo,
                            "campanha": str(camp_a).strip(),
                            "anuncio_id_sku": sku_a.strip(),
                            "titulo_anuncio": titulo_a.strip(),
                            "preco_venda": float(preco_a),
                            "margem_pct": float(margem_a),
                            "meta_roas": float(meta_a),
                            "roas_atual": float(roas_a),
                            "acos_atual_pct": float(acos_a),
                            "gasto": float(gasto_a),
                            "receita": float(receita_a),
                            "pedidos": int(pedidos_a),
                            "status_anuncio": status_a,
                            "diagnostico": diag_a,
                            "observacao": obs_a.strip(),
                        }
                        acao = upsert_anuncio_com_historico(row_a, df_anu, sheets_conectado)
                        if acao == "atualizado":
                            st.success(f"Anúncio atualizado **com histórico salvo no log**! ACOS: **{acos_a:.1f}%** | {diag_a}")
                        else:
                            st.success(f"Novo anúncio cadastrado e registrado no log! ACOS: **{acos_a:.1f}%** | {diag_a}")
                        st.rerun()

    with c_list_a:
        with st.container(border=True):
            h1, h2 = st.columns([2.5, 1.2], vertical_alignment="center")
            h1.subheader(f"📋 Anúncios — {canal_ativo}")
            if not df_anu_f.empty:
                h2.download_button(
                    label="📥 Exportar Excel",
                    data=gerar_excel(df_anu_f, nome_aba="Anuncios"),
                    file_name=f"anuncios_{canal_ativo.lower().replace(' ', '_')}_{hoje_date}.xlsx",
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    use_container_width=True,
                )
                camps = ["Todas"] + sorted(df_anu_f["campanha"].unique().tolist())
                camp_sel = st.selectbox("Filtrar por Campanha", camps)
                df_a_view = df_anu_f if camp_sel == "Todas" else df_anu_f[df_anu_f["campanha"] == camp_sel]

                g_tot = df_a_view["gasto"].sum()
                r_tot = df_a_view["receita"].sum()
                roas_med = (r_tot / g_tot) if g_tot > 0 else 0.0
                acos_med = calc_acos(roas_med)
                mk1, mk2, mk3, mk4 = st.columns(4)
                mk1.metric("Gasto Total", f"R$ {g_tot:,.0f}")
                mk2.metric("Receita Total", f"R$ {r_tot:,.0f}")
                mk3.metric("ROAS Real", f"{roas_med:.1f}x")
                mk4.metric("ACOS Real", f"{acos_med:.1f}%")

                st.dataframe(
                    df_a_view[[
                        "anuncio_id_sku", "titulo_anuncio", "preco_venda", "meta_roas",
                        "roas_atual", "acos_atual_pct", "gasto", "receita", "pedidos", "diagnostico"
                    ]],
                    use_container_width=True,
                    hide_index=True,
                    column_config={
                        "anuncio_id_sku": "SKU/ID",
                        "titulo_anuncio": "Anúncio",
                        "preco_venda": st.column_config.NumberColumn("Preço", format="R$ %.2f"),
                        "meta_roas": st.column_config.NumberColumn("Meta", format="%.1fx"),
                        "roas_atual": st.column_config.NumberColumn("ROAS", format="%.1fx"),
                        "acos_atual_pct": st.column_config.NumberColumn("ACOS Auto", format="%.1f%%"),
                        "gasto": st.column_config.NumberColumn("Gasto", format="R$ %.0f"),
                        "receita": st.column_config.NumberColumn("Receita", format="R$ %.0f"),
                        "diagnostico": "Diagnóstico / Dica",
                    }
                )
            else:
                st.info("Nenhum anúncio cadastrado ainda para este canal.")

# ==========================================
# PÁGINA 3: HISTÓRICO & ATUALIZAÇÃO DE STATUS
# ==========================================
elif pagina == "Histórico / Log de Mudanças":
    c_b1, c_b2, c_b3 = st.columns([2.2, 1.2, 1.0], vertical_alignment="bottom")
    busca = c_b1.text_input("Buscar por campanha, SKU, tipo ou hipótese", "")
    filtro_status = c_b2.selectbox("Filtrar por Status", ["Todos", "Em Avaliação", "Manter", "Reverter", "Ajustar"])

    df_view = df_log_f.copy()
    if filtro_status != "Todos" and not df_view.empty:
        df_view = df_view[df_view["status_decisao"] == filtro_status]
    if busca and not df_view.empty:
        mask = (
            df_view["campanha"].astype(str).str.contains(busca, case=False) |
            df_view["anuncio_id_sku"].astype(str).str.contains(busca, case=False) |
            df_view["tipo_alteracao"].astype(str).str.contains(busca, case=False) |
            df_view["hipotese"].astype(str).str.contains(busca, case=False)
        )
        df_view = df_view[mask]

    if not df_view.empty:
        c_b3.download_button(
            label="📥 Exportar Excel",
            data=gerar_excel(df_view, nome_aba="Historico"),
            file_name=f"historico_{canal_ativo.lower().replace(' ', '_')}_{hoje_date}.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            use_container_width=True,
        )

    st.dataframe(df_view[CHANGELOG_COLS], use_container_width=True, hide_index=True)

    st.divider()
    st.subheader("Atualizar Decisão de uma Alteração")
    if not df_view.empty:
        opcoes = {f"[{r['data_hora'][:10]}] [{r['nivel']}] {r['campanha']} - {r['tipo_alteracao']}": r["id"] for _, r in df_view.iterrows()}
        escolha = st.selectbox("Selecione a alteração", list(opcoes.keys()))
        c1, c2 = st.columns([1, 2])
        novo_st = c1.selectbox("Decisão", ["Em Avaliação", "Manter", "Reverter", "Ajustar"])
        nova_obs = c2.text_input("Conclusão / Observação", placeholder="Ex.: Preço aceito pelo mercado, manter")
        if st.button("Atualizar Status"):
            update_change_status(opcoes[escolha], novo_st, nova_obs, sheets_conectado)
            st.success("Status atualizado!")
            st.rerun()

# ==========================================
# PÁGINA 4: ANÁLISE ANTES X DEPOIS
# ==========================================
elif pagina == "Análise Antes x Depois":
    if df_log_f.empty or df_met_f.empty:
        st.info(f"Você precisa de alterações registradas e métricas diárias de **{canal_ativo}** para comparar.")
    else:
        opcoes = {f"[{r['data_hora'][:10]}] {r['campanha']} ({r['tipo_alteracao']}: {r['valor_antes']} → {r['valor_depois']})": r for _, r in df_log_f.iterrows()}
        sel = st.selectbox("Escolha a alteração para analisar", list(opcoes.keys()))
        row = opcoes[sel]
        margem_val = float(row["margem_pct"]) if str(row.get("margem_pct", "")).replace(".", "", 1).isdigit() and float(row.get("margem_pct", 0) or 0) > 0 else 30.0
        res = calcular_antes_depois(df_met_f, row["campanha"], row["data_hora"], janela_dias, margem_val)
        if not res:
            st.warning("Não há métricas diárias cadastradas para essa campanha.")
        else:
            a, d = res["antes"], res["depois"]
            pct = lambda x, y: ((y - x) / x * 100) if x > 0 else 0.0
            c1, c2, c3, c4 = st.columns(4)
            c1.metric(f"Gasto ({janela_dias}d)", f"R$ {d['gasto']:,.2f}", f"{pct(a['gasto'], d['gasto']):+.1f}%")
            c2.metric(f"Receita ({janela_dias}d)", f"R$ {d['receita']:,.2f}", f"{pct(a['receita'], d['receita']):+.1f}%")
            c3.metric("ROAS", f"{d['roas']:.2f}x", f"{pct(a['roas'], d['roas']):+.1f}%")
            c4.metric("ACOS Auto", f"{d['acos']:.1f}%", f"{d['acos'] - a['acos']:+.1f} p.p.", delta_color="inverse")
            st.plotly_chart(plot_impacto(res["serie"], row["data_hora"], row["tipo_alteracao"], escuro=is_dark), use_container_width=True)

# ==========================================
# PÁGINA 5: WIN RATE / PADRÕES
# ==========================================
elif pagina == "Win Rate / Padrões":
    concluidos = df_log_f[df_log_f["status_decisao"].isin(["Manter", "Reverter", "Ajustar"])].copy() if not df_log_f.empty else pd.DataFrame()
    if concluidos.empty:
        st.info(f"Conclua a avaliação de algumas alterações em **{canal_ativo}** (Manter/Reverter/Ajustar) para ver o ranking.")
    else:
        resumo = concluidos.groupby("tipo_alteracao").agg(
            total=("id", "count"),
            manter=("status_decisao", lambda s: (s == "Manter").sum()),
            reverter=("status_decisao", lambda s: (s == "Reverter").sum()),
            ajustar=("status_decisao", lambda s: (s == "Ajustar").sum()),
        ).reset_index()
        resumo["win_rate_pct"] = (resumo["manter"] / resumo["total"] * 100).round(1)
        resumo = resumo.sort_values("win_rate_pct", ascending=False)

        fig = px.bar(
            resumo, x="tipo_alteracao", y="win_rate_pct",
            text="win_rate_pct", title=f"Taxa de Acerto (% Manter) — {canal_ativo}",
            color_discrete_sequence=["#60A5FA" if is_dark else "#2b2f36"],
        )
        bg = "#1E293B" if is_dark else "#FFFFFF"
        fc = "#F8FAFC" if is_dark else "#0F172A"
        fig.update_layout(plot_bgcolor=bg, paper_bgcolor=bg, font=dict(color=fc), yaxis_title="% Manter", xaxis_title="")
        fig.update_traces(texttemplate="%{text}%", textposition="outside")
        st.plotly_chart(fig, use_container_width=True)
        st.dataframe(resumo, use_container_width=True, hide_index=True)

# ==========================================
# PÁGINA 6: IMPORTAR MÉTRICAS (CSV)
# ==========================================
elif pagina == "Importar Métricas (CSV)":
    st.write("Suba o CSV exportado do **Mercado Livre** ou **Shopee** (ou no formato padrão).")
    up = st.file_uploader("Escolha o arquivo CSV", type=["csv"])

    def limpar_numero(serie):
        return pd.to_numeric(
            serie.astype(str)
            .str.replace("R$", "", regex=False)
            .str.replace(".", "", regex=False)
            .str.replace(",", ".", regex=False)
            .str.strip(),
            errors="coerce"
        ).fillna(0.0)

    if up is not None:
        df_raw = pd.read_csv(up)
        mapa = {}
        for col in df_raw.columns:
            c = col.lower().strip()
            if c in ["data", "date", "dia"]: mapa[col] = "data"
            elif c in ["campanha", "campaign", "nome da campanha", "campaign name"]: mapa[col] = "campanha"
            elif c in ["gasto", "custo", "spend", "expense", "investimento"]: mapa[col] = "gasto"
            elif c in ["receita", "vendas", "gmv", "sales", "receita gerada"]: mapa[col] = "receita"
            elif c in ["pedidos", "orders", "conversões", "conversoes"]: mapa[col] = "pedidos"
            elif c in ["impressoes", "impressões", "impressions"]: mapa[col] = "impressoes"
            elif c in ["cliques", "clicks"]: mapa[col] = "cliques"
            elif c in ["receita_organica", "venda_organica", "organico"]: mapa[col] = "receita_organica"

        df_norm = df_raw.rename(columns=mapa).copy()
        if "canal" not in df_norm.columns:
            df_norm["canal"] = canal_ativo
        for c in METRICAS_COLS:
            if c not in df_norm.columns:
                df_norm[c] = 0 if c not in ["data", "canal", "campanha"] else ""

        for num_col in ["gasto", "receita", "pedidos", "impressoes", "cliques", "receita_organica"]:
            df_norm[num_col] = limpar_numero(df_norm[num_col])

        st.dataframe(df_norm[METRICAS_COLS].head(5), use_container_width=True)
        if st.button("Enviar para a base", type="primary"):
            if sheets_conectado:
                gc, sheet_id = get_gsheet_client()
                sh = gc.open_by_key(sheet_id)
                ws = sh.worksheet("metricas_diarias")
                ws.append_rows(df_norm[METRICAS_COLS].fillna(0).values.tolist())
            else:
                comb = pd.concat([st.session_state.demo_met, df_norm[METRICAS_COLS]], ignore_index=True)
                st.session_state.demo_met = comb.drop_duplicates(subset=["data", "canal", "campanha"], keep="last")
            st.success("Métricas importadas com sucesso!")
            st.rerun()

# ==========================================
# PÁGINA 7: CONEXÃO GOOGLE SHEETS
# ==========================================
elif pagina == "Conexão Google Sheets":
    st.markdown("""
    1. Crie uma planilha no Google Sheets com **três abas**:
       - **`change_log`**:
         `id, data_hora, canal, nivel, campanha, anuncio_id_sku, tipo_alteracao, valor_antes, valor_depois, meta_roas, acos_calc_pct, preco_venda, margem_pct, fatores_externos, data_revisao, hipotese, status_decisao, observacao_avaliacao`
       - **`anuncios_campanha`**:
         `id, canal, campanha, anuncio_id_sku, titulo_anuncio, preco_venda, margem_pct, meta_roas, roas_atual, acos_atual_pct, gasto, receita, pedidos, status_anuncio, diagnostico, observacao`
       - **`metricas_diarias`**:
         `data, canal, campanha, gasto, receita, pedidos, impressoes, cliques, receita_organica`
    2. Compartilhe a planilha como **Editor** com o e-mail da sua Service Account.
    3. No **Streamlit Cloud** (*Settings → Secrets*), adicione seu `sheet_id` e `[gcp_service_account]`.
    """)
    if st.button("← Voltar para o painel"):
        st.session_state.pagina_atual = "Registrar Alteração"
        st.rerun()
