import io
import matplotlib

matplotlib.use("Agg")  # Obligatorio para servidores Linux / Streamlit Cloud

import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import streamlit as st

st.set_page_config(
    page_title="Gantt & Curva S — Generador PPT",
    layout="wide",
)

PALETA_FASES = [
    "#0F2942",
    "#0D9488",
    "#2563EB",
    "#D97706",
    "#7C3AED",
    "#475569",
]


def datos_ejemplo() -> pd.DataFrame:
    return pd.DataFrame(
        [
            {"Fase": "Fase 1: Planificación", "Actividad": "Levantamiento de requerimientos y alcance", "Responsable": "Líder Proyecto", "Inicio (Sem)": 1, "Duración (Sem)": 2, "Peso (%)": 8.0, "Avance Real (%)": 100.0},
            {"Fase": "Fase 1: Planificación", "Actividad": "Diseño técnico y aprobación de recursos", "Responsable": "Equipo Técnico", "Inicio (Sem)": 2, "Duración (Sem)": 2, "Peso (%)": 10.0, "Avance Real (%)": 100.0},
            {"Fase": "Fase 2: Desarrollo Base", "Actividad": "Preparación de entorno e integración de datos", "Responsable": "Ingeniería", "Inicio (Sem)": 4, "Duración (Sem)": 3, "Peso (%)": 15.0, "Avance Real (%)": 60.0},
            {"Fase": "Fase 2: Desarrollo Base", "Actividad": "Construcción de módulo principal (MVP)", "Responsable": "Ingeniería", "Inicio (Sem)": 6, "Duración (Sem)": 4, "Peso (%)": 20.0, "Avance Real (%)": 15.0},
            {"Fase": "Fase 3: Piloto y Validación", "Actividad": "Pruebas funcionales con usuarios clave", "Responsable": "Operaciones", "Inicio (Sem)": 10, "Duración (Sem)": 2, "Peso (%)": 12.0, "Avance Real (%)": 0.0},
            {"Fase": "Fase 3: Piloto y Validación", "Actividad": "Ajustes y corrección de desviaciones", "Responsable": "Ingeniería", "Inicio (Sem)": 12, "Duración (Sem)": 2, "Peso (%)": 10.0, "Avance Real (%)": 0.0},
            {"Fase": "Fase 4: Despliegue y Cierre", "Actividad": "Capacitación y puesta en marcha operativa", "Responsable": "Equipo / Área", "Inicio (Sem)": 14, "Duración (Sem)": 2, "Peso (%)": 15.0, "Avance Real (%)": 0.0},
            {"Fase": "Fase 4: Despliegue y Cierre", "Actividad": "Evaluación de KPIs y cierre formal", "Responsable": "Gerencia", "Inicio (Sem)": 16, "Duración (Sem)": 1, "Peso (%)": 10.0, "Avance Real (%)": 0.0},
        ]
    )


def tabla_vacia() -> pd.DataFrame:
    return pd.DataFrame(
        [
            {"Fase": "Fase 1", "Actividad": "Nueva actividad", "Responsable": "Responsable", "Inicio (Sem)": 1, "Duración (Sem)": 2, "Peso (%)": 100.0, "Avance Real (%)": 0.0}
        ]
    )


def limpiar_df(df: pd.DataFrame) -> pd.DataFrame:
    clean = df.copy()
    clean = clean.dropna(subset=["Actividad", "Inicio (Sem)", "Duración (Sem)"])
    if clean.empty:
        return clean
    clean["Fase"] = clean["Fase"].fillna("General").astype(str).str.strip()
    clean["Actividad"] = clean["Actividad"].astype(str).str.strip()
    clean["Responsable"] = clean["Responsable"].fillna("").astype(str).str.strip()
    clean["Inicio (Sem)"] = pd.to_numeric(clean["Inicio (Sem)"], errors="coerce").fillna(1).astype(int).clip(lower=1)
    clean["Duración (Sem)"] = pd.to_numeric(clean["Duración (Sem)"], errors="coerce").fillna(1).astype(int).clip(lower=1)
    clean["Peso (%)"] = pd.to_numeric(clean["Peso (%)"], errors="coerce").fillna(0.0).clip(lower=0.0)
    clean["Avance Real (%)"] = pd.to_numeric(clean["Avance Real (%)"], errors="coerce").fillna(0.0).clip(0.0, 100.0)
    clean["Fin (Sem)"] = clean["Inicio (Sem)"] + clean["Duración (Sem)"] - 1
    return clean.reset_index(drop=True)


def calcular_curva_s(df: pd.DataFrame, semana_corte: int):
    max_sem = int(max(df["Fin (Sem)"].max(), semana_corte, 1))
    semanas = np.arange(0, max_sem + 1)

    total_peso = df["Peso (%)"].sum()
    pesos_norm = (df["Peso (%)"] / total_peso * 100.0) if total_peso > 0 else np.zeros(len(df))

    plan_sem = np.zeros(max_sem + 1)
    real_sem = np.zeros(max_sem + 1)

    for idx, row in df.iterrows():
        w = pesos_norm.iloc[idx]
        s_ini = int(row["Inicio (Sem)"])
        dur = int(row["Duración (Sem)"])
        s_fin = s_ini + dur - 1

        for s in range(s_ini, s_fin + 1):
            plan_sem[s] += w / dur

        if semana_corte > 0 and row["Avance Real (%)"] > 0:
            ev = w * (row["Avance Real (%)"] / 100.0)
            if s_ini <= semana_corte:
                fin_efectivo = min(s_fin, semana_corte)
                n_sems = fin_efectivo - s_ini + 1
                for s in range(s_ini, fin_efectivo + 1):
                    real_sem[s] += ev / n_sems
            else:
                real_sem[semana_corte] += ev

    return semanas, plan_sem, np.cumsum(plan_sem), np.cumsum(real_sem)


def mapa_colores_fases(df: pd.DataFrame) -> dict:
    fases_unicas = list(dict.fromkeys(df["Fase"].tolist()))
    return {fase: PALETA_FASES[i % len(PALETA_FASES)] for i, fase in enumerate(fases_unicas)}


def dibujar_gantt(ax, df: pd.DataFrame, max_sem: int, semana_corte: int, titulo: str, mostrar_resp: bool):
    colores = mapa_colores_fases(df)
    y_pos = np.arange(len(df))

    for i, row in df.iterrows():
        color = colores[row["Fase"]]
        left = row["Inicio (Sem)"] - 1
        dur = row["Duración (Sem)"]
        avance_w = dur * (row["Avance Real (%)"] / 100.0)

        ax.barh(i, dur, left=left, height=0.58, color=color, alpha=0.28, edgecolor=color, linewidth=1.2)
        if avance_w > 0:
            ax.barh(i, avance_w, left=left, height=0.58, color=color, alpha=0.92, edgecolor=color, linewidth=0.8)

        etiqueta = f"S{row['Inicio (Sem)']}–S{row['Fin (Sem)']} | {row['Avance Real (%)']:.0f}%"
        if mostrar_resp and row["Responsable"]:
            etiqueta += f" ({row['Responsable']})"
        ax.text(left + dur + 0.25, i, etiqueta, va="center", ha="left", fontsize=8.5, color="#1E293B")

    if semana_corte > 0:
        ax.axvline(semana_corte, color="#DC2626", linestyle="--", linewidth=1.6, zorder=5)
        ax.text(semana_corte, -0.7, f"Corte S{semana_corte}", color="#DC2626", fontsize=8.5, fontweight="bold", ha="center", va="bottom")

    ax.set_yticks(y_pos)
    ax.set_yticklabels(df["Actividad"], fontsize=9, color="#0F172A")
    ax.invert_yaxis()

    ax.set_xlim(0, max_sem + 4.8)
    ax.set_xticks(np.arange(0, max_sem + 1, 1))
    ax.set_xticklabels([f"S{s}" for s in range(0, max_sem + 1)], fontsize=8, color="#475569")
    ax.xaxis.grid(True, linestyle=":", alpha=0.55, color="#94A3B8")
    ax.set_axisbelow(True)

    for spine in ["top", "right"]:
        ax.spines[spine].set_visible(False)
    ax.spines["left"].set_color("#CBD5E1")
    ax.spines["bottom"].set_color("#CBD5E1")

    handles = [mpatches.Patch(color=c, label=f) for f, c in colores.items()]
    ax.legend(handles=handles, loc="upper center", bbox_to_anchor=(0.5, 1.14), ncol=min(len(handles), 4), frameon=False, fontsize=8.5)
    ax.set_title(titulo, fontsize=13, fontweight="bold", color="#0F2942", pad=32, loc="left")


def dibujar_curva_s(ax, semanas, plan_sem, plan_acum, real_acum, semana_corte: int, titulo: str, mostrar_barras: bool, mostrar_kpi_box: bool):
    max_sem = int(semanas[-1])

    if mostrar_barras:
        ax2 = ax.twinx()
        ax2.bar(semanas[1:] - 0.5, plan_sem[1:], width=0.65, color="#94A3B8", alpha=0.22)
        ax2.set_ylim(0, max(plan_sem.max() * 3.0, 10))
        ax2.set_ylabel("Carga semanal (%)", fontsize=8.5, color="#64748B")
        ax2.tick_params(axis="y", labelsize=8, colors="#64748B")
        ax2.spines["top"].set_visible(False)
        ax2.spines["right"].set_color("#CBD5E1")

    ax.plot(semanas, plan_acum, color="#0F2942", linewidth=2.6, marker="o", markersize=4.5, label="Planificado Acumulado (%)", zorder=4)
    ax.fill_between(semanas, plan_acum, color="#0F2942", alpha=0.06)

    paso = max(2, max_sem // 8)
    for s in range(paso, max_sem + 1, paso):
        ax.annotate(f"{plan_acum[s]:.0f}%", (s, plan_acum[s]), textcoords="offset points", xytext=(0, 8), ha="center", fontsize=8, color="#0F2942", fontweight="bold")
    if max_sem % paso != 0:
        ax.annotate(f"{plan_acum[max_sem]:.0f}%", (max_sem, plan_acum[max_sem]), textcoords="offset points", xytext=(0, 8), ha="center", fontsize=8, color="#0F2942", fontweight="bold")

    if semana_corte > 0:
        idx_corte = min(semana_corte, max_sem)
        plan_corte = plan_acum[idx_corte]
        real_corte = real_acum[idx_corte]
        color_real = "#0D9488" if real_corte >= plan_corte - 0.5 else "#DC2626"

        ax.plot(semanas[: idx_corte + 1], real_acum[: idx_corte + 1], color=color_real, linewidth=2.8, marker="s", markersize=5, label="Real Acumulado (%)", zorder=5)
        ax.axvline(idx_corte, color="#DC2626", linestyle="--", linewidth=1.4, alpha=0.8)
        ax.annotate(
            f"Real S{idx_corte}: {real_corte:.1f}%",
            (idx_corte, real_corte),
            textcoords="offset points",
            xytext=(8, -14),
            ha="left",
            fontsize=8.5,
            color=color_real,
            fontweight="bold",
            bbox=dict(boxstyle="round,pad=0.25", fc="white", ec=color_real, lw=0.9),
        )

        if mostrar_kpi_box:
            spi = (real_corte / plan_corte) if plan_corte > 0 else 1.0
            texto_kpi = (
                f"Corte: Semana {idx_corte}\n"
                f"Planificado: {plan_corte:.1f}%\n"
                f"Real (EV): {real_corte:.1f}%\n"
                f"Desviación: {real_corte - plan_corte:+.1f} pp\n"
                f"SPI: {spi:.2f}"
            )
            ax.text(
                0.02, 0.95, texto_kpi, transform=ax.transAxes, va="top", ha="left",
                fontsize=8.5, color="#0F172A",
                bbox=dict(boxstyle="round,pad=0.5", fc="#F8FAFC", ec="#CBD5E1", lw=1),
            )

    ax.set_xlim(0, max_sem + 0.8)
    ax.set_ylim(0, 110)
    ax.set_xticks(semanas)
    ax.set_xticklabels([f"S{s}" for s in semanas], fontsize=8, color="#475569")
    ax.set_ylabel("Avance Acumulado (%)", fontsize=9.5, fontweight="bold", color="#0F2942")
    ax.set_xlabel("Semanas del Proyecto", fontsize=9.5, fontweight="bold", color="#475569")
    ax.grid(True, linestyle=":", alpha=0.55, color="#94A3B8")
    ax.set_axisbelow(True)

    for spine in ["top", "right"]:
        ax.spines[spine].set_visible(False)
    ax.spines["left"].set_color("#CBD5E1")
    ax.spines["bottom"].set_color("#CBD5E1")

    ax.legend(loc="lower right", frameon=True, facecolor="white", edgecolor="#E2E8F0", fontsize=8.5)
    ax.set_title(titulo, fontsize=13, fontweight="bold", color="#0F2942", pad=16, loc="left")


def fig_a_png(fig, dpi: int, transparente: bool) -> bytes:
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=dpi, bbox_inches="tight", transparent=transparente, facecolor="none" if transparente else "white")
    buf.seek(0)
    return buf.getvalue()


if "df_gantt" not in st.session_state:
    st.session_state.df_gantt = datos_ejemplo()
if "ultimo_csv" not in st.session_state:
    st.session_state.ultimo_csv = None

with st.sidebar:
    st.header("Configuración de Exportación")
    nombre_proyecto = st.text_input("Título del Proyecto", value="Plan Maestro de Proyecto")
    semana_corte = st.number_input("Semana de Corte (0 = solo Planificado)", min_value=0, max_value=104, value=6, step=1)
    st.divider()
    dpi_export = st.select_slider("Resolución PNG (DPI)", options=[150, 200, 300, 400], value=300)
    fondo_transparente = st.checkbox("Fondo transparente", value=False)
    mostrar_resp = st.checkbox("Mostrar responsable en Gantt", value=True)
    mostrar_barras_sem = st.checkbox("Mostrar carga semanal en Curva S", value=True)
    mostrar_kpi_box = st.checkbox("Mostrar caja KPI (SPI) en Curva S", value=True)

    st.divider()
    st.subheader("Importar / Reiniciar")
    archivo_csv = st.file_uploader("Cargar cronograma (.csv)", type=["csv"])
    if archivo_csv is not None and archivo_csv.name != st.session_state.ultimo_csv:
        try:
            st.session_state.df_gantt = pd.read_csv(archivo_csv)
            st.session_state.ultimo_csv = archivo_csv.name
            st.rerun()
        except Exception as e:
            st.error(f"Error al leer CSV: {e}")

    col_r1, col_r2 = st.columns(2)
    if col_r1.button("Ejemplo", use_container_width=True):
        st.session_state.df_gantt = datos_ejemplo()
        st.session_state.ultimo_csv = None
        st.rerun()
    if col_r2.button("Vaciar", use_container_width=True):
        st.session_state.df_gantt = tabla_vacia()
        st.session_state.ultimo_csv = None
        st.rerun()

st.title("Generador de Carta Gantt y Curva S")

st.subheader("1. Cronograma de Actividades")
df_editado = st.data_editor(
    st.session_state.df_gantt,
    key="editor_cronograma",
    num_rows="dynamic",
    use_container_width=True,
    column_config={
        "Fase": st.column_config.TextColumn(required=True),
        "Actividad": st.column_config.TextColumn(required=True, width="large"),
        "Inicio (Sem)": st.column_config.NumberColumn(min_value=1, max_value=104, step=1, format="%d"),
        "Duración (Sem)": st.column_config.NumberColumn(min_value=1, max_value=52, step=1, format="%d"),
        "Peso (%)": st.column_config.NumberColumn(min_value=0.0, max_value=100.0, step=0.5, format="%.1f%%"),
        "Avance Real (%)": st.column_config.NumberColumn(min_value=0.0, max_value=100.0, step=5.0, format="%.0f%%"),
    },
)

df_limpio = limpiar_df(df_editado)
if df_limpio.empty:
    st.warning("Agrega al menos una actividad válida.")
    st.stop()

csv_bytes = df_limpio.drop(columns=["Fin (Sem)"]).to_csv(index=False).encode("utf-8-sig")
st.download_button("Descargar cronograma (.csv)", data=csv_bytes, file_name="cronograma_proyecto.csv", mime="text/csv")

suma_pesos = df_limpio["Peso (%)"].sum()
if abs(suma_pesos - 100.0) > 0.1:
    st.warning(f"Los pesos suman **{suma_pesos:.1f}%** (deben sumar 100%). La Curva S se normalizó automáticamente.")

semanas, plan_sem, plan_acum, real_acum = calcular_curva_s(df_limpio, int(semana_corte))
max_sem = int(semanas[-1])
idx_c = min(int(semana_corte), max_sem)

plan_actual = plan_acum[idx_c] if semana_corte > 0 else 0.0
real_actual = real_acum[idx_c] if semana_corte > 0 else 0.0
spi = (real_actual / plan_actual) if plan_actual > 0 else 1.0

c1, c2, c3, c4 = st.columns(4)
c1.metric("Duración Total", f"{max_sem} semanas")
c2.metric(f"Planificado (S{idx_c})", f"{plan_actual:.1f}%")
c3.metric(f"Real (S{idx_c})", f"{real_actual:.1f}%", delta=f"{real_actual - plan_actual:+.1f} pp" if semana_corte > 0 else None)
c4.metric("SPI", f"{spi:.2f}" if semana_corte > 0 else "N/A")

alto_gantt = max(4.6, len(df_limpio) * 0.45 + 1.8)

fig_gantt, ax_g = plt.subplots(figsize=(13, alto_gantt))
dibujar_gantt(ax_g, df_limpio, max_sem, int(semana_corte), f"Carta Gantt — {nombre_proyecto}", mostrar_resp)
plt.tight_layout()
png_gantt = fig_a_png(fig_gantt, dpi_export, fondo_transparente)

fig_curva, ax_s = plt.subplots(figsize=(12, 5.2))
dibujar_curva_s(ax_s, semanas, plan_sem, plan_acum, real_acum, int(semana_corte), f"Curva S — {nombre_proyecto}", mostrar_barras_sem, mostrar_kpi_box)
plt.tight_layout()
png_curva = fig_a_png(fig_curva, dpi_export, fondo_transparente)

fig_combo, (ax_cg, ax_cs) = plt.subplots(2, 1, figsize=(13.5, alto_gantt + 4.8), gridspec_kw={"height_ratios": [1.25, 1]})
dibujar_gantt(ax_cg, df_limpio, max_sem, int(semana_corte), f"Carta Gantt & Curva S — {nombre_proyecto}", mostrar_resp)
dibujar_curva_s(ax_cs, semanas, plan_sem, plan_acum, real_acum, int(semana_corte), "Curva S Acumulada (%)", mostrar_barras_sem, mostrar_kpi_box)
plt.tight_layout(h_pad=2.5)
png_combo = fig_a_png(fig_combo, dpi_export, fondo_transparente)

st.subheader("2. Exportar Imágenes para PPT")
col_b1, col_b2, col_b3 = st.columns(3)
col_b1.download_button("Descargar Gantt (PNG)", data=png_gantt, file_name=f"Gantt_S{idx_c}.png", mime="image/png", use_container_width=True)
col_b2.download_button("Descargar Curva S (PNG)", data=png_curva, file_name=f"CurvaS_S{idx_c}.png", mime="image/png", use_container_width=True)
col_b3.download_button("Descargar Panel Combinado (PNG)", data=png_combo, file_name=f"Panel_Gantt_CurvaS_S{idx_c}.png", mime="image/png", use_container_width=True)

tab1, tab2, tab3 = st.tabs(["Carta Gantt", "Curva S", "Panel Combinado"])
with tab1:
    st.pyplot(fig_gantt)
with tab2:
    st.pyplot(fig_curva)
with tab3:
    st.pyplot(fig_combo)

plt.close(fig_gantt)
plt.close(fig_curva)
plt.close(fig_combo)
