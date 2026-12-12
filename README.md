<h1 align="center">SaúdeScope<br>Análise Preditiva de Perfis Epidemiológicos<br>Predictive Analysis of Epidemiological Profiles</h1>

<p align="center">
  <a href="https://www.python.org/"><img alt="Python" src="https://img.shields.io/badge/Python-3776AB?logo=python&logoColor=white"></a>
  <a href="https://pandas.pydata.org/"><img alt="Pandas" src="https://img.shields.io/badge/Pandas-150458?logo=pandas&logoColor=white"></a>
  <a href="https://numpy.org/"><img alt="NumPy" src="https://img.shields.io/badge/NumPy-013243?logo=numpy&logoColor=white"></a>
  <a href="https://scikit-learn.org/"><img alt="Scikit-learn" src="https://img.shields.io/badge/Scikit--learn-F7931E?logo=scikitlearn&logoColor=white"></a>
  <a href="https://jupyter.org/"><img alt="Jupyter" src="https://img.shields.io/badge/Jupyter-F37626?logo=jupyter&logoColor=white"></a>
  <a href="https://streamlit.io/"><img alt="Streamlit" src="https://img.shields.io/badge/Streamlit-FF4B4B?logo=streamlit&logoColor=white"></a>
  <a href="https://altair-viz.github.io/"><img alt="Altair" src="https://img.shields.io/badge/Altair-Vega--Lite-1F77B4"></a>
  <a href="https://supabase.com/"><img alt="Supabase" src="https://img.shields.io/badge/Supabase-3FCF8E?logo=supabase&logoColor=white"></a>
  <a href="https://www.postgresql.org/"><img alt="PostgreSQL" src="https://img.shields.io/badge/PostgreSQL-336791?logo=postgresql&logoColor=white"></a>
  <a href="https://www.ibge.gov.br/estatisticas/sociais/saude/9160-pesquisa-nacional-de-saude.html"><img alt="PNS 2019" src="https://img.shields.io/badge/Dados-PNS_2019_(IBGE)-005C9E"></a>
  <img alt="Git" src="https://img.shields.io/badge/Git-F05032?logo=git&logoColor=white">
  <img alt="GitHub" src="https://img.shields.io/badge/GitHub-181717?logo=github&logoColor=white">
</p>

<p align="center"><a href="#português-pt-br">Português</a> | <a href="#english">English</a></p>

---

## Português (PT-BR)

**Análise Preditiva de Perfis Epidemiológicos para Gestão Estratégica em Clínicas Multiprofissionais de Saúde.**

Projeto Integrador do curso de Ciência de Dados da Universidade Virtual do Estado de São Paulo (UNIVESP), desenvolvido em equipe.

### Contexto

Clínicas multiprofissionais de saúde atendem públicos de todas as idades, mas raramente têm dados estruturados sobre o perfil de saúde da população da região. O SaúdeScope usa **apenas dados abertos** da Pesquisa Nacional de Saúde (PNS) 2019, do IBGE, para estimar a prevalência de doenças crônicas e condições de saúde mental no Estado de São Paulo e apoiar o planejamento de uma clínica multiprofissional em Itapetininga (SP). Nenhum dado de paciente é utilizado.

### Visão geral da solução

- **Ingestão e tratamento:** leitura dos microdados da PNS em largura fixa, recodificação de variáveis, cálculo do IMC e prevalências ponderadas pelo plano amostral.
- **Análise exploratória:** desigualdades sociodemográficas, multimorbidade e correlações.
- **Modelagem:** comparação de 4 modelos de classificação para triagem de risco de hipertensão.
- **Banco de dados online:** tabelas tratadas publicadas no Postgres do Supabase.
- **Painel interativo:** aplicação em Streamlit com prevalências, estado nutricional, calculadora de risco de hipertensão e insights por especialidade.

### Principais resultados

Prevalências ponderadas, PNS 2019, Estado de São Paulo:

| Condição | Prevalência |
|---|---|
| Hipertensão | 28,2% |
| Depressão | 12,4% |
| Diabetes | 10,3% |
| Outra doença mental | 7,7% |
| AVC/derrame | 2,1% |
| Insuficiência renal crônica | 1,4% |

- Sobrepeso e obesidade somam 67,7% dos adultos e idosos (obesidade: 36,3%).
- 8,2% dos adultos e idosos têm duas ou mais doenças crônicas ao mesmo tempo.
- Modelo de triagem de risco de hipertensão (regressão logística): AUC-ROC de 0,80. Com o limiar de decisão ajustado para cerca de 0,30, o recall é de aproximadamente 73% e a precisão de aproximadamente 53%.

### Estrutura do repositório

```
saudescope/
├── notebooks/
│   ├── 01_ingestao_e_leitura.ipynb      leitura dos microdados em largura fixa
│   ├── 02_limpeza_e_tratamento.ipynb    recodificação, IMC, prevalência ponderada
│   ├── 03_analise_exploratoria.ipynb    desigualdades, multimorbidade, correlações
│   ├── 04_modelagem_ml.ipynb            comparação de 4 modelos de classificação
│   └── 05_avaliacao_final.ipynb         ajuste do limiar e consolidação de insights
├── data/
│   ├── raw/                             PNS_2019.txt e layout SAS (não versionados)
│   └── processed/                       tabelas tratadas, modelo e configurações
├── scripts/
│   └── upload_supabase.py               envia as tabelas para o banco online
├── painel_saudescope/                   painel interativo em Streamlit
│   ├── app.py
│   ├── data/                            tabelas usadas pelo painel
│   ├── modelo/                          modelo de hipertensão e configurações
│   └── requirements.txt
├── .gitignore
├── README.md
└── requirements.txt
```

### Como reproduzir

1. Clone o repositório e instale as dependências:
   ```bash
   git clone https://github.com/MarcoCostaSilva/saudescope.git
   cd saudescope
   pip install -r requirements.txt
   ```
2. Baixe os microdados da PNS 2019 no [site do IBGE](https://www.ibge.gov.br/estatisticas/sociais/saude/9160-pesquisa-nacional-de-saude.html) e coloque `PNS_2019.txt` e `input_PNS_2019.sas` em `data/raw/`.
3. Execute os notebooks na ordem, de `01` a `05`. Os notebooks usam o caminho relativo `data/processed`. Se o Jupyter não encontrar a pasta `data`, crie um atalho dentro de `notebooks/` (no Windows: `mklink /J notebooks\data data`, executado na raiz do projeto).

### Painel interativo

O painel lê as tabelas do Supabase quando a variável `SUPABASE_PASSWORD` está definida. Sem ela, ou se o banco não responder, usa automaticamente os arquivos locais do projeto.

```bash
cd painel_saudescope
pip install -r requirements.txt
streamlit run app.py
```

O `requirements.txt` do painel fixa a versão `scikit-learn==1.8.0`.

### Banco de dados online (Supabase)

O script `scripts/upload_supabase.py` cria seis tabelas no Postgres do Supabase:

| Tabela | Conteúdo |
|---|---|
| `pessoas_pns_sp` | 17.522 pessoas entrevistadas, com variáveis tratadas |
| `resumo_prevalencias` | prevalência bruta e ponderada por condição |
| `resultados_modelos` | métricas dos modelos de Machine Learning |
| `dicionario_variaveis` | dicionário das variáveis selecionadas |
| `insights_saudescope` | achados organizados por especialidade |
| `config_modelo` | parâmetros do modelo final |

A senha do banco **não** fica no código: o script a solicita ao ser executado, ou lê a variável de ambiente `SUPABASE_PASSWORD`.

### Limitações

- A PNS não permite desagregação por município. O Estado de São Paulo é usado como referência regional para Itapetininga.
- O modelo é uma ferramenta de **triagem populacional**. Ele não substitui o diagnóstico clínico individual.
- As medidas de peso e altura aferidas existem apenas para um subconjunto da amostra, e isso limita as análises de IMC.
- Os diagnósticos são autorreferidos.

### Fonte dos dados

IBGE. *Pesquisa Nacional de Saúde 2019*. Rio de Janeiro: IBGE, 2020. Disponível em: https://www.ibge.gov.br/estatisticas/sociais/saude/9160-pesquisa-nacional-de-saude.html

### Equipe

André Luiz dos Santos, Carlos Alan Costa Almeida, Henrique Pinheiro Alencar, Kaue William Miranda de Souza, Keila Maiamy Dias Coimbra, Leonardo Santos da Cunha, Marco Aurélio Costa da Silva e Thais Karoline Bento Monteiro da Silva.

### Contato

Contato do autor deste repositório, Marco Aurélio Costa da Silva:

[![LinkedIn](https://img.shields.io/badge/LinkedIn-0077B5?style=flat&logo=linkedin&logoColor=white)](https://linkedin.com/in/marco-costadasilva)
[![Email](https://img.shields.io/badge/Email-D14836?style=flat&logo=gmail&logoColor=white)](mailto:marco.dev.data@gmail.com)
[![GitHub](https://img.shields.io/badge/GitHub-181717?style=flat&logo=github&logoColor=white)](https://github.com/MarcoCostaSilva)
[![Lattes](https://img.shields.io/badge/Lattes-CNPq-blue?style=flat)](https://lattes.cnpq.br/8887305754672433)
[![Portfólio](https://img.shields.io/badge/Portf%C3%B3lio-050D1A?style=flat&logo=githubpages&logoColor=00C8FF)](https://marcocostasilva.github.io)

<p align="right"><a href="#português-pt-br">↑ Voltar ao topo</a></p>

---

## English

**Predictive Analysis of Epidemiological Profiles for Strategic Management in Multidisciplinary Health Clinics.**

Capstone project (Projeto Integrador) of the Data Science program at the Virtual University of the State of São Paulo (UNIVESP), developed as a team.

### Background

Multidisciplinary health clinics serve people of all ages, but rarely have structured data on the health profile of the local population. SaúdeScope uses **open data only** from the 2019 National Health Survey (PNS, from IBGE, the Brazilian statistics bureau) to estimate the prevalence of chronic diseases and mental health conditions in the State of São Paulo and to support the planning of a multidisciplinary clinic in Itapetininga (SP). No patient data is used.

### Solution overview

- **Ingestion and cleaning:** reading the fixed-width PNS microdata, recoding variables, computing BMI and survey-weighted prevalences.
- **Exploratory analysis:** sociodemographic inequalities, multimorbidity and correlations.
- **Modeling:** comparison of 4 classification models for hypertension risk screening.
- **Online database:** cleaned tables published on Supabase Postgres.
- **Interactive dashboard:** Streamlit app with prevalences, nutritional status, a hypertension risk calculator and insights by specialty.

### Main results

Weighted prevalences, PNS 2019, State of São Paulo:

| Condition | Prevalence |
|---|---|
| Hypertension | 28.2% |
| Depression | 12.4% |
| Diabetes | 10.3% |
| Other mental illness | 7.7% |
| Stroke | 2.1% |
| Chronic kidney failure | 1.4% |

- Overweight and obesity add up to 67.7% of adults and older adults (obesity: 36.3%).
- 8.2% of adults and older adults have two or more chronic diseases at the same time.
- Hypertension risk screening model (logistic regression): AUC-ROC of 0.80. With the decision threshold adjusted to about 0.30, recall is approximately 73% and precision approximately 53%.

### Repository structure

```
saudescope/
├── notebooks/
│   ├── 01_ingestao_e_leitura.ipynb      reading fixed-width microdata
│   ├── 02_limpeza_e_tratamento.ipynb    recoding, BMI, weighted prevalence
│   ├── 03_analise_exploratoria.ipynb    inequalities, multimorbidity, correlations
│   ├── 04_modelagem_ml.ipynb            comparison of 4 classification models
│   └── 05_avaliacao_final.ipynb         threshold tuning and insight consolidation
├── data/
│   ├── raw/                             PNS_2019.txt and SAS layout (not versioned)
│   └── processed/                       cleaned tables, model and settings
├── scripts/
│   └── upload_supabase.py               uploads the tables to the online database
├── painel_saudescope/                   interactive Streamlit dashboard
│   ├── app.py
│   ├── data/                            tables used by the dashboard
│   ├── modelo/                          hypertension model and settings
│   └── requirements.txt
├── .gitignore
├── README.md
└── requirements.txt
```

### How to reproduce

1. Clone the repository and install the dependencies:
   ```bash
   git clone https://github.com/MarcoCostaSilva/saudescope.git
   cd saudescope
   pip install -r requirements.txt
   ```
2. Download the PNS 2019 microdata from the [IBGE website](https://www.ibge.gov.br/estatisticas/sociais/saude/9160-pesquisa-nacional-de-saude.html) and place `PNS_2019.txt` and `input_PNS_2019.sas` in `data/raw/`.
3. Run the notebooks in order, from `01` to `05`. The notebooks use the relative path `data/processed`. If Jupyter cannot find the `data` folder, create a shortcut inside `notebooks/` (on Windows: `mklink /J notebooks\data data`, run from the project root).

### Interactive dashboard

The dashboard reads the tables from Supabase when the `SUPABASE_PASSWORD` variable is set. Without it, or if the database does not respond, it automatically falls back to the local project files.

```bash
cd painel_saudescope
pip install -r requirements.txt
streamlit run app.py
```

The dashboard's `requirements.txt` pins `scikit-learn==1.8.0`.

### Online database (Supabase)

The `scripts/upload_supabase.py` script creates six tables in Supabase Postgres:

| Table | Content |
|---|---|
| `pessoas_pns_sp` | 17,522 interviewed people, with cleaned variables |
| `resumo_prevalencias` | crude and weighted prevalence per condition |
| `resultados_modelos` | Machine Learning model metrics |
| `dicionario_variaveis` | dictionary of the selected variables |
| `insights_saudescope` | findings organized by specialty |
| `config_modelo` | final model parameters |

The database password is **not** stored in the code: the script asks for it at run time, or reads the `SUPABASE_PASSWORD` environment variable.

### Limitations

- The PNS does not allow breakdown by municipality. The State of São Paulo is used as the regional reference for Itapetininga.
- The model is a **population screening** tool. It does not replace individual clinical diagnosis.
- Measured weight and height exist only for a subset of the sample, which limits the BMI analyses.
- Diagnoses are self-reported.

### Data source

IBGE. *Pesquisa Nacional de Saúde 2019*. Rio de Janeiro: IBGE, 2020. Available at: https://www.ibge.gov.br/estatisticas/sociais/saude/9160-pesquisa-nacional-de-saude.html

### Team

André Luiz dos Santos, Carlos Alan Costa Almeida, Henrique Pinheiro Alencar, Kaue William Miranda de Souza, Keila Maiamy Dias Coimbra, Leonardo Santos da Cunha, Marco Aurélio Costa da Silva and Thais Karoline Bento Monteiro da Silva.

### Contact

Contact for the author of this repository, Marco Aurélio Costa da Silva:

[![LinkedIn](https://img.shields.io/badge/LinkedIn-0077B5?style=flat&logo=linkedin&logoColor=white)](https://linkedin.com/in/marco-costadasilva)
[![Email](https://img.shields.io/badge/Email-D14836?style=flat&logo=gmail&logoColor=white)](mailto:marco.dev.data@gmail.com)
[![GitHub](https://img.shields.io/badge/GitHub-181717?style=flat&logo=github&logoColor=white)](https://github.com/MarcoCostaSilva)
[![Lattes](https://img.shields.io/badge/Lattes-CNPq-blue?style=flat)](https://lattes.cnpq.br/8887305754672433)
[![Portfolio](https://img.shields.io/badge/Portfolio-050D1A?style=flat&logo=githubpages&logoColor=00C8FF)](https://marcocostasilva.github.io)

<p align="right"><a href="#english">↑ Back to top</a></p>
