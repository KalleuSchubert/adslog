import streamlit as st
import pandas as pd
import plotly.graph_objects as go
from datetime import datetime, timedelta
import uuid

# ==========================================
# CONFIGURAÇÃO DA PÁGINA
# ==========================================
st.set_page_config(
    page_title="AdsLog - Mercado Ads & Shopee Ads",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ==========================================
# ESTADO DO TEMA (CLARO / ESCURO)
# ==========================================
if "tema" not in st.session_state:
    st.session_state.tema = "Claro"

def aplicar_tema(tema: str):
    if tema == "Escuro":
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
        bg_sidebar = "#1E3A8A"  # Aba lateral azul
        border_color = "#E2E8F0"
        text_primary = "#0F172A"
        text_secondary = "#475569"
        input_bg = "#FFFFFF"
        input_border = "#CBD5E1"
        sidebar_text = "#F8FAFC"

    st.markdown(f"""
    <style>
        /* Fundo principal */
        .stApp, [data-testid="stAppViewContainer"], [data-testid="stHeader"] {{
            background-color: {bg_app} !important;
            color: {text_primary} !important;
        }}

        /* Textos gerais */
        h1, h2, h3, h4, h5, h6, p, span, label, li, div {{
            color: {text_primary};
        }}
        .stCaption, [data-testid="stCaptionContainer"] * {{
            color: {text_secondary} !important;
        }}

        /* Sidebar */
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

        /* Cards de KPI */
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

        /* Containers com borda */
        div[data-testid="stVerticalBlockBorderWrapper"] {{
            background-color: {bg_card} !important;
            border-radius: 10px;
            border: 1px solid {border_color} !important;
            padding: 4px;
        }}

        /* Inputs, Selectbox e Textarea */
        .stTextInput input, .stTextArea textarea, .stDateInput input {{
            background-color: {input_bg} !important;
            color: {text_primary} !important;
            border: 1px solid {input_border} !important;
        }}
        [data-baseweb="select"] > div {{
            background-color: {input_bg} !important;
            color: {text_primary} !important;
            border-color: {input_border} !important;
        }}

        /* Métricas nativas do Streamlit */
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

CHANGELOG_COLS = [
    "id", "data_hora", "canal", "campanha", "tipo_alteracao",
    "valor_antes", "valor_depois", "hipotese", "status_decisao", "observacao_avaliacao"
]

METRICAS_COLS = [
    "data", "canal", "campanha", "gasto", "receita", "pedidos", "impressoes", "cliques"
]

def get_gsheet_client():
    """Tenta conectar ao Google Sheets via st.secrets. Retorna (gc, sheet_id) ou (None, None)."""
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
            "data_hora": (hoje - timedelta(days=3)).strftime("%Y-%m-%d %H:%M"),
            "canal": "Mercado Ads",
            "campanha": "Product Ads - Kit Manicure",
            "tipo_alteracao": "ACOS / ROAS Alvo",
            "valor_antes": "18%",
            "valor_depois": "15%",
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
            "hipotese": "Escalar volume de pedidos aproveitando CTR acima da média",
            "status_decisao": "Manter",
            "observacao_avaliacao": "Volume escalado com ROAS saudável"
        },
        {
            "id": "3",
            "data_hora": (hoje - timedelta(days=12)).strftime("%Y-%m-%d %H:%M"),
            "canal": "Mercado Ads",
            "campanha": "Rentabilidade - Escova Secadora",
            "tipo_alteracao": "Orçamento",
            "valor_antes": "R$ 80,00",
            "valor_depois": "R$ 130,00",
            "hipotese": "Campanha batendo limite de orçamento diário antes das 18h",
            "status_decisao": "Manter",
            "observacao_avaliacao": "Aumento de vendas sem perda de margem"
        },
        {
            "id": "4",
            "data_hora": (hoje - timedelta(days=19)).strftime("%Y-%m-%d %H:%M"),
            "canal": "Shopee Ads",
            "campanha": "Busca - Bermuda Linho",
            "tipo_alteracao": "Lance Palavra",
            "valor_antes": "R$ 0,45",
            "valor_depois": "R$ 0,65",
            "hipotese": "Melhorar posição média no leilão",
            "status_decisao": "Reverter",
            "observacao_avaliacao": "CPA subiu e ROAS caiu"
        },
    ]

    data_alt = (hoje - timedelta(days=9)).date()
    metricas = []
    for i in range(-14, 7):
        d = data_alt + timedelta(days=i)
        if i < 0:
            gasto, receita, pedidos = 120, 610 + (i % 3) * 40, 7 + (i % 2)
        else:
            gasto, receita, pedidos = 200, 940 + (i % 4) * 55, 12 + (i % 3)
        metricas.append({
            "data": d.strftime("%Y-%m-%d"),
            "canal": "Shopee Ads",
            "campanha": "Descoberta - Kit Camisetas Básicas",
            "gasto": float(gasto),
            "receita": float(receita),
            "pedidos": int(pedidos),
            "impressoes": 15000 if i < 0 else 24000,
            "cliques": 320 if i < 0 else 530
        })

    return pd.DataFrame(log_data), pd.DataFrame(metricas)

def load_data():
    gc, sheet_id = get_gsheet_client()
    if gc and sheet_id:
        try:
            sh = gc.open_by_key(sheet_id)
            ws_log = sh.worksheet("change_log")
            ws_met = sh.worksheet("metricas_diarias")
            df_log = pd.DataFrame(ws_log.get_all_records())
            df_met = pd.DataFrame(ws_met.get_all_records())
            if df_log.empty:
                df_log = pd.DataFrame(columns=CHANGELOG_COLS)
            if df_met.empty:
                df_met = pd.DataFrame(columns=METRICAS_COLS)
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
# SIDEBAR (NAVEGAÇÃO, TEMA E FILTROS)
# ==========================================
with st.sidebar:
    st.markdown("### 📈 AdsLog `v1.1`")
    st.caption("Mercado Ads & Shopee Ads")

    tema_escolhido = st.radio(
        "Tema da interface",
        ["Claro", "Escuro"],
        index=0 if st.session_state.tema == "Claro" else 1,
        horizontal=True,
    )
    if tema_escolhido != st.session_state.tema:
        st.session_state.tema = tema_escolhido
        st.rerun()

    st.divider()

    pagina = st.radio(
        "Menu",
        [
            "Registrar Alteração",
            "Histórico / Log de Mudanças",
            "Análise Antes x Depois",
            "Importar Métricas (CSV)",
            "Conexão Google Sheets",
        ],
        label_visibility="collapsed",
    )

    st.divider()
    filtro_canais = st.multiselect("Canal", CANAIS, default=CANAIS)
    janela_dias = st.selectbox(
        "Janela de Análise",
        [7, 14, 30],
        format_func=lambda x: f"{x} dias Antes vs {x} dias Depois",
    )

    st.divider()
    df_log, df_met, sheets_conectado = load_data()
    if sheets_conectado:
        st.success("● Planilha Conectada (Google Sheets)")
    else:
        st.info("● Modo Demo (dados locais)")

# Aplica o CSS do tema selecionado
aplicar_tema(st.session_state.tema)

# Prepara dados
if not df_log.empty:
    df_log["dt"] = pd.to_datetime(df_log["data_hora"], errors="coerce")
    df_log = df_log.sort_values("dt", ascending=False)
if not df_met.empty:
    df_met["dt"] = pd.to_datetime(df_met["data"], errors="coerce")
    for col in ["gasto", "receita", "pedidos", "impressoes", "cliques"]:
        df_met[col] = pd.to_numeric(df_met[col], errors="coerce").fillna(0)

df_log_f = df_log[df_log["canal"].isin(filtro_canais)] if not df_log.empty else df_log

# ==========================================
# FUNÇÃO DE CÁLCULO ANTES x DEPOIS E GRÁFICO
# ==========================================
def calcular_antes_depois(df_metricas, campanha, data_alteracao, dias=7):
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
        p = int(d["pedidos"].sum())
        roas = (r / g) if g > 0 else 0.0
        return {"gasto": g, "receita": r, "pedidos": p, "roas": roas}

    return {"antes": agg(antes), "depois": agg(depois), "serie": sub.sort_values("dt")}

def plot_impacto(serie_df, data_alteracao, titulo_alt="", escuro=False):
    data_ref = pd.to_datetime(data_alteracao)
    bg = "#1E293B" if escuro else "#FFFFFF"
    grid = "#334155" if escuro else "#F1F5F9"
    font_color = "#F8FAFC" if escuro else "#0F172A"
    line_color = "#60A5FA" if escuro else "#1E3A8A"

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

is_dark = st.session_state.tema == "Escuro"

# ==========================================
# PÁGINA 1: REGISTRAR ALTERAÇÃO
# ==========================================
if pagina == "Registrar Alteração":
    st.title("Controle de Alterações de Campanhas")
    st.caption("Histórico de ajustes no Mercado Ads & Shopee Ads com análise de impacto antes x depois")

    total_mod = len(df_log_f)
    avaliados = len(df_log_f[df_log_f["status_decisao"].isin(["Manter", "Reverter", "Ajustar"])]) if not df_log_f.empty else 0
    pct_av = int((avaliados / total_mod) * 100) if total_mod > 0 else 0
    n_manter = len(df_log_f[df_log_f["status_decisao"] == "Manter"]) if not df_log_f.empty else 0
    n_rev = len(df_log_f[df_log_f["status_decisao"] == "Reverter"]) if not df_log_f.empty else 0
    n_aju = len(df_log_f[df_log_f["status_decisao"] == "Ajustar"]) if not df_log_f.empty else 0
    n_teste = len(df_log_f[df_log_f["status_decisao"] == "Em Avaliação"]) if not df_log_f.empty else 0

    k1, k2, k3, k4 = st.columns(4)
    k1.markdown(f"""<div class="kpi-card"><div class="kpi-title">Modificações Registradas</div>
        <div class="kpi-value">{total_mod}</div><div class="kpi-sub">Canais filtrados</div></div>""", unsafe_allow_html=True)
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
            st.subheader("📝 Registrar Nova Alteração")
            with st.form("form_nova_alteracao", clear_on_submit=True):
                canal_sel = st.radio("Canal", CANAIS, horizontal=True)
                campanhas_existentes = sorted(df_log["campanha"].dropna().unique().tolist()) if not df_log.empty else []
                campanha_input = st.text_input(
                    "Nome da Campanha",
                    placeholder="Ex.: Product Ads - Kit Manicure"
                )
                if campanhas_existentes:
                    st.caption("Sugestões recentes: " + " • ".join(campanhas_existentes[:3]))

                tipo_alt = st.selectbox(
                    "Tipo de Alteração",
                    [
                        "Orçamento", "ACOS / ROAS Alvo", "Lance Palavra",
                        "Criativo / Título", "Negativação", "Pausa / Ativação", "Outro"
                    ]
                )
                c_a, c_b = st.columns(2)
                val_antes = c_a.text_input("Valor Anterior", placeholder="Ex.: R$ 120,00")
                val_depois = c_b.text_input("Novo Valor", placeholder="Ex.: R$ 200,00")
                hipotese = st.text_area("Hipótese / Motivo", placeholder="Ex.: Escalar volume de pedidos aproveitando CTR acima da média")
                data_alt_manual = st.date_input("Data da Alteração", value=datetime.now().date())

                submitted = st.form_submit_button("💾 Salvar Alteração", use_container_width=True, type="primary")
                if submitted:
                    if not campanha_input.strip():
                        st.error("Informe o nome da campanha.")
                    else:
                        novo_registro = {
                            "id": str(uuid.uuid4())[:8],
                            "data_hora": datetime.combine(data_alt_manual, datetime.now().time()).strftime("%Y-%m-%d %H:%M"),
                            "canal": canal_sel,
                            "campanha": campanha_input.strip(),
                            "tipo_alteracao": tipo_alt,
                            "valor_antes": val_antes.strip(),
                            "valor_depois": val_depois.strip(),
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
            camps_com_metricas = df_met["campanha"].unique().tolist() if not df_met.empty else []
            candidatos = df_log_f[df_log_f["campanha"].isin(camps_com_metricas)] if camps_com_metricas else pd.DataFrame()
            if not candidatos.empty:
                row_dest = candidatos.iloc[0]
                res = calcular_antes_depois(df_met, row_dest["campanha"], row_dest["data_hora"], janela_dias)
                if res:
                    st.caption(f"**{row_dest['campanha']} ({row_dest['canal']})** — Alterado em {row_dest['data_hora'][:10]}")
                    a, d = res["antes"], res["depois"]
                    pct = lambda x, y: ((y - x) / x * 100) if x > 0 else 0.0

                    m1, m2, m3, m4 = st.columns(4)
                    m1.metric("Gasto", f"R$ {d['gasto']:,.0f}", f"{pct(a['gasto'], d['gasto']):+.1f}%")
                    m2.metric("Receita", f"R$ {d['receita']:,.0f}", f"{pct(a['receita'], d['receita']):+.1f}%")
                    m3.metric("Pedidos", f"{d['pedidos']}", f"{pct(a['pedidos'], d['pedidos']):+.1f}%")
                    m4.metric("ROAS", f"{d['roas']:.2f}x", f"{pct(a['roas'], d['roas']):+.1f}%")

                    st.plotly_chart(
                        plot_impacto(
                            res["serie"],
                            row_dest["data_hora"],
                            f"{row_dest['tipo_alteracao']}: {row_dest['valor_antes']} → {row_dest['valor_depois']}",
                            escuro=is_dark
                        ),
                        use_container_width=True
                    )
                    st.info(f"**Avaliação atual:** {row_dest['status_decisao']} {('— ' + row_dest['observacao_avaliacao']) if row_dest['observacao_avaliacao'] else ''}")
            else:
                st.info("Importe métricas diárias na aba **Importar Métricas (CSV)** para ver o comparativo automático antes x depois.")

    st.write("")
    with st.container(border=True):
        st.subheader("🗂️ Histórico Recente de Modificações")
        if not df_log_f.empty:
            exibir = df_log_f[["data_hora", "canal", "campanha", "tipo_alteracao", "valor_antes", "valor_depois", "hipotese", "status_decisao"]].head(10)
            st.dataframe(
                exibir,
                use_container_width=True,
                hide_index=True,
                column_config={
                    "data_hora": "Data/Hora",
                    "canal": "Canal",
                    "campanha": "Campanha",
                    "tipo_alteracao": "Tipo",
                    "valor_antes": "Antes",
                    "valor_depois": "Depois",
                    "hipotese": "Hipótese / Motivo",
                    "status_decisao": "Status",
                }
            )
        else:
            st.caption("Nenhuma alteração registrada ainda.")

# ==========================================
# PÁGINA 2: HISTÓRICO & ATUALIZAÇÃO DE STATUS
# ==========================================
elif pagina == "Histórico / Log de Mudanças":
    st.title("Histórico / Log de Mudanças")
    busca = st.text_input("Buscar por campanha, tipo ou hipótese", "")
    df_view = df_log_f.copy()
    if busca and not df_view.empty:
        mask = (
            df_view["campanha"].astype(str).str.contains(busca, case=False) |
            df_view["tipo_alteracao"].astype(str).str.contains(busca, case=False) |
            df_view["hipotese"].astype(str).str.contains(busca, case=False)
        )
        df_view = df_view[mask]

    st.dataframe(df_view[CHANGELOG_COLS], use_container_width=True, hide_index=True)

    st.divider()
    st.subheader("Atualizar Decisão de uma Alteração")
    if not df_view.empty:
        opcoes = {f"[{r['data_hora'][:10]}] {r['canal']} - {r['campanha']} ({r['tipo_alteracao']})": r["id"] for _, r in df_view.iterrows()}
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
    st.title("Análise Comparativa: Antes x Depois")
    if df_log_f.empty or df_met.empty:
        st.info("Você precisa de alterações registradas e métricas diárias para comparar.")
    else:
        opcoes = {f"[{r['data_hora'][:10]}] {r['canal']} - {r['campanha']} ({r['tipo_alteracao']}: {r['valor_antes']} → {r['valor_depois']})": r for _, r in df_log_f.iterrows()}
        sel = st.selectbox("Escolha a alteração para analisar", list(opcoes.keys()))
        row = opcoes[sel]
        res = calcular_antes_depois(df_met, row["campanha"], row["data_hora"], janela_dias)
        if not res:
            st.warning("Não há métricas diárias cadastradas para essa campanha.")
        else:
            a, d = res["antes"], res["depois"]
            pct = lambda x, y: ((y - x) / x * 100) if x > 0 else 0.0
            c1, c2, c3, c4 = st.columns(4)
            c1.metric(f"Gasto ({janela_dias}d)", f"R$ {d['gasto']:,.2f}", f"{pct(a['gasto'], d['gasto']):+.1f}%")
            c2.metric(f"Receita ({janela_dias}d)", f"R$ {d['receita']:,.2f}", f"{pct(a['receita'], d['receita']):+.1f}%")
            c3.metric(f"Pedidos ({janela_dias}d)", f"{d['pedidos']}", f"{pct(a['pedidos'], d['pedidos']):+.1f}%")
            c4.metric("ROAS", f"{d['roas']:.2f}x", f"{pct(a['roas'], d['roas']):+.1f}%")
            st.plotly_chart(plot_impacto(res["serie"], row["data_hora"], row["tipo_alteracao"], escuro=is_dark), use_container_width=True)

# ==========================================
# PÁGINA 4: IMPORTAR MÉTRICAS (CSV)
# ==========================================
elif pagina == "Importar Métricas (CSV)":
    st.title("Importar Métricas Diárias")
    st.write("Suba um arquivo `.csv` com as colunas:")
    st.code(", ".join(METRICAS_COLS))
    up = st.file_uploader("Escolha o arquivo CSV", type=["csv"])
    if up is not None:
        df_up = pd.read_csv(up)
        st.dataframe(df_up.head(10), use_container_width=True)
        faltando = [c for c in METRICAS_COLS if c not in df_up.columns]
        if faltando:
            st.error(f"Colunas faltando no CSV: {faltando}")
        elif st.button("Enviar para a base"):
            if sheets_conectado:
                gc, sheet_id = get_gsheet_client()
                sh = gc.open_by_key(sheet_id)
                ws = sh.worksheet("metricas_diarias")
                ws.append_rows(df_up[METRICAS_COLS].fillna(0).values.tolist())
            else:
                st.session_state.demo_met = pd.concat([st.session_state.demo_met, df_up[METRICAS_COLS]], ignore_index=True)
            st.success("Métricas importadas com sucesso!")
            st.rerun()

# ==========================================
# PÁGINA 5: CONEXÃO GOOGLE SHEETS
# ==========================================
elif pagina == "Conexão Google Sheets":
    st.title("Configuração do Google Sheets")
    st.markdown("""
    1. Crie uma planilha no Google Sheets com **duas abas**:
       - **`change_log`** (cabeçalho na linha 1): `id, data_hora, canal, campanha, tipo_alteracao, valor_antes, valor_depois, hipotese, status_decisao, observacao_avaliacao`
       - **`metricas_diarias`** (cabeçalho na linha 1): `data, canal, campanha, gasto, receita, pedidos, impressoes, cliques`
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
