import gradio as gr
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import matplotlib.ticker as ticker
from datetime import datetime, timedelta
import warnings
warnings.filterwarnings('ignore')


# ==========================================
# 1. FUNÇÃO DO FILTRO DE KALMAN 1D
# ==========================================
def aplicar_filtro_kalman(serie, variancia_processo=1e-3, variancia_medida=0.1):
    estimativa_posteriori = serie.iloc[0] if not pd.isna(serie.iloc[0]) else 0.0
    erro_posteriori = 1.0
    dados_filtrados = []
   
    for medicao in serie:
        if pd.isna(medicao):
            medicao = estimativa_posteriori
           
        estimativa_priori = estimativa_posteriori
        erro_priori = erro_posteriori + variancia_processo
        ganho_kalman = erro_priori / (erro_priori + variancia_medida)
        estimativa_posteriori = estimativa_priori + ganho_kalman * (medicao - estimativa_priori)
        erro_posteriori = (1 - ganho_kalman) * erro_priori
        dados_filtrados.append(estimativa_posteriori)
       
    return dados_filtrados


# ==========================================
# 2. MOTOR DE SIMULAÇÃO DE DADOS (IOT)
# ==========================================
def simular_sensores(num_pessoas, num_dias):
    registros = []
    data_inicial = datetime.now().replace(hour=0, minute=0, second=0)
    total_emergencias_reais = 0
    total_emergencias_falsas = 0
   
    for i in range(int(num_pessoas)):
        tempo_em_emergencia = 0
        bpm_fixo, sis_fixo, dia_fixo, spo2_fixo = 0, 0, 0, 0
       
        for dia in range(int(num_dias)):
            rng = np.random.default_rng()
            dia_com_emergencia = rng.choice([True, False])
            dia_com_ruido = rng.choice([True, False])


            for tick in range(2880): # 24h a cada 30s
                t = (dia * 2880) + tick
                data_hora_atual = data_inicial + timedelta(seconds=t * 30)
               
                emergencia = 0
                is_noise = False
                gatilho_real = 0
                gatilho_falso = 0
                flag_queda = 0
                permanencia = 0
               
                if tempo_em_emergencia > 0:
                    bpm = bpm_fixo + np.random.normal(0, 2.0)
                    pressao_sis = sis_fixo + np.random.normal(0, 2.0)
                    pressao_dia = dia_fixo + np.random.normal(0, 2.0)
                    spo2 = spo2_fixo + np.random.normal(0, 0.5)
                    emergencia = 1
                    tempo_em_emergencia -= 1
                else:
                    variacao_diurna = np.sin(tick / 450) * 5
                    bpm = 75 + variacao_diurna + np.random.normal(0, 4)
                    pressao_sis = 120 + variacao_diurna + np.random.normal(0, 5)
                    pressao_dia = 80 + variacao_diurna + np.random.normal(0, 5)
                    spo2 = 98 + np.random.normal(0, 1.0)
                   
                    if dia_com_ruido and rng.random() < 0.02:
                        tipo_ruido = rng.choice(['pressao', 'bpm', 'oximetria', 'queda_falsa'])
                        is_noise = True
                        gatilho_falso = 1
                        total_emergencias_falsas += 1
                       
                        if tipo_ruido == 'pressao':
                            pressao_sis, pressao_dia = rng.choice([-15.0, 350.0]), rng.choice([400.0, -10.0])
                        elif tipo_ruido == 'bpm':
                            bpm = rng.choice([0.0, rng.uniform(220, 300)])
                        elif tipo_ruido == 'oximetria':
                            spo2 = rng.uniform(50, 70)
                        elif tipo_ruido == 'queda_falsa':
                            flag_queda = 1
                            permanencia = rng.integers(1, 15)
                           
                    if dia_com_emergencia and rng.random() < 0.005 and not is_noise:
                        emergencia = 1
                        gatilho_real = 1
                        tipo_emerg = rng.choice(['crise_cardiaca', 'queda_grave'])
                       
                        if tipo_emerg == 'crise_cardiaca':
                            pressao_sis, pressao_dia, bpm = rng.uniform(180, 220), rng.uniform(120, 140), rng.uniform(150, 190)
                        elif tipo_emerg == 'queda_grave':
                            flag_queda = 1
                            permanencia = rng.integers(60, 300)
                            bpm = rng.uniform(110, 150)


                    if not is_noise and emergencia == 0:
                        bpm = np.clip(bpm, 50, 130)
                        pressao_sis, pressao_dia = np.clip(pressao_sis, 90, 160), np.clip(pressao_dia, 60, 100)
                        spo2 = np.clip(spo2, 92, 100)


                    if emergencia == 1 and not is_noise and gatilho_real == 1:
                        tempo_em_emergencia = 119
                        total_emergencias_reais += 1
                        bpm_fixo, sis_fixo, dia_fixo, spo2_fixo = bpm, pressao_sis, pressao_dia, spo2


                registros.append({
                    "Pessoa_ID": i + 1,
                    "Data_Hora": data_hora_atual.strftime("%Y-%m-%d %H:%M:%S"),
                    "BPM": round(bpm, 1),
                    "Pressao_Sis": round(pressao_sis, 1),
                    "Pressao_Dia": round(pressao_dia, 1),
                    "SPO2": round(spo2, 1),
                    "Flag_Queda": flag_queda,
                    "Permanencia_Sem_Mov_s": int(permanencia),
                    "Emergencia": emergencia,
                    "Gatilho_Real": gatilho_real,
                    "Gatilho_Falso": gatilho_falso
                })
       
    df = pd.DataFrame(registros)
    resumo = f"Simulação Concluída!\n- {total_emergencias_reais} Emergências Válidas (Reais).\n- {total_emergencias_falsas} Alertas Inválidos (Ruídos de Sensor)."
   
    return df, resumo, df




def adicionar_rotulos(ax, x_data, y_data, formato='{:.0f}'):
    for x, y in zip(x_data, y_data):
        if not pd.isna(y):
            ax.annotate(formato.format(y),
                        (x, y),
                        textcoords="offset points",
                        xytext=(0, 8), # Desloca o texto 8 pixels para cima
                        ha='center',
                        fontsize=8)


# ==========================================
# 3. MOTOR DE GRÁFICOS E FILTRO (PÁGINA 2)
# ==========================================
def gerar_graficos(df, linhas_selecionadas, num_dias_plot, remover_desvios, exibir_valores):
    if df is None or df.empty:
        return None, "Erro: Nenhuma massa de dados foi gerada na Página 1."
       
    df_plot = df.copy()
    df_plot['Data_Hora'] = pd.to_datetime(df_plot['Data_Hora'])
    df_plot.set_index('Data_Hora', inplace=True)
    df_plot = df_plot[df_plot['Pessoa_ID'] == 1]
   
    # -------------------------------------------------------------------
    # NOVO: Filtro para ignorar os desvios (ruídos/falsos positivos)
    # -------------------------------------------------------------------
    if remover_desvios:
        df_plot = df_plot[df_plot['Gatilho_Falso'] == 0]
   
        data_minima = df_plot.index.min()
    data_limite = data_minima + timedelta(days=num_dias_plot)
    df_plot = df_plot[df_plot.index < data_limite]
   
    df_4h = df_plot.resample('4h').mean()
    df_4h_sum = df_plot[['Gatilho_Real', 'Gatilho_Falso']].resample('4h').sum()
   
    df_4h['BPM_Kalman'] = aplicar_filtro_kalman(df_4h['BPM'], variancia_processo=1.5, variancia_medida=40)
    df_4h['SPO2_Kalman'] = aplicar_filtro_kalman(df_4h['SPO2'], variancia_processo=0.3, variancia_medida=8)
    df_4h['Sis_Kalman'] = aplicar_filtro_kalman(df_4h['Pressao_Sis'], variancia_processo=1.5, variancia_medida=30)
    df_4h['Dia_Kalman'] = aplicar_filtro_kalman(df_4h['Pressao_Dia'], variancia_processo=0.8, variancia_medida=20)
   
    plt.style.use('seaborn-v0_8-darkgrid')
    fig, (ax1, ax2, ax3, ax4) = plt.subplots(4, 1, figsize=(14, 22), sharex=True)
   
    status_desvios = "Sem Ruídos" if remover_desvios else "Com Ruídos"
    fig.suptitle(f'Análise IoT: Paciente 1 (Resolução: 4h | {status_desvios})\n\n\n\n', fontsize=16, fontweight='bold')
   
    formato_data = mdates.DateFormatter('%d/%m %Hh')


    # Gráfico 1: BPM
    if 'BPM (Média 4h)' in linhas_selecionadas:
        ax1.plot(df_4h.index, df_4h['BPM'], color='red', linestyle='--', marker='o', label='Média (4h)', linewidth=2)
        if exibir_valores:
            adicionar_rotulos(ax1, df_4h.index, df_4h['BPM'], '{:.0f}')
    if 'BPM (Filtro Kalman)' in linhas_selecionadas:
        ax1.plot(df_4h.index, df_4h['BPM_Kalman'], color='blue', linewidth=3, label='Filtro de Kalman')
        if exibir_valores:
            adicionar_rotulos(ax1, df_4h.index, df_4h['BPM_Kalman'], '{:.0f}')
    ax1.set_title('Frequência Cardíaca (BPM)')
    ax1.set_ylabel('BPM')
    if ax1.has_data(): ax1.legend(loc='upper right')


    # Gráfico 2: SpO2
    if 'SpO2 (Média 4h)' in linhas_selecionadas:
        ax2.plot(df_4h.index, df_4h['SPO2'], color='orange', linestyle='--', marker='o', label='Média (4h)', linewidth=2)
        if exibir_valores:
            adicionar_rotulos(ax2, df_4h.index, df_4h['SPO2'], '{:.0f}')
    if 'SpO2 (Filtro Kalman)' in linhas_selecionadas:
        ax2.plot(df_4h.index, df_4h['SPO2_Kalman'], color='purple', linewidth=3, label='Filtro de Kalman')
        if exibir_valores:
            adicionar_rotulos(ax2, df_4h.index, df_4h['SPO2_Kalman'], '{:.0f}')
    ax2.set_title('Saturação de Oxigênio (SpO2)')
    ax2.set_ylabel('% SpO2')
    if ax2.has_data(): ax2.legend(loc='lower right')


    # Gráfico 3: Pressão Arterial
    if 'Pressão (Média 4h)' in linhas_selecionadas:
        ax3.plot(df_4h.index, df_4h['Pressao_Sis'], color='darkred', linestyle='--', marker='^', label='Sistólica', alpha=0.6)
        ax3.plot(df_4h.index, df_4h['Pressao_Dia'], color='darkblue', linestyle='--', marker='v', label='Diastólica', alpha=0.6)
        if exibir_valores:
            adicionar_rotulos(ax3, df_4h.index, df_4h['Pressao_Sis'], '{:.0f}')
            adicionar_rotulos(ax3, df_4h.index, df_4h['Pressao_Dia'], '{:.0f}')
    if 'Pressão (Filtro Kalman)' in linhas_selecionadas:
        ax3.plot(df_4h.index, df_4h['Sis_Kalman'], color='red', linewidth=3, label='Sistólica (Kalman)')
        ax3.plot(df_4h.index, df_4h['Dia_Kalman'], color='blue', linewidth=3, label='Diastólica (Kalman)')
        if exibir_valores:
            adicionar_rotulos(ax3, df_4h.index, df_4h['Sis_Kalman'], '{:.0f}')
            adicionar_rotulos(ax3, df_4h.index, df_4h['Dia_Kalman'], '{:.0f}')


    ax3.set_title('Pressão Arterial (mmHg)')
    ax3.set_ylabel('mmHg')
    if ax3.has_data(): ax3.legend(loc='upper right')


    # Gráfico 4: Emergências (Barras)
    if 'Emergências (Barras)' in linhas_selecionadas:
        largura = 0.08
        deslocamento = pd.Timedelta(hours=1)
       
        ax4.bar(df_4h_sum.index - deslocamento, df_4h_sum['Gatilho_Real'], width=largura, color='red', label='Válidas (Reais)')
        ax4.bar(df_4h_sum.index + deslocamento, df_4h_sum['Gatilho_Falso'], width=largura, color='orange', label='Inválidas (Falsos Positivos)')
       
    ax4.set_title('Acionamentos de Emergência')
    ax4.set_ylabel('Quantidade')
    ax4.set_xlabel('Linha do Tempo (Dias e Horas)')
    if ax4.has_data(): ax4.legend(loc='upper right')
   
    # -------------------------------------------------------------------
    # NOVO: Configurações de Eixos (X forçado e Y granular em todos)
    # -------------------------------------------------------------------
    for ax in [ax1, ax2, ax3, ax4]:
        # Força o eixo X a aparecer e formata a data
        ax.tick_params(axis='x', labelbottom=True, rotation=45)
        ax.xaxis.set_major_formatter(formato_data)
        ax.xaxis.set_major_locator(ticker.MaxNLocator(20))
       
        # Aumenta a quantidade de ticks (itens) no eixo Y para maior precisão (10 marcadores no mínimo)
        ax.yaxis.set_major_locator(ticker.MaxNLocator(10))


    plt.tight_layout()
    return fig, "Gráficos gerados com sucesso!"


# ==========================================
# 4. INTERFACE GRÁFICA (GRADIO)
# ==========================================
with gr.Blocks(theme=gr.themes.Soft()) as demo:
    gr.Markdown("# 🏥 Plataforma IoT - Monitoramento Edge to Cloud")
    estado_dados = gr.State()
   
    with gr.Tabs():
        with gr.TabItem("📄 1. Simulador de Sensores (Edge)"):
            gr.Markdown("Gere os dados com anomalias e ruídos simulando uma Smartband.")
            with gr.Row():
                inp_pessoas = gr.Number(label="Quantidade de Pessoas", value=1, precision=0)
                inp_dias = gr.Number(label="Dias a Simular na Base", value=15, precision=0)
               
            btn_gerar = gr.Button("Gerar Massa de Dados", variant="primary")
            out_texto = gr.Textbox(label="Status do Log", lines=3)
            out_tabela = gr.Dataframe(label="Base de Dados Gerada (Preview)", max_height=300)
           
            btn_gerar.click(fn=simular_sensores, inputs=[inp_pessoas, inp_dias], outputs=[out_tabela, out_texto, estado_dados])


        with gr.TabItem("📊 2. Análise Cloud (Filtro de Kalman)"):
            gr.Markdown("Visualização com resolução de 6 horas. Ajuste os parâmetros abaixo.")
           
            with gr.Row():
                with gr.Column(scale=2):
                    opcoes_linhas = [
                        'BPM (Média 4h)', 'BPM (Filtro Kalman)',
                        'SpO2 (Média 4h)', 'SpO2 (Filtro Kalman)',
                        'Pressão (Média 4h)', 'Pressão (Filtro Kalman)',
                        'Emergências (Barras)'
                    ]
                    linhas_sel = gr.CheckboxGroup(
                        choices=opcoes_linhas,
                        value=opcoes_linhas,
                        label="Métricas para Exibir no Painel"
                    )
                with gr.Column(scale=1):
                    dias_plot = gr.Slider(minimum=1, maximum=30, value=7, step=1, label="Quantos Dias Plotar?")
                    chk_remover_desvios = gr.Checkbox(label="🚫 Remover Ruídos/Falsos Positivos do Sensor", value=False)
                    # NOVO COMPONENTE:
                    chk_exibir_valores = gr.Checkbox(label="🔢 Exibir Valores nos Pontos", value=False)
           
            btn_graficos = gr.Button("Processar Dados e Plotar Gráficos", variant="primary")
            out_status_grafico = gr.Textbox(label="Status do Processamento", lines=1)
            out_plot = gr.Plot(label="Painel de Telemetria (Quartos de Dia)")
           
            btn_graficos.click(
                fn=gerar_graficos,
                inputs=[estado_dados, linhas_sel, dias_plot, chk_remover_desvios, chk_exibir_valores],
                outputs=[out_plot, out_status_grafico]
            )


if __name__ == "__main__":
    demo.launch()
