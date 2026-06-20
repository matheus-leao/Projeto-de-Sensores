# Plataforma IoT de Telemetria Médica: Processamento & Dashboard

Este projeto é um pipeline completo de processamento de sinais biométricos coletados a partir de sensores inteligentes (como smartbands), contemplando a simulação de dados em borda (Edge), filtragem adaptativa na nuvem (Cloud) e visualização em tempo real em um dashboard clínico.

---

## 🚀 Arquitetura da Solução

O sistema está estruturado em três camadas principais:

1. **Simulador de Sensores (Edge - `gerador_dados.py`)**: Interface interativa construída em Gradio que gera dados de telemetria de múltiplos pacientes com variação circadiana e anomalias configuráveis (ruídos, falsos positivos e quedas).
2. **Pipeline de Processamento (Cloud - `pipeline.ipynb`)**: Notebook Jupyter que executa o processamento em lote, tratando dados faltantes por interpolação, rejeitando outliers via método estatístico IQR, aplicando o Filtro de Kalman 1D e salvando os resultados processados.
3. **Painel Clínico de Telemetria (Dashboard - `dashboard/`)**: Frontend construído com HTML5/CSS3 moderno e JavaScript Vanilla que consome o JSON processado pelo pipeline e exibe os dados agrupados em 4 horas com gráficos iterativos (Chart.js), filtros por paciente, janela de exibição e timeline de eventos críticos detectados.

---

## 📁 Estrutura de Arquivos do Projeto

```text
Projeto de Sensores/
├── gerador_dados.py          # Simulador de dados em Gradio e gerador de gráficos Matplotlib
├── pipeline.ipynb            # Notebook Jupyter com o pipeline de processamento e filtros
├── requirements.txt          # Dependências do Python necessárias para rodar o projeto
├── README.md                 # Instruções de uso e arquitetura da solução
└── dashboard/
    ├── index.html            # Dashboard web clínico responsivo
    └── dados_processados.json # Dados resultantes exportados pelo pipeline Jupyter
```

---

## 🛠️ Pré-requisitos

Para rodar este projeto, você precisará ter o Python 3.9 ou superior instalado em sua máquina.

---

## 📦 Instalação e Execução Passo a Passo

### 1. Clonar o Repositório e Instalar Dependências

No seu terminal, navegue até a pasta raiz do projeto e execute:
```bash
pip install -r requirements.txt
```

### 2. Gerar a Massa de Dados
Inicie a interface de simulação executando:
```bash
python gerador_dados.py
```
* Acesse o endereço indicado no console (geralmente `http://127.0.0.1:7860`).
* Na aba **1. Simulador de Sensores (Edge)**, configure o número de pessoas e de dias desejados e clique em **Gerar Massa de Dados**. Isso criará o arquivo `dados_sensores.csv`.
* _(Opcional)_ Na aba **2. Análise Cloud (Filtro de Kalman)**, você pode ajustar filtros interativos e testar a plotagem direta com Matplotlib.

### 3. Executar o Pipeline Analítico
Com o arquivo de dados gerado, inicie o Jupyter Notebook para processar a base de dados:
```bash
jupyter notebook
```
* Abra e execute todas as células do arquivo `pipeline.ipynb`.
* Este notebook carregará o arquivo `dados_sensores.csv`, preencherá lacunas com interpolação linear, removerá ruídos usando o método IQR, aplicará o Filtro de Kalman 1D otimizado para BPM, SpO2 e Pressão Arterial e salvará os resultados agregados em `dashboard/dados_processados.json`.

### 4. Visualizar o Dashboard Clínico
Navegue até a pasta `dashboard` e inicie um servidor web local simples:
```bash
cd dashboard
python -m http.server 8000
```
* Abra seu navegador no endereço: [http://localhost:8000/](http://localhost:8000/)
* O painel renderizará os 5 KPIs de alto nível, os gráficos de telemetria interativos das séries temporais filtradas e a linha do tempo de eventos graves ocorridos por dia.

---

## 🔬 Técnicas de Processamento Implementadas

* **Tratamento de Dados Faltantes**: Interpolação linear temporal para preencher leituras nulas decorrentes de falhas de conexão ou remoção momentânea do sensor.
* **Tratamento de Outliers (IQR)**: Rejeição de leituras fora dos limites interquartílicos clínicos (leituras absurdas causadas por má colocação física do sensor).
* **Filtro de Kalman 1D**: Algoritmo de estimação linear ótima quadrática para suavização de ruído de leitura rápida sem introduzir atraso de fase (lag) típico da média móvel.
* **Alerta Dinâmico de Emergências**: Validação de picos biológicos cruzados para registrar e classificar alarmes de taquicardia, bradicardia, crises hipertensivas e hipóxia de forma clínica, rejeitando alarmes falsos de falhas do transdutor.
