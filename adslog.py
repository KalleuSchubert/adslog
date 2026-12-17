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
    page_title="AdsLog v2.1 - Mercado Ads & Shopee Ads",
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
        bg_sidebar = "#008B76"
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
            background-color: rgba(255, 255, 255, 0.14) !important;
            border-color: rgba(255, 255, 255, 0.35) !important;
        }}
        [data-testid="stSidebar"] [data-baseweb="select"] * {{
            color: #FFFFFF !important;
        }}
        .kpi-card {{
            background-color: {bg_card};
            padding: 18px 20px;
            border-radius: 10px;
            border: 1px solid {border_color};
            box-shadow: 0 1px 3px rgba(0,0,0,0.08);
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
# CONSTANTES & CONEXÃO GOOGLE SHEETS
# ==========================================
CANAIS = ["Mercado Ads", "Shopee Ads"]

MENU_OPCOES = [
    "Registrar Alteração",
    "Histórico / Log de Mudanças",
    "Análise Antes x Depois",
    "Win Rate / Padrões",
    "Importar Métricas (CSV)",
]

TIPOS_ALTERACAO = [
    "Cadastro Inicial (Marco Zero)",
    "Orçamento",
    "ROAS Alvo",
    "ACOS Alvo",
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
    "id", "data_hora", "canal", "campanha", "tipo_alteracao",
    "valor_antes", "valor_depois", "acos_pct", "margem_pct", "fatores_externos",
    "link_sku", "data_revisao", "hipotese", "status_decisao", "observacao_avaliacao"
]

METRICAS_COLS = [
    "data", "canal", "campanha", "gasto", "receita", "pedidos",
    "impressoes", "cliques", "receita_organica"
]

def gerar_excel(df: pd.DataFrame, nome_aba: str = "Alteracoes") -> bytes:
    """Converte um DataFrame em bytes .xlsx pronto para download."""
    output = BytesIO()
    df_exp = df.drop(columns=["dt"], errors="ignore").copy()
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        df_exp.to_excel(writer, index=False, sheet_name=nome_aba)
    return output.getvalue()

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
            "campanha": "Product Ads - Kit Manicure",
            "tipo_alteracao": "ACOS Alvo",
            "valor_antes": "18%",
            "valor_depois": "15%",
            "acos_pct": 16.4,
            "margem_pct": 32.0,
            "fatores_externos": "Alteração de preço",
            "link_sku": "MLB-123456789",
            "data_revisao": (hoje + timedelta(days=8)).strftime("%Y-%m-%d"),
            "hipotese": "Reduzir ACOS mantendo volume de impressões",
            "status_decisao": "Em Avaliação",
            "observacao_avaliacao": ""
        },
        {
            "id": "2",
            "data_hora": (hoje - timedelta(days=9)).strftime("%Y-%m-%d %H:%M"),
            "canal": "Shopee Ads",
            "campanha": "Descoberta - Kit Camisetas Básicas",
            "tipo_alteracao": "Orçamento",
            "valor_antes": "R$ 120,00",
            "valor_depois": "R$ 200,00",
            "acos_pct": 21.3,
            "margem_pct": 38.0,
            "fatores_externos": "",
            "link_sku": "SHP-KIT-CAM-01",
            "data_revisao": (hoje - timedelta(days=2)).strftime("%Y-%m-%d"),
            "hipotese": "Escalar volume de pedidos aproveitando CTR acima da média",
            "status_decisao": "Manter",
            "observacao_avaliacao": "Volume escalado com ROAS saudável"
        },
        {
            "id": "3",
            "data_hora": (hoje - timedelta(days=12)).strftime("%Y-%m-%d %H:%M"),
            "canal": "Mercado Ads",
            "campanha": "Rentabilidade - Escova Secadora",
            "tipo_alteracao": "Cadastro Inicial (Marco Zero)",
            "valor_antes": "Inicial",
            "valor_depois": "R$ 80,00",
            "acos_pct": 19.0,
            "margem_pct": 28.0,
            "fatores_externos": "Cupom / Liquidação",
            "link_sku": "MLB-987654321",
            "data_revisao": (hoje - timedelta(days=2)).strftime("%Y-%m-%d"),
            "hipotese": "Cadastro inicial da campanha rodando",
            "status_decisao": "Manter",
            "observacao_avaliacao": "Base registrada para futuras alterações"
        },
        {
            "id": "4",
            "data_hora": (hoje - timedelta(days=19)).strftime("%Y-%m-%d %H:%M"),
            "canal": "Shopee Ads",
            "campanha": "Busca - Bermuda Linho",
            "tipo_alteracao": "ROAS Alvo",
            "valor_antes": "4.0x",
            "valor_depois": "5.5x",
            "acos_pct": 24.5,
            "margem_pct": 30.0,
            "fatores_externos": "",
            "link_sku": "SHP-BERM-04",
            "data_revisao": (hoje - timedelta(days=12)).strftime("%Y-%m-%d"),
            "hipotese": "Forçar maior retorno por real investido",
            "status_decisao": "Reverter",
            "observacao_avaliacao": "Volume de pedidos caiu demais"
        },
    ]

    data_alt = (hoje - timedelta(days=9)).date()
    metricas = []
    for i in range(-14, 7):
        d = data_alt + timedelta(days=i)
        if i < 0:
            gasto, receita, pedidos, imp, cli, org = 120, 610 + (i % 3) * 40, 7 + (i % 2), 15000, 320, 400
        else:
            gasto, receita, pedidos, imp, cli, org = 200, 940 + (i % 4) * 55, 12 + (i % 3), 24000, 530, 520
        metricas.append({
            "data": d.strftime("%Y-%m-%d"),
            "canal": "Shopee Ads",
            "campanha": "Descoberta - Kit Camisetas Básicas",
            "gasto": float(gasto),
            "receita": float(receita),
            "pedidos": int(pedidos),
            "impressoes": imp,
            "cliques": cli,
            "receita_organica": float(org),
        })

    return pd.DataFrame(log_data), pd.DataFrame(metricas)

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
            ws_met = sh.worksheet("metricas_diarias")
            df_log = pd.DataFrame(ws_log.get_all_records())
            df_met = pd.DataFrame(ws_met.get_all_records())
            df_log = ensure_cols(df_log, CHANGELOG_COLS) if not df_log.empty else pd.DataFrame(columns=CHANGELOG_COLS)
            df_met = ensure_cols(df_met, METRICAS_COLS) if not df_met.empty else pd.DataFrame(columns=METRICAS_COLS)
            return df_log, df_met, True
        except Exception as e:
            st.sidebar.warning(f"Erro ao ler Sheets: {e}")

    if "demo_log" not in st.session_state:
        st.session_state.demo_log, st.session_state.demo_met = carregar_dados_exemplo()
    return st.session_state.demo_log.copy(), st.session_state.demo_met.copy(), False

def save_new_change(row: dict, conectado: bool):
    if conectado:
        gc, sheet_id = get_gsheet_client()
        sh = gc.open_by_key(sheet_id)
        ws = sh.worksheet("change_log")
        ws.append_row([row.get(c, "") for c in CHANGELOG_COLS])
    else:
        st.session_state.demo_log = pd.concat(
            [pd.DataFrame([row]), st.session_state.demo_log], ignore_index=True
        )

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
    st.markdown("### 📈 AdsLog `v2.1`")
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

    df_log, df_met, sheets_conectado = load_data()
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
if not df_met.empty:
    df_met["dt"] = pd.to_datetime(df_met["data"], errors="coerce")
    for col in ["gasto", "receita", "pedidos", "impressoes", "cliques", "receita_organica"]:
        df_met[col] = pd.to_numeric(df_met[col], errors="coerce").fillna(0)

df_log_f = df_log[df_log["canal"] == canal_ativo].copy() if not df_log.empty else df_log.copy()
df_met_f = df_met[df_met["canal"] == canal_ativo].copy() if not df_met.empty else df_met.copy()

# ==========================================
# CABEÇALHO SUPERIOR (TÍTULO + TEMA + SHEETS)
# ==========================================
titulos_pagina = {
    "Registrar Alteração": ("Controle de Alterações de Campanhas", f"Análise independente — **{canal_ativo}**"),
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
# FUNÇÕES DE CÁLCULO & GRÁFICO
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
    line_color = "#34D399" if escuro else "#008B76"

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
# PÁGINA 1: REGISTRAR ALTERAÇÃO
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
    avaliados = len(df_log_f[df_log_f["status_decisao"].isin(["Manter", "Reverter", "Ajustar"])]) if not df_log_f.empty else 0
    pct_av = int((avaliados / total_mod) * 100) if total_mod > 0 else 0
    n_manter = len(df_log_f[df_log_f["status_decisao"] == "Manter"]) if not df_log_f.empty else 0
    n_rev = len(df_log_f[df_log_f["status_decisao"] == "Reverter"]) if not df_log_f.empty else 0
    n_aju = len(df_log_f[df_log_f["status_decisao"] == "Ajustar"]) if not df_log_f.empty else 0
    n_teste = len(df_log_f[df_log_f["status_decisao"] == "Em Avaliação"]) if not df_log_f.empty else 0

    k1, k2, k3, k4 = st.columns(4)
    k1.markdown(f"""<div class="kpi-card"><div class="kpi-title">Modificações ({canal_ativo})</div>
        <div class="kpi-value">{total_mod}</div><div class="kpi-sub">Total no canal</div></div>""", unsafe_allow_html=True)
    k2.markdown(f"""<div class="kpi-card"><div class="kpi-title">Ajustes Avaliados</div>
        <div class="kpi-value">{avaliados} / {total_mod} ({pct_av}%)</div><div class="kpi-sub">{n_teste} em avaliação</div></div>""", unsafe_allow_html=True)
    k3.markdown(f"""<div class="kpi-card"><div class="kpi-title">Janela Atual</div>
        <div class="kpi-value">{janela_dias}d vs {janela_dias}d</div><div class="kpi-sub">Antes x Depois</div></div>""", unsafe_allow_html=True)
    k4.markdown(f"""<div class="kpi-card"><div class="kpi-title">Decisões Tomadas</div>
        <div class="kpi-value" style="font-size:18px;">{n_manter} Manter | {n_rev} Rev. | {n_aju} Ajustar</div>
        <div class="kpi-sub">Base acumulada</div></div>""", unsafe_allow_html=True)

    st.write("")
    col_form, col_destaque = st.columns([1.05, 1.25], gap="medium")

    with col_form:
        with st.container(border=True):
            st.subheader(f"📝 Nova Alteração — {canal_ativo}")
            with st.form("form_nova_alteracao", clear_on_submit=True):
                campanhas_existentes = sorted(df_log_f["campanha"].dropna().unique().tolist()) if not df_log_f.empty else []
                campanha_input = st.text_input(
                    "Nome da Campanha",
                    placeholder="Ex.: Product Ads - Kit Manicure" if canal_ativo == "Mercado Ads" else "Ex.: Descoberta - Kit Camisetas Básicas"
                )
                if campanhas_existentes:
                    st.caption("Sugestões recentes: " + " • ".join(campanhas_existentes[:3]))

                tipo_alt = st.selectbox("Tipo de Alteração", TIPOS_ALTERACAO)

                c_a, c_b = st.columns(2)
                val_antes = c_a.text_input("Valor Anterior", placeholder="Ex.: Inicial ou R$ 120,00")
                val_depois = c_b.text_input("Novo Valor", placeholder="Ex.: R$ 200,00 ou 5.0x")

                c_ac, c_m, c_l = st.columns([1, 1, 1.5])
                acos_in = c_ac.number_input("ACOS Atual (%)", min_value=0.0, max_value=500.0, value=0.0, step=0.1)
                margem_in = c_m.number_input("Margem Bruta (%)", min_value=0.0, max_value=100.0, value=30.0, step=1.0)
                link_sku = c_l.text_input("Link do Anúncio / SKU", placeholder="Ex.: MLB-123456")

                fatores = st.multiselect("Fatores Externos (Contexto)", FATORES_EXTERNOS_OPCOES)
                hipotese = st.text_area("Hipótese / Motivo", placeholder="Ex.: Cadastro inicial ou escalar volume mantendo ROAS")

                c_d1, c_d2 = st.columns(2)
                data_alt_manual = c_d1.date_input("Data da Alteração", value=hoje_date)
                dias_padrao = 10 if canal_ativo == "Mercado Ads" else 7
                data_rev = c_d2.date_input("Data de Revisão", value=hoje_date + timedelta(days=dias_padrao))

                submitted = st.form_submit_button("💾 Salvar Alteração", use_container_width=True, type="primary")
                if submitted:
                    if not campanha_input.strip():
                        st.error("Informe o nome da campanha.")
                    else:
                        novo_registro = {
                            "id": str(uuid.uuid4())[:8],
                            "data_hora": datetime.combine(data_alt_manual, datetime.now().time()).strftime("%Y-%m-%d %H:%M"),
                            "canal": canal_ativo,
                            "campanha": campanha_input.strip(),
                            "tipo_alteracao": tipo_alt,
                            "valor_antes": val_antes.strip(),
                            "valor_depois": val_depois.strip(),
                            "acos_pct": float(acos_in),
                            "margem_pct": float(margem_in),
                            "fatores_externos": ", ".join(fatores),
                            "link_sku": link_sku.strip(),
                            "data_revisao": data_rev.strftime("%Y-%m-%d"),
                            "hipotese": hipotese.strip(),
                            "status_decisao": "Em Avaliação",
                            "observacao_avaliacao": ""
                        }
                        save_new_change(novo_registro, sheets_conectado)
                        st.success("✅ Alteração salva com sucesso!")
                        st.rerun()

    with col_destaque:
        with st.container(border=True):
            st.subheader(f"📈 Destaque de Impacto ({janela_dias} Dias Antes vs Depois)")
            camps_com_metricas = df_met_f["campanha"].unique().tolist() if not df_met_f.empty else []
            candidatos = df_log_f[df_log_f["campanha"].isin(camps_com_metricas)] if camps_com_metricas else pd.DataFrame()
            if not candidatos.empty:
                row_dest = candidatos.iloc[0]
                margem_val = float(row_dest["margem_pct"]) if str(row_dest.get("margem_pct", "")).replace(".", "", 1).isdigit() else 30.0
                res = calcular_antes_depois(df_met_f, row_dest["campanha"], row_dest["data_hora"], janela_dias, margem_val)
                if res:
                    st.caption(f"**{row_dest['campanha']}** — Alterado em {row_dest['data_hora'][:10]}")
                    a, d = res["antes"], res["depois"]
                    pct = lambda x, y: ((y - x) / x * 100) if x > 0 else 0.0

                    m1, m2, m3 = st.columns(3)
                    m1.metric("Gasto", f"R$ {d['gasto']:,.0f}", f"{pct(a['gasto'], d['gasto']):+.1f}%")
                    m2.metric("Receita", f"R$ {d['receita']:,.0f}", f"{pct(a['receita'], d['receita']):+.1f}%")
                    m3.metric("Lucro Est.", f"R$ {d['lucro']:,.0f}", f"{pct(a['lucro'], d['lucro']):+.1f}%")

                    s1, s2, s3 = st.columns(3)
                    if canal_ativo == "Mercado Ads":
                        s1.metric("ACOS", f"{d['acos']:.1f}%", f"{d['acos'] - a['acos']:+.1f} p.p.", delta_color="inverse")
                        s2.metric("TACOS", f"{d['tacos']:.1f}%", f"{d['tacos'] - a['tacos']:+.1f} p.p.", delta_color="inverse")
                        s3.metric("Pedidos", f"{d['pedidos']}", f"{pct(a['pedidos'], d['pedidos']):+.1f}%")
                    else:
                        s1.metric("ROAS", f"{d['roas']:.2f}x", f"{pct(a['roas'], d['roas']):+.1f}%")
                        s2.metric("CTR", f"{d['ctr']:.2f}%", f"{d['ctr'] - a['ctr']:+.2f} p.p.")
                        s3.metric("CPC", f"R$ {d['cpc']:.2f}", f"{pct(a['cpc'], d['cpc']):+.1f}%", delta_color="inverse")

                    st.plotly_chart(
                        plot_impacto(
                            res["serie"],
                            row_dest["data_hora"],
                            f"{row_dest['tipo_alteracao']}: {row_dest['valor_antes']} → {row_dest['valor_depois']}",
                            escuro=is_dark
                        ),
                        use_container_width=True
                    )
                    if row_dest.get("fatores_externos"):
                        st.caption(f"🏷️ **Fatores externos:** {row_dest['fatores_externos']}")
                    st.info(f"**Avaliação atual:** {row_dest['status_decisao']} {('— ' + row_dest['observacao_avaliacao']) if row_dest['observacao_avaliacao'] else ''}")
            else:
                st.info(f"Importe métricas diárias de **{canal_ativo}** na aba **Importar Métricas (CSV)** para ver o comparativo antes x depois.")

    st.write("")
    with st.container(border=True):
        c_tit, c_exp = st.columns([3.5, 1.2], vertical_alignment="center")
        c_tit.subheader(f"🗂️ Histórico Recente — {canal_ativo}")
        if not df_log_f.empty:
            excel_bytes = gerar_excel(df_log_f, nome_aba=canal_ativo.replace(" ", "_"))
            c_exp.download_button(
                label="📥 Exportar para Excel",
                data=excel_bytes,
                file_name=f"adslog_{canal_ativo.lower().replace(' ', '_')}_{hoje_date}.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                use_container_width=True,
            )
            exibir = df_log_f[[
                "data_hora", "campanha", "tipo_alteracao", "valor_antes",
                "valor_depois", "acos_pct", "fatores_externos", "data_revisao", "status_decisao"
            ]].head(15)
            st.dataframe(
                exibir,
                use_container_width=True,
                hide_index=True,
                column_config={
                    "data_hora": "Data/Hora",
                    "campanha": "Campanha",
                    "tipo_alteracao": "Tipo",
                    "valor_antes": "Antes",
                    "valor_depois": "Depois",
                    "acos_pct": st.column_config.NumberColumn("ACOS (%)", format="%.1f%%"),
                    "fatores_externos": "Fatores",
                    "data_revisao": "Revisão",
                    "status_decisao": "Status",
                }
            )
        else:
            st.caption("Nenhuma alteração registrada ainda para este canal.")

# ==========================================
# PÁGINA 2: HISTÓRICO & ATUALIZAÇÃO DE STATUS
# ==========================================
elif pagina == "Histórico / Log de Mudanças":
    c_b1, c_b2, c_b3 = st.columns([2.2, 1.2, 1.0], vertical_alignment="bottom")
    busca = c_b1.text_input("Buscar por campanha, tipo, SKU ou hipótese", "")
    filtro_status = c_b2.selectbox("Filtrar por Status", ["Todos", "Em Avaliação", "Manter", "Reverter", "Ajustar"])

    df_view = df_log_f.copy()
    if filtro_status != "Todos" and not df_view.empty:
        df_view = df_view[df_view["status_decisao"] == filtro_status]
    if busca and not df_view.empty:
        mask = (
            df_view["campanha"].astype(str).str.contains(busca, case=False) |
            df_view["tipo_alteracao"].astype(str).str.contains(busca, case=False) |
            df_view["link_sku"].astype(str).str.contains(busca, case=False) |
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
        opcoes = {f"[{r['data_hora'][:10]}] {r['campanha']} ({r['tipo_alteracao']})": r["id"] for _, r in df_view.iterrows()}
        escolha = st.selectbox("Selecione a alteração", list(opcoes.keys()))
        c1, c2 = st.columns([1, 2])
        novo_st = c1.selectbox("Decisão", ["Em Avaliação", "Manter", "Reverter", "Ajustar"])
        nova_obs = c2.text_input("Conclusão / Observação", placeholder="Ex.: ROAS manteve acima da meta por 7 dias")
        if st.button("Atualizar Status"):
            update_change_status(opcoes[escolha], novo_st, nova_obs, sheets_conectado)
            st.success("Status atualizado!")
            st.rerun()

# ==========================================
# PÁGINA 3: ANÁLISE ANTES X DEPOIS
# ==========================================
elif pagina == "Análise Antes x Depois":
    if df_log_f.empty or df_met_f.empty:
        st.info(f"Você precisa de alterações registradas e métricas diárias de **{canal_ativo}** para comparar.")
    else:
        opcoes = {f"[{r['data_hora'][:10]}] {r['campanha']} ({r['tipo_alteracao']}: {r['valor_antes']} → {r['valor_depois']})": r for _, r in df_log_f.iterrows()}
        sel = st.selectbox("Escolha a alteração para analisar", list(opcoes.keys()))
        row = opcoes[sel]
        margem_val = float(row["margem_pct"]) if str(row.get("margem_pct", "")).replace(".", "", 1).isdigit() else 30.0
        res = calcular_antes_depois(df_met_f, row["campanha"], row["data_hora"], janela_dias, margem_val)
        if not res:
            st.warning("Não há métricas diárias cadastradas para essa campanha.")
        else:
            a, d = res["antes"], res["depois"]
            pct = lambda x, y: ((y - x) / x * 100) if x > 0 else 0.0
            c1, c2, c3, c4 = st.columns(4)
            c1.metric(f"Gasto ({janela_dias}d)", f"R$ {d['gasto']:,.2f}", f"{pct(a['gasto'], d['gasto']):+.1f}%")
            c2.metric(f"Receita ({janela_dias}d)", f"R$ {d['receita']:,.2f}", f"{pct(a['receita'], d['receita']):+.1f}%")
            c3.metric(f"Lucro Est. ({margem_val:.0f}%)", f"R$ {d['lucro']:,.2f}", f"{pct(a['lucro'], d['lucro']):+.1f}%")
            if canal_ativo == "Mercado Ads":
                c4.metric("ACOS", f"{d['acos']:.1f}%", f"{d['acos'] - a['acos']:+.1f} p.p.", delta_color="inverse")
            else:
                c4.metric("ROAS", f"{d['roas']:.2f}x", f"{pct(a['roas'], d['roas']):+.1f}%")

            st.plotly_chart(plot_impacto(res["serie"], row["data_hora"], row["tipo_alteracao"], escuro=is_dark), use_container_width=True)

# ==========================================
# PÁGINA 4: WIN RATE / PADRÕES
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
            color_discrete_sequence=["#34D399" if is_dark else "#008B76"],
        )
        bg = "#1E293B" if is_dark else "#FFFFFF"
        fc = "#F8FAFC" if is_dark else "#0F172A"
        fig.update_layout(plot_bgcolor=bg, paper_bgcolor=bg, font=dict(color=fc), yaxis_title="% Manter", xaxis_title="")
        fig.update_traces(texttemplate="%{text}%", textposition="outside")
        st.plotly_chart(fig, use_container_width=True)
        st.dataframe(resumo, use_container_width=True, hide_index=True)

# ==========================================
# PÁGINA 5: IMPORTAR MÉTRICAS (CSV INTELIGENTE)
# ==========================================
elif pagina == "Importar Métricas (CSV)":
    st.write("Suba o CSV exportado do **Mercado Livre** ou **Shopee** (ou no formato padrão).")
    st.caption("O sistema tenta mapear automaticamente colunas comuns como *Campanha/Campaign*, *Custo/Gasto/Spend*, *Receita/Vendas/GMV*, *Cliques/Clicks* e limpar `R$`.")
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
        st.subheader("Prévia do arquivo bruto")
        st.dataframe(df_raw.head(5), use_container_width=True)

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

        st.subheader("Prévia padronizada para importação")
        st.dataframe(df_norm[METRICAS_COLS].head(5), use_container_width=True)

        if st.button("Enviar para a base (evitando duplicados)", type="primary"):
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
# PÁGINA 6: CONEXÃO GOOGLE SHEETS
# ==========================================
elif pagina == "Conexão Google Sheets":
    st.markdown("""
    1. Crie uma planilha no Google Sheets com **duas abas**:
       - **`change_log`** (cabeçalho na linha 1):
         `id, data_hora, canal, campanha, tipo_alteracao, valor_antes, valor_depois, acos_pct, margem_pct, fatores_externos, link_sku, data_revisao, hipotese, status_decisao, observacao_avaliacao`
       - **`metricas_diarias`** (cabeçalho na linha 1):
         `data, canal, campanha, gasto, receita, pedidos, impressoes, cliques, receita_organica`
    2. Compartilhe a planilha como **Editor** com o e-mail da sua Service Account.
    3. No **Streamlit Cloud** (em *Settings → Secrets*), adicione:
    """)
    st.code("""sheet_id = "SEU_ID_DA_PLANILHA_AQUI"

[gcp_service_account]
type = "service_account"
project_id = "..."
private_key_id = "..."
private_key = "-----BEGIN PRIVATE KEY-----\\n...\\n-----END PRIVATE KEY-----\\n"
client_email = "sua-conta@seu-projeto.iam.gserviceaccount.com"
client_id = "..."
auth_uri = "https://accounts.google.com/o/oauth2/auth"
token_uri = "https://oauth2.google.com/token"
""", language="toml")
    if st.button("← Voltar para o painel"):
        st.session_state.pagina_atual = "Registrar Alteração"
        st.rerun()
