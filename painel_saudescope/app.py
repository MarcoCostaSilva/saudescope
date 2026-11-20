"""
SaúdeScope — Painel interativo (Streamlit)

Lê as tabelas do Supabase (banco de dados online). Se o banco não estiver
configurado ou não responder, usa automaticamente os arquivos locais do projeto.

Variáveis de ambiente (opcionais):
  SUPABASE_PASSWORD  senha do banco (ativa a leitura do Supabase)
  DB_HOST, DB_USER, DB_PORT, DB_NAME  só se for diferente do padrão do projeto
  DATABASE_URL       URL completa de conexão (substitui as variáveis acima)
"""

import json
import os
import warnings
from pathlib import Path

import altair as alt
import joblib
import numpy as np
import pandas as pd
import streamlit as st

st.set_page_config(page_title="SaúdeScope", page_icon="🩺", layout="wide")

# ---------------------------------------------------------------------------
# Constantes
# ---------------------------------------------------------------------------
AQUI = Path(__file__).resolve().parent
PASTAS_DADOS = [AQUI / "data", AQUI.parent / "data" / "processed", AQUI]
PASTAS_MODELO = [AQUI / "modelo", AQUI.parent / "data" / "processed", AQUI]

ORDEM_FAIXA = ["Criança (0-11)", "Adolescente (12-17)", "Adulto (18-59)", "Idoso (60+)"]
ORDEM_INSTRUCAO = [
    "Sem instrução", "Fundamental incompleto", "Fundamental completo",
    "Médio incompleto", "Médio completo", "Superior incompleto", "Superior completo",
]
ORDEM_RACA = ["Branca", "Parda", "Preta", "Amarela", "Indígena"]
ORDEM_IMC = ["Baixo peso", "Eutrófico", "Sobrepeso", "Obesidade"]

CONDICOES = {
    "hipertensao": "Hipertensão",
    "diabetes": "Diabetes",
    "depressao": "Depressão",
    "outra_doenca_mental": "Outra doença mental",
    "avc": "AVC / derrame",
    "insuficiencia_renal": "Insuficiência renal crônica",
}

COLUNAS_PESSOAS = [
    "C008", "V00281", "sexo", "cor_raca", "instrucao", "faixa_etaria",
    "imc_classificacao", *CONDICOES.keys(),
]

# Colunas do modelo, na mesma ordem usada no treino
COLUNAS_MODELO = [
    "idade", "imc", "imc_ausente", "sexo_Mulher",
    "cor_raca_Branca", "cor_raca_Indígena", "cor_raca_Parda", "cor_raca_Preta",
    "instrucao_Fundamental incompleto", "instrucao_Médio completo",
    "instrucao_Médio incompleto", "instrucao_Sem instrução",
    "instrucao_Superior completo", "instrucao_Superior incompleto",
]
IMC_IMPUTADO = 26.987  # mediana usada no treino quando o IMC não é informado

TABELAS_BANCO = {
    "resumo": "resumo_prevalencias",
    "modelos": "resultados_modelos",
    "insights": "insights_saudescope",
    "config": "config_modelo",
}
ARQUIVOS_LOCAIS = {
    "pessoas": "pns_2019_sp_tratado.parquet",
    "resumo": "resumo_prevalencias_ponderadas.parquet",
    "modelos": "resultados_modelos_ml.parquet",
    "insights": "insights_finais_saudescope.parquet",
}


# ---------------------------------------------------------------------------
# Carregamento de dados
# ---------------------------------------------------------------------------
def achar(nome, pastas):
    for pasta in pastas:
        caminho = pasta / nome
        if caminho.exists():
            return caminho
    return None


def _criar_engine():
    """Retorna um engine do SQLAlchemy ou None se o banco não estiver configurado."""
    url_completa = os.environ.get("DATABASE_URL")
    senha = os.environ.get("SUPABASE_PASSWORD")
    if not url_completa and not senha:
        return None
    from sqlalchemy import create_engine
    from sqlalchemy.engine import URL

    if url_completa:
        return create_engine(url_completa)
    url = URL.create(
        "postgresql+psycopg2",
        username=os.environ.get("DB_USER", "postgres.wtspfogpwbwtphfrhtwz"),
        password=senha,
        host=os.environ.get("DB_HOST", "aws-0-us-west-2.pooler.supabase.com"),
        port=int(os.environ.get("DB_PORT", "5432")),
        database=os.environ.get("DB_NAME", "postgres"),
    )
    return create_engine(url, connect_args={"connect_timeout": 10})


def _config_local():
    caminho = achar("config_modelo_hipertensao.json", PASTAS_MODELO)
    if caminho is None:
        return None
    cfg = json.loads(caminho.read_text(encoding="utf-8"))
    m = cfg["metricas_limiar_recomendado"]
    return {
        "modelo": cfg["modelo"],
        "limiar_recomendado": cfg["limiar_recomendado"],
        "limiar_padrao": cfg["limiar_padrao"],
        "auc_roc_teste": cfg["auc_roc_teste"],
        "acuracia": m["Acurácia"],
        "precisao": m["Precisão"],
        "recall": m["Recall"],
        "f1": m["F1"],
        "observacao": cfg["observacao"],
    }


def _carregar_do_banco(engine):
    from sqlalchemy import text

    colunas = ", ".join(f'"{c}"' for c in COLUNAS_PESSOAS)
    with engine.connect() as con:
        dados = {"pessoas": pd.read_sql(text(f"SELECT {colunas} FROM pessoas_pns_sp"), con)}
        for chave, tabela in TABELAS_BANCO.items():
            dados[chave] = pd.read_sql(text(f"SELECT * FROM {tabela}"), con)
    dados["config"] = dados["config"].iloc[0].to_dict()
    return dados


def _carregar_local():
    dados = {}
    for chave, arquivo in ARQUIVOS_LOCAIS.items():
        caminho = achar(arquivo, PASTAS_DADOS)
        if caminho is None:
            raise FileNotFoundError(f"Arquivo não encontrado: {arquivo}")
        if chave == "pessoas":
            dados[chave] = pd.read_parquet(caminho, columns=COLUNAS_PESSOAS)
        else:
            dados[chave] = pd.read_parquet(caminho)
    dados["config"] = _config_local()
    return dados


def preparar_pessoas(df):
    df = df.copy()
    df["C008"] = pd.to_numeric(df["C008"], errors="coerce").astype("float64")
    df["V00281"] = pd.to_numeric(df["V00281"], errors="coerce").astype("float64")
    df["faixa_etaria"] = pd.Categorical(
        df["faixa_etaria"].astype(str), categories=ORDEM_FAIXA, ordered=True
    )
    return df


@st.cache_data(ttl=3600, show_spinner="Carregando dados...")
def carregar_dados():
    aviso = None
    try:
        engine = _criar_engine()
    except Exception:
        engine = None
        aviso = "Não foi possível acessar o banco online. Usando os arquivos locais do projeto."
    if engine is not None:
        try:
            dados = _carregar_do_banco(engine)
            dados["pessoas"] = preparar_pessoas(dados["pessoas"])
            return dados, "Supabase (banco de dados online)", None
        except Exception:
            aviso = "Não foi possível acessar o banco online. Usando os arquivos locais do projeto."
    dados = _carregar_local()
    dados["pessoas"] = preparar_pessoas(dados["pessoas"])
    return dados, "arquivos locais (parquet)", aviso


@st.cache_resource(show_spinner=False)
def carregar_modelo():
    caminho_modelo = achar("modelo_hipertensao_regressao_logistica.joblib", PASTAS_MODELO)
    caminho_scaler = achar("scaler_features_numericas.joblib", PASTAS_MODELO)
    if caminho_modelo is None or caminho_scaler is None:
        return None, None
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        return joblib.load(caminho_modelo), joblib.load(caminho_scaler)


# ---------------------------------------------------------------------------
# Cálculos
# ---------------------------------------------------------------------------
def prev_pond(df, coluna):
    """Prevalência ponderada (%) entre quem respondeu Sim/Não, e nº de respondentes."""
    valido = df[df[coluna].isin(["Sim", "Não"])]
    if valido.empty or valido["V00281"].sum() == 0:
        return np.nan, 0
    pos = valido[coluna].eq("Sim") * valido["V00281"]
    return pos.sum() / valido["V00281"].sum() * 100, len(valido)


def tabela_grupo(df, coluna_cond, coluna_grupo, ordem):
    linhas = []
    for grupo, sub in df.groupby(coluna_grupo, observed=True):
        p, n = prev_pond(sub, coluna_cond)
        linhas.append({"grupo": str(grupo), "prevalencia": p, "n": n})
    tab = pd.DataFrame(linhas).dropna(subset=["prevalencia"])
    tab["ordem"] = tab["grupo"].map({g: i for i, g in enumerate(ordem)})
    return tab.sort_values("ordem").drop(columns="ordem").reset_index(drop=True)


def distribuicao_imc(df):
    base = df[df["imc_classificacao"].notna()]
    soma = base.groupby("imc_classificacao")["V00281"].sum()
    if soma.sum() == 0:
        return pd.Series(dtype="float64"), 0
    return (soma / soma.sum() * 100).reindex(ORDEM_IMC).fillna(0), len(base)


def grafico_barras(tab):
    angulo = -30 if len(tab) > 4 else 0  # evita sobreposição dos rótulos
    base = alt.Chart(tab).encode(
        x=alt.X(
            "grupo:N", sort=tab["grupo"].tolist(), title=None,
            axis=alt.Axis(labelAngle=angulo, labelLimit=220),
        ),
        y=alt.Y("prevalencia:Q", title="Prevalência ponderada (%)"),
        tooltip=[
            alt.Tooltip("grupo:N", title="Grupo"),
            alt.Tooltip("prevalencia:Q", title="Prevalência (%)", format=".1f"),
            alt.Tooltip("n:Q", title="Respondentes"),
        ],
    )
    barras = base.mark_bar(color="#2b6cb0")
    rotulos = base.mark_text(dy=-8).encode(text=alt.Text("prevalencia:Q", format=".1f"))
    return (barras + rotulos).properties(height=380)


# ---------------------------------------------------------------------------
# Início
# ---------------------------------------------------------------------------
try:
    dados, fonte, aviso = carregar_dados()
except Exception as erro:
    st.error(f"Não foi possível carregar os dados: {erro}")
    st.stop()

pessoas = dados["pessoas"]
cfg = dados["config"] or {}
limiar = float(cfg.get("limiar_recomendado", 0.30))

with st.sidebar:
    st.title("🩺 SaúdeScope")
    st.caption("Perfil epidemiológico do Estado de São Paulo, com base na Pesquisa Nacional de Saúde (PNS) 2019, do IBGE.")
    st.caption(f"Fonte dos dados: {fonte}")
    if aviso:
        st.warning(aviso)
    st.divider()
    st.caption(
        "Projeto Integrador — UNIVESP, Ciência de Dados. "
        "Ferramenta de apoio à gestão: não substitui diagnóstico clínico."
    )

st.title("SaúdeScope")
st.markdown(
    "Painel de apoio ao planejamento de uma clínica multiprofissional de saúde. "
    "Todas as estimativas usam o **peso amostral** da PNS, e por isso representam a população "
    "do Estado de São Paulo, não apenas as pessoas entrevistadas."
)

abas = st.tabs([
    "Visão geral", "Perfil da população", "Estado nutricional",
    "Calculadora de risco", "Modelos", "Insights por especialidade", "Sobre",
])

# ---------------------------------------------------------------------------
# 1. Visão geral
# ---------------------------------------------------------------------------
with abas[0]:
    st.subheader("Visão geral")
    adultos_imc = pessoas[
        pessoas["faixa_etaria"].isin(["Adulto (18-59)", "Idoso (60+)"])
        & pessoas["imc_classificacao"].notna()
    ]
    dist, _ = distribuicao_imc(adultos_imc)
    pop_estimada = pessoas["V00281"].sum() / 1e6

    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("Pessoas entrevistadas", f"{len(pessoas):,}".replace(",", "."))
    c2.metric("População representada", f"{pop_estimada:.1f} milhões")
    c3.metric("Hipertensão", f"{prev_pond(pessoas, 'hipertensao')[0]:.1f}%")
    c4.metric("Depressão", f"{prev_pond(pessoas, 'depressao')[0]:.1f}%")
    c5.metric("Obesidade (adultos e idosos)", f"{dist.get('Obesidade', np.nan):.1f}%")

    st.markdown("#### Prevalência por condição: com e sem peso amostral")
    resumo = dados["resumo"]
    longo = resumo.melt(
        id_vars="condicao",
        value_vars=["prevalencia_bruta_pct", "prevalencia_ponderada_pct"],
        var_name="tipo", value_name="pct",
    )
    longo["tipo"] = longo["tipo"].map({
        "prevalencia_bruta_pct": "Sem peso amostral",
        "prevalencia_ponderada_pct": "Ponderada (recomendada)",
    })
    ordem_cond = resumo.sort_values("prevalencia_ponderada_pct", ascending=False)["condicao"].tolist()
    ordem_tipo = ["Sem peso amostral", "Ponderada (recomendada)"]
    graf = alt.Chart(longo).mark_bar().encode(
        x=alt.X("pct:Q", title="Prevalência (%)"),
        y=alt.Y("condicao:N", sort=ordem_cond, title=None),
        yOffset=alt.YOffset("tipo:N", sort=ordem_tipo),
        color=alt.Color(
            "tipo:N", title=None,
            scale=alt.Scale(domain=ordem_tipo, range=["#a0aec0", "#2f855a"]),
            sort=ordem_tipo,
        ),
        tooltip=[
            alt.Tooltip("condicao:N", title="Condição"),
            alt.Tooltip("tipo:N", title="Tipo"),
            alt.Tooltip("pct:Q", title="Prevalência (%)", format=".1f"),
        ],
    ).properties(height=380)
    st.altair_chart(graf)
    st.caption(
        "A prevalência ponderada é a que deve ser citada: ela corrige o desenho amostral da pesquisa. "
        "Diagnósticos autorreferidos, entre quem respondeu à pergunta."
    )

    st.markdown("#### Todas as condições por faixa etária")
    linhas = []
    for col, rotulo in CONDICOES.items():
        for faixa, sub in pessoas.groupby("faixa_etaria", observed=True):
            p, n = prev_pond(sub, col)
            linhas.append({"condicao": rotulo, "faixa": str(faixa), "prevalencia": p, "n": n})
    calor = pd.DataFrame(linhas).dropna(subset=["prevalencia"])
    eixo_x = alt.X("faixa:N", sort=ORDEM_FAIXA, title=None, axis=alt.Axis(labelAngle=0))
    eixo_y = alt.Y("condicao:N", sort=list(CONDICOES.values()), title=None)
    mapa = alt.Chart(calor).mark_rect().encode(
        x=eixo_x, y=eixo_y,
        color=alt.Color("prevalencia:Q", scale=alt.Scale(scheme="blues"), title="%"),
        tooltip=[
            alt.Tooltip("condicao:N", title="Condição"),
            alt.Tooltip("faixa:N", title="Faixa etária"),
            alt.Tooltip("prevalencia:Q", title="Prevalência (%)", format=".1f"),
            alt.Tooltip("n:Q", title="Respondentes"),
        ],
    )
    numeros = alt.Chart(calor).mark_text().encode(
        x=eixo_x, y=eixo_y,
        text=alt.Text("prevalencia:Q", format=".1f"),
        color=alt.condition(alt.datum.prevalencia > 30, alt.value("white"), alt.value("black")),
    )
    st.altair_chart((mapa + numeros).properties(height=300))
    st.caption(
        "Crianças (0-11 anos) não aparecem: não há respostas válidas desse grupo para as perguntas "
        "sobre doenças crônicas na PNS."
    )

# ---------------------------------------------------------------------------
# 2. Perfil da população
# ---------------------------------------------------------------------------
with abas[1]:
    st.subheader("Perfil da população")
    st.markdown("Escolha uma condição e uma forma de agrupar a população.")
    col_a, col_b = st.columns(2)
    cond_rotulo = col_a.selectbox("Condição de saúde", list(CONDICOES.values()), key="perfil_cond")
    agrupar = col_b.selectbox(
        "Agrupar por", ["Faixa etária", "Sexo", "Escolaridade", "Raça/cor"], key="perfil_grupo"
    )
    cond_col = {v: k for k, v in CONDICOES.items()}[cond_rotulo]
    coluna_grupo, ordem = {
        "Faixa etária": ("faixa_etaria", ORDEM_FAIXA),
        "Sexo": ("sexo", ["Homem", "Mulher"]),
        "Escolaridade": ("instrucao", ORDEM_INSTRUCAO),
        "Raça/cor": ("cor_raca", ORDEM_RACA),
    }[agrupar]

    tab = tabela_grupo(pessoas, cond_col, coluna_grupo, ordem)
    if tab.empty:
        st.info("Não há respondentes suficientes para esta combinação.")
    else:
        st.altair_chart(grafico_barras(tab))
        pequenos = tab[tab["n"] < 100]["grupo"].tolist()
        if pequenos:
            st.warning(
                "Grupos com menos de 100 respondentes têm estimativas instáveis: "
                + ", ".join(pequenos) + "."
            )
        st.dataframe(
            tab.rename(columns={"grupo": "Grupo", "prevalencia": "Prevalência (%)", "n": "Respondentes"})
               .round({"Prevalência (%)": 1}),
            hide_index=True,
        )
    if agrupar == "Escolaridade":
        st.caption(
            "Parte do gradiente por escolaridade reflete a idade: os grupos de menor escolaridade "
            "são, em média, mais velhos. A análise aqui é descritiva, sem ajuste por idade."
        )

# ---------------------------------------------------------------------------
# 3. Estado nutricional
# ---------------------------------------------------------------------------
with abas[2]:
    st.subheader("Estado nutricional de adultos e idosos")
    base_imc = pessoas[
        pessoas["faixa_etaria"].isin(["Adulto (18-59)", "Idoso (60+)"])
        & pessoas["imc_classificacao"].notna()
    ]
    dist, n_imc = distribuicao_imc(base_imc)
    if n_imc == 0:
        st.info("Sem dados de IMC disponíveis.")
    else:
        c1, c2, c3, c4 = st.columns(4)
        for coluna, categoria in zip((c1, c2, c3, c4), ORDEM_IMC):
            coluna.metric(categoria, f"{dist[categoria]:.1f}%")
        st.metric("Sobrepeso + obesidade", f"{dist['Sobrepeso'] + dist['Obesidade']:.1f}%")

        linhas = []
        for sexo, sub in base_imc.groupby("sexo"):
            d, n = distribuicao_imc(sub)
            for cat in ORDEM_IMC:
                linhas.append({"sexo": sexo, "categoria": cat, "pct": d.get(cat, 0.0), "n": n})
        por_sexo = pd.DataFrame(linhas)
        graf = alt.Chart(por_sexo).mark_bar().encode(
            x=alt.X("categoria:N", sort=ORDEM_IMC, title=None, axis=alt.Axis(labelAngle=0)),
            y=alt.Y("pct:Q", title="% da população estimada"),
            xOffset=alt.XOffset("sexo:N", sort=["Homem", "Mulher"]),
            color=alt.Color(
                "sexo:N", title="Sexo",
                scale=alt.Scale(domain=["Homem", "Mulher"], range=["#3182ce", "#d53f8c"]),
            ),
            tooltip=[
                alt.Tooltip("sexo:N", title="Sexo"),
                alt.Tooltip("categoria:N", title="Categoria"),
                alt.Tooltip("pct:Q", title="%", format=".1f"),
                alt.Tooltip("n:Q", title="Pessoas com IMC medido"),
            ],
        ).properties(height=380)
        st.altair_chart(graf)
        st.caption(
            f"Baseado em {n_imc} pessoas com peso e altura medidos pelo entrevistador, "
            "um subconjunto da amostra. Com poucas centenas de pessoas por sexo, as diferenças entre "
            "homens e mulheres devem ser lidas com cautela. Classificação do IMC pela OMS, válida para adultos."
        )

# ---------------------------------------------------------------------------
# 4. Calculadora de risco
# ---------------------------------------------------------------------------
with abas[3]:
    st.subheader("Calculadora de risco de hipertensão")
    st.warning(
        "Ferramenta de **triagem populacional**. Ela estima o quanto o perfil informado se parece "
        "com o de pessoas que relataram hipertensão na PNS 2019. **Não é um diagnóstico** e não substitui "
        "a medição da pressão arterial nem a consulta com um profissional de saúde."
    )
    modelo, scaler = carregar_modelo()
    if modelo is None:
        st.error("Arquivos do modelo não encontrados (pasta modelo/).")
    else:
        e1, e2 = st.columns(2)
        idade = e1.number_input("Idade (anos)", min_value=18, max_value=110, value=45, step=1, key="calc_idade")
        sexo = e2.selectbox("Sexo", ["Mulher", "Homem"], key="calc_sexo")
        raca = e1.selectbox("Raça/cor", ORDEM_RACA, key="calc_raca")
        escolaridade = e2.selectbox("Escolaridade", ORDEM_INSTRUCAO, index=4, key="calc_esc")
        st.markdown("**Peso e altura (opcional).** Sem eles, o modelo usa um IMC típico da população.")
        p1, p2 = st.columns(2)
        peso = p1.number_input("Peso (kg)", min_value=0.0, max_value=300.0, value=0.0, step=0.5, key="calc_peso")
        altura = p2.number_input("Altura (cm)", min_value=0.0, max_value=250.0, value=0.0, step=1.0, key="calc_altura")

        imc_informado = False
        imc = IMC_IMPUTADO
        if peso > 0 and altura > 0:
            imc_calc = peso / (altura / 100) ** 2
            if 12 <= imc_calc <= 70:
                imc, imc_informado = imc_calc, True
                st.caption(f"IMC calculado: {imc_calc:.1f} kg/m²")
            else:
                st.error("Peso e altura resultam em um IMC fora do intervalo plausível. Confira os valores.")

        x = pd.DataFrame([dict.fromkeys(COLUNAS_MODELO, 0.0)])
        x.loc[0, "idade"] = float(idade)
        x.loc[0, "imc"] = float(imc)
        x.loc[0, "imc_ausente"] = 0.0 if imc_informado else 1.0
        if sexo == "Mulher":
            x.loc[0, "sexo_Mulher"] = 1.0
        for coluna in (f"cor_raca_{raca}", f"instrucao_{escolaridade}"):
            if coluna in x.columns:
                x.loc[0, coluna] = 1.0
        x[["idade", "imc"]] = scaler.transform(x[["idade", "imc"]])
        prob = float(modelo.predict_proba(x[COLUNAS_MODELO])[0, 1])

        st.divider()
        r1, r2 = st.columns([1, 2])
        r1.metric("Probabilidade estimada", f"{prob * 100:.0f}%")
        r2.progress(min(max(prob, 0.0), 1.0))
        if prob >= limiar:
            st.warning(
                f"Perfil **acima do limiar de triagem** ({limiar * 100:.0f}%): faz sentido priorizar "
                "este perfil em ações de rastreamento."
            )
        else:
            st.success(
                f"Perfil **abaixo do limiar de triagem** ({limiar * 100:.0f}%). Isso não exclui hipertensão."
            )
        if raca == "Indígena":
            st.info("A amostra de pessoas indígenas em São Paulo é muito pequena, e a estimativa para esta categoria é instável.")

        ref = pessoas[
            (pessoas["sexo"] == sexo) & ((pessoas["C008"] - idade).abs() <= 5)
        ]
        p_ref, n_ref = prev_pond(ref, "hipertensao")
        if n_ref > 0:
            st.caption(
                f"Para comparação: entre {sexo.lower()}s de {idade - 5} a {idade + 5} anos na PNS 2019, "
                f"{p_ref:.1f}% relataram hipertensão ({n_ref} respondentes)."
            )

# ---------------------------------------------------------------------------
# 5. Modelos
# ---------------------------------------------------------------------------
with abas[4]:
    st.subheader("Modelos de Machine Learning")
    st.markdown(
        "Quatro modelos foram comparados na previsão de hipertensão. A regressão logística teve o melhor "
        "desempenho e foi escolhida por ser a mais simples e interpretável."
    )
    modelos_df = dados["modelos"]
    st.dataframe(modelos_df.round(3), hide_index=True)

    if cfg:
        st.markdown("#### Modelo final, com o limiar de decisão ajustado")
        m1, m2, m3, m4, m5 = st.columns(5)
        m1.metric("AUC-ROC", f"{float(cfg['auc_roc_teste']):.2f}")
        m2.metric("Limiar", f"{float(cfg['limiar_recomendado']):.2f}")
        m3.metric("Recall", f"{float(cfg['recall']) * 100:.0f}%")
        m4.metric("Precisão", f"{float(cfg['precisao']) * 100:.0f}%")
        m5.metric("F1", f"{float(cfg['f1']):.2f}")
        st.caption(
            "Com o limiar padrão (0,50), o modelo identificava cerca de 40% dos casos. Com o limiar ajustado "
            "para 0,30, identifica cerca de 73%, ao custo de mais alarmes falsos. Em triagem, esse é o "
            "equilíbrio adequado. " + str(cfg.get("observacao", ""))
        )

# ---------------------------------------------------------------------------
# 6. Insights por especialidade
# ---------------------------------------------------------------------------
with abas[5]:
    st.subheader("Insights por especialidade da clínica")
    insights = dados["insights"]
    especialidades = sorted(insights["especialidade"].unique())
    escolha = st.multiselect("Filtrar por especialidade", especialidades, default=especialidades, key="ins_filtro")
    for _, linha in insights[insights["especialidade"].isin(escolha)].iterrows():
        with st.container(border=True):
            st.markdown(f"**{linha['achado']}**")
            st.markdown(f"📊 {linha['indicador']}")
            st.caption(f"{linha['especialidade']} · {linha['fonte']}")

# ---------------------------------------------------------------------------
# 7. Sobre
# ---------------------------------------------------------------------------
with abas[6]:
    st.subheader("Sobre o projeto")
    st.markdown(
        """
**SaúdeScope: Análise Preditiva de Perfis Epidemiológicos para Gestão Estratégica em Clínicas Multiprofissionais de Saúde.**
Projeto Integrador do curso de Ciência de Dados da UNIVESP.

**Dados.** Pesquisa Nacional de Saúde 2019 (IBGE), Estado de São Paulo, entrevistas realizadas. Nenhum dado de paciente é usado.

**Método.** Leitura dos microdados, tratamento, prevalências ponderadas pelo peso amostral, análise exploratória e um modelo de
regressão logística para triagem de risco de hipertensão.

**Limitações.**
- A PNS não permite análise por município; o Estado de São Paulo é a referência regional.
- Os diagnósticos são autorreferidos.
- O IMC medido existe só para parte da amostra, e na calculadora o IMC é imputado quando não informado.
- O modelo é de triagem populacional e não substitui diagnóstico clínico.

**Links.**
[Código no GitHub](https://github.com/MarcoCostaSilva/saudescope) ·
[Modelo no Hugging Face](https://huggingface.co/marco1988/saudescope-hipertensao) ·
[Dataset no Hugging Face](https://huggingface.co/datasets/marco1988/saudescope-pns-sp)

**Fonte.** IBGE. *Pesquisa Nacional de Saúde 2019*. Rio de Janeiro: IBGE, 2020.

**Equipe.** André Luiz dos Santos, Carlos Alan Costa Almeida, Henrique Pinheiro Alencar, Kaue William Miranda de Souza,
Keila Maiamy Dias Coimbra, Leonardo Santos da Cunha, Marco Aurélio Costa da Silva e Thais Karoline Bento Monteiro da Silva.
"""
    )
