import datetime as dt
import io
import matplotlib

matplotlib.use("Agg")  # Obligatorio para servidores Linux / Streamlit Cloud

import matplotlib.dates as mdates
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter
import numpy as np
import pandas as pd
import streamlit as st

st.set_page_config(
    page_title="Gantt & Curva S por Fechas — Generador PPT",
    layout="wide",
)

PALETA_FASES = [
    "#0F2942",
    "#0D9488",
    "#2563EB",
    "#D97706",
    "#7C3AED",
    "#475569",
    "#059669",
    "#BE123C",
]

MESES_ES = {
    1: "ene", 2: "feb", 3: "mar", 4: "abr", 5: "may", 6: "jun",
    7: "jul", 8: "ago", 9: "sep", 10: "oct", 11: "nov", 12: "dic",
}


def fmt_fecha_corta(fecha: dt.date) -> str:
    return f"{fecha.day:02d} {MESES_ES[fecha.month]}"


def fmt_fecha_eje(x, pos=None) -> str:
    d = mdates.num2date(x)
    return f"{d.day:02d}-{MESES_ES[d.month]}"


def datos_ejemplo() -> pd.DataFrame:
    return pd.DataFrame(
        [
            {"Fase": "Fase 1: Planificación", "Actividad": "Levantamiento de requerimientos y alcance", "Responsable": "Líder Proyecto", "Fecha Inicio": dt.date(2026, 12, 14), "Fecha Término": dt.date(2026, 12, 23), "Peso (%)": 10.0, "Avance Real (%)": 100.0},
            {"Fase": "Fase 1: Planificación", "Actividad": "Diseño técnico y aprobación de recursos", "Responsable": "Equipo Técnico", "Fecha Inicio": dt.date(2026, 12, 21), "Fecha Término": dt.date(2027, 1, 5), "Peso (%)": 12.0, "Avance Real (%)": 80.0},
            {"Fase": "Fase 2: Implementación", "Actividad": "Preparación de entorno e integración de datos", "Responsable": "Ingeniería", "Fecha Inicio": dt.date(2027, 1, 6), "Fecha Término": dt.date(2027, 1, 22), "Peso (%)": 18.0, "Avance Real (%)": 30.0},
            {"Fase": "Fase 2: Implementación", "Actividad": "Construcción de módulo principal (MVP)", "Responsable": "Ingeniería", "Fecha Inicio": dt.date(2027, 1, 18), "Fecha Término": dt.date(2027, 2, 12), "Peso (%)": 22.0, "Avance Real (%)": 0.0},
            {"Fase": "Fase 3: Piloto y Validación", "Actividad": "Pruebas funcionales con usuarios clave", "Responsable": "Operaciones", "Fecha Inicio": dt.date(2027, 2, 15), "Fecha Término": dt.date(2027, 2, 26), "Peso (%)": 14.0, "Avance Real (%)": 0.0},
            {"Fase": "Fase 3: Piloto y Validación", "Actividad": "Ajustes y corrección de desviaciones", "Responsable": "Ingeniería", "Fecha Inicio": dt.date(2027, 3, 1), "Fecha Término": dt.date(2027, 3, 12), "Peso (%)": 10.0, "Avance Real (%)": 0.0},
            {"Fase": "Fase 4: Despliegue y Cierre", "Actividad": "Capacitación, puesta en marcha y cierre", "Responsable": "Equipo / Gerencia", "Fecha Inicio": dt.date(2027, 3, 15), "Fecha Término": dt.date(2027, 3, 26), "Peso (%)": 14.0, "Avance Real (%)": 0.0},
        ]
    )


def tabla_vacia() -> pd.DataFrame:
    hoy = dt.date.today()
    return pd.DataFrame(
        [
            {"Fase": "Fase 1", "Actividad": "Nueva tarea", "Responsable": "Responsable", "Fecha Inicio": hoy, "Fecha Término": hoy + dt.timedelta(days=7), "Peso (%)": 100.0, "Avance Real (%)": 0.0}
        ]
    )


def parsear_fecha_col(serie: pd.Series) -> pd.Series:
    return pd.to_datetime(serie, errors="coerce").dt.date


def limpiar_df(df: pd.DataFrame) -> tuple[pd.DataFrame, int]:
    clean = df.copy()
    if "Fecha Inicio" not in clean.columns or "Fecha Término" not in clean.columns:
        return pd.DataFrame(), 0

    clean["Fecha Inicio"] = parsear_fecha_col(clean["Fecha Inicio"])
    clean["Fecha Término"] = parsear_fecha_col(clean["Fecha Término"])
    clean = clean.dropna(subset=["Actividad", "Fecha Inicio", "Fecha Término"])
    if clean.empty:
        return clean, 0

    clean["Fase"] = clean["Fase"].fillna("General").astype(str).str.strip()
    clean["Actividad"] = clean["Actividad"].astype(str).str.strip()
    clean["Responsable"] = clean["Responsable"].fillna("").astype(str).str.strip()
    clean["Peso (%)"] = pd.to_numeric(clean["Peso (%)"], errors="coerce").fillna(0.0).clip(lower=0.0)
    clean["Avance Real (%)"] = pd.to_numeric(clean["Avance Real (%)"], errors="coerce").fillna(0.0).clip(0.0, 100.0)

    corregidas = 0
    for idx, row in clean.iterrows():
        if row["Fecha Término"] < row["Fecha Inicio"]:
            clean.at[idx, "Fecha Término"] = row["Fecha Inicio"]
            corregidas += 1

    clean["Días"] = clean.apply(lambda r: (r["Fecha Término"] - r["Fecha Inicio"]).days + 1, axis=1)
    return clean.reset_index(drop=True), corregidas


def calcular_curva_s_fechas(df: pd.DataFrame, fecha_corte: dt.date | None):
    f_min = df["Fecha Inicio"].min()
    f_max = df["Fecha Término"].max()
    if fecha_corte is not None:
        f_max = max(f_max, fecha_corte)

    # Día 0 = día previo al inicio para que la curva nazca en 0%
    f_base = f_min - dt.timedelta(days=1)
    fechas = pd.date_range(f_base, f_max, freq="D")
    n_dias = len(fechas)
    mapa_idx = {d.date(): i for i, d in enumerate(fechas)}

    total_peso = df["Peso (%)"].sum()
    pesos_norm = (df["Peso (%)"] / total_peso * 100.0) if total_peso > 0 else np.zeros(len(df))

    plan_diario = np.zeros(n_dias)
    real_diario = np.zeros(n_dias)

    for idx, row in df.iterrows():
        w = pesos_norm.iloc[idx]
        d_ini = row["Fecha Inicio"]
        d_fin = row["Fecha Término"]
        dur_dias = (d_fin - d_ini).days + 1

        i_ini = mapa_idx[d_ini]
        i_fin = mapa_idx[d_fin]
        plan_diario[i_ini : i_fin + 1] += w / dur_dias

        if fecha_corte is not None and row["Avance Real (%)"] > 0:
            ev = w * (row["Avance Real (%)"] / 100.0)
            if d_ini <= fecha_corte:
                d_eff = min(d_fin, fecha_corte)
                dur_eff = (d_eff - d_ini).days + 1
                i_eff = mapa_idx[d_eff]
                real_diario[i_ini : i_eff + 1] += ev / dur_eff
            else:
                i_c = mapa_idx[fecha_corte]
                real_diario[i_c] += ev

    plan_acum = np.cumsum(plan_diario)
    real_acum = np.cumsum(real_diario)

    # Agrupación semanal para barras de carga incremental
    serie_plan = pd.Series(plan_diario, index=fechas)
    carga_semanal = serie_plan.resample("W-MON", label="left", closed="left").sum()
    carga_semanal = carga_semanal[carga_semanal > 0]

    return fechas, plan_acum, real_acum, carga_semanal, mapa_idx


def configurar_eje_fechas(ax, f_min: dt.date, f_max: dt.date, densidad: str, margen_der_dias: int = 0):
    total_dias = max((f_max - f_min).days, 1)
    ax.set_xlim(
        mdates.date2num(f_min - dt.timedelta(days=2)),
        mdates.date2num(f_max + dt.timedelta(days=margen_der_dias)),
    )

    if densidad == "Semanal":
        locator = mdates.WeekdayLocator(byweekday=mdates.MO, interval=1)
    elif densidad == "Quincenal":
        locator = mdates.WeekdayLocator(byweekday=mdates.MO, interval=2)
    elif densidad == "Mensual":
        locator = mdates.MonthLocator(interval=1)
    else:
        if total_dias <= 45:
            locator = mdates.WeekdayLocator(byweekday=mdates.MO, interval=1)
        elif total_dias <= 130:
            locator = mdates.WeekdayLocator(byweekday=mdates.MO, interval=2)
        else:
            locator = mdates.MonthLocator(interval=1)

    ax.xaxis.set_major_locator(locator)
    ax.xaxis.set_major_formatter(FuncFormatter(fmt_fecha_eje))
    plt.setp(ax.get_xticklabels(), rotation=30, ha="right", fontsize=8.5, color="#475569")


def mapa_colores_fases(df: pd.DataFrame) -> dict:
    fases_unicas = list(dict.fromkeys(df["Fase"].tolist()))
    return {fase: PALETA_FASES[i % len(PALETA_FASES)] for i, fase in enumerate(fases_unicas)}


def dibujar_gantt(
    ax,
    df: pd.DataFrame,
    f_min: dt.date,
    f_max: dt.date,
    fecha_corte: dt.date | None,
    titulo: str,
    mostrar_resp: bool,
    densidad_fechas: str,
):
    colores = mapa_colores_fases(df)
    y_pos = np.arange(len(df))
    total_dias = max((f_max - f_min).days, 1)
    pad_texto = max(1.2, total_dias * 0.012)

    for i, row in df.iterrows():
        color = colores[row["Fase"]]
        left = mdates.date2num(row["Fecha Inicio"])
        dur = row["Días"]
        avance_w = dur * (row["Avance Real (%)"] / 100.0)

        ax.barh(i, dur, left=left, height=0.58, color=color, alpha=0.28, edgecolor=color, linewidth=1.1)
        if avance_w > 0:
            ax.barh(i, avance_w, left=left, height=0.58, color=color, alpha=0.92, edgecolor=color, linewidth=0.8)

        rango_str = f"{fmt_fecha_corta(row['Fecha Inicio'])} – {fmt_fecha_corta(row['Fecha Término'])}"
        etiqueta = f"{rango_str} | {row['Avance Real (%)']:.0f}%"
        if mostrar_resp and row["Responsable"]:
            etiqueta += f" ({row['Responsable']})"

        ax.text(
            left + dur + pad_texto,
            i,
            etiqueta,
            va="center",
            ha="left",
            fontsize=8,
            color="#1E293B",
        )

    if fecha_corte is not None:
        x_corte = mdates.date2num(fecha_corte)
        ax.axvline(x_corte, color="#DC2626", linestyle="--", linewidth=1.6, zorder=5)
        ax.text(
            x_corte,
            -0.72,
            f"Corte: {fmt_fecha_corta(fecha_corte)}",
            color="#DC2626",
            fontsize=8.5,
            fontweight="bold",
            ha="center",
            va="bottom",
        )

    ax.set_yticks(y_pos)
    ax.set_yticklabels(df["Actividad"], fontsize=8.5, color="#0F172A")
    ax.invert_yaxis()

    margen_der = int(max(18, total_dias * 0.28))
    configurar_eje_fechas(ax, f_min, f_max, densidad_fechas, margen_der_dias=margen_der)
    ax.xaxis.grid(True, linestyle=":", alpha=0.55, color="#94A3B8")
    ax.set_axisbelow(True)

    for spine in ["top", "right"]:
        ax.spines[spine].set_visible(False)
    ax.spines["left"].set_color("#CBD5E1")
    ax.spines["bottom"].set_color("#CBD5E1")

    handles = [mpatches.Patch(color=c, label=f) for f, c in colores.items()]
    ax.legend(
        handles=handles,
        loc="upper center",
        bbox_to_anchor=(0.5, 1.11),
        ncol=min(len(handles), 3),
        frameon=False,
        fontsize=8.5,
    )
    ax.set_title(titulo, fontsize=13, fontweight="bold", color="#0F2942", pad=36, loc="left")


def dibujar_curva_s(
    ax,
    fechas,
    plan_acum,
    real_acum,
    carga_semanal,
    mapa_idx,
    f_min: dt.date,
    f_max: dt.date,
    fecha_corte: dt.date | None,
    titulo: str,
    mostrar_barras: bool,
    mostrar_kpi_box: bool,
    densidad_fechas: str,
):
    x_fechas = mdates.date2num(fechas.to_pydatetime())

    if mostrar_barras and not carga_semanal.empty:
        ax2 = ax.twinx()
        x_bar = mdates.date2num(carga_semanal.index.to_pydatetime()) + 3.0
        ax2.bar(x_bar, carga_semanal.values, width=5.0, color="#94A3B8", alpha=0.22)
        ax2.set_ylim(0, max(carga_semanal.max() * 3.0, 10))
        ax2.set_ylabel("Carga semanal (%)", fontsize=8.5, color="#64748B")
        ax2.tick_params(axis="y", labelsize=8, colors="#64748B")
        ax2.spines["top"].set_visible(False)
        ax2.spines["right"].set_color("#CBD5E1")

    ax.plot(x_fechas, plan_acum, color="#0F2942", linewidth=2.6, label="Planificado Acumulado (%)", zorder=4)
    ax.fill_between(x_fechas, plan_acum, color="#0F2942", alpha=0.06)

    # Puntos de referencia mensuales/equidistantes en la curva planificada
    n_pts = len(fechas)
    indices_hitos = np.linspace(0, n_pts - 1, min(8, n_pts), dtype=int)[1:]
    for idx_h in indices_hitos:
        ax.scatter(x_fechas[idx_h], plan_acum[idx_h], color="#0F2942", s=26, zorder=5)
        ax.annotate(
            f"{plan_acum[idx_h]:.0f}%",
            (x_fechas[idx_h], plan_acum[idx_h]),
            textcoords="offset points",
            xytext=(0, 8),
            ha="center",
            fontsize=8,
            color="#0F2942",
            fontweight="bold",
        )

    if fecha_corte is not None and fecha_corte in mapa_idx:
        idx_corte = mapa_idx[fecha_corte]
        plan_corte = plan_acum[idx_corte]
        real_corte = real_acum[idx_corte]
        color_real = "#0D9488" if real_corte >= plan_corte - 0.5 else "#DC2626"

        ax.plot(
            x_fechas[: idx_corte + 1],
            real_acum[: idx_corte + 1],
            color=color_real,
            linewidth=2.8,
            label="Real Acumulado (%)",
            zorder=5,
        )
        ax.scatter(x_fechas[idx_corte], real_corte, color=color_real, marker="s", s=42, zorder=6)
        ax.axvline(x_fechas[idx_corte], color="#DC2626", linestyle="--", linewidth=1.4, alpha=0.8)
        ax.annotate(
            f"Real ({fmt_fecha_corta(fecha_corte)}): {real_corte:.1f}%",
            (x_fechas[idx_corte], real_corte),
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
                f"Corte: {fmt_fecha_corta(fecha_corte)} {fecha_corte.year}\n"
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

    configurar_eje_fechas(ax, f_min, f_max, densidad_fechas, margen_der_dias=6)
    ax.set_ylim(0, 112)
    ax.set_ylabel("Avance Acumulado (%)", fontsize=9.5, fontweight="bold", color="#0F2942")
    ax.set_xlabel("Calendario del Proyecto", fontsize=9.5, fontweight="bold", color="#475569")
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

    usar_corte = st.checkbox("Mostrar Fecha de Corte y Avance Real", value=False)
    fecha_corte = None
    if usar_corte:
        fecha_corte = st.date_input("Fecha de Corte", value=dt.date(2027, 1, 15))

    densidad_fechas = st.selectbox(
        "Escala de fechas en eje X",
        options=["Automático", "Semanal", "Quincenal", "Mensual"],
        index=0,
    )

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
            df_cargado = pd.read_csv(archivo_csv)
            if "Fecha Inicio" in df_cargado.columns and "Fecha Término" in df_cargado.columns:
                df_cargado["Fecha Inicio"] = parsear_fecha_col(df_cargado["Fecha Inicio"])
                df_cargado["Fecha Término"] = parsear_fecha_col(df_cargado["Fecha Término"])
                st.session_state.df_gantt = df_cargado
                st.session_state.ultimo_csv = archivo_csv.name
                st.rerun()
            else:
                st.error("El CSV debe incluir las columnas 'Fecha Inicio' y 'Fecha Término' (YYYY-MM-DD).")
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

st.title("Generador de Carta Gantt y Curva S por Fechas")

st.subheader("1. Cronograma Detallado por Tarea")
df_editado = st.data_editor(
    st.session_state.df_gantt,
    key="editor_cronograma",
    num_rows="dynamic",
    use_container_width=True,
    column_config={
        "Fase": st.column_config.TextColumn(required=True),
        "Actividad": st.column_config.TextColumn(required=True, width="large"),
        "Responsable": st.column_config.TextColumn(),
        "Fecha Inicio": st.column_config.DateColumn(required=True, format="DD/MM/YYYY"),
        "Fecha Término": st.column_config.DateColumn(required=True, format="DD/MM/YYYY"),
        "Peso (%)": st.column_config.NumberColumn(min_value=0.0, max_value=100.0, step=0.5, format="%.1f%%"),
        "Avance Real (%)": st.column_config.NumberColumn(min_value=0.0, max_value=100.0, step=5.0, format="%.0f%%"),
    },
)

df_limpio, corregidas = limpiar_df(df_editado)
if df_limpio.empty:
    st.warning("Agrega al menos una actividad con fechas válidas.")
    st.stop()

if corregidas > 0:
    st.info(f"Se ajustaron {corregidas} fila(s) cuya Fecha Término era anterior a la Fecha Inicio.")

df_export_csv = df_limpio.drop(columns=["Días"]).copy()
csv_bytes = df_export_csv.to_csv(index=False).encode("utf-8-sig")
st.download_button("Descargar cronograma (.csv)", data=csv_bytes, file_name="cronograma_fechas.csv", mime="text/csv")

suma_pesos = df_limpio["Peso (%)"].sum()
if abs(suma_pesos - 100.0) > 0.1:
    st.warning(f"Los pesos suman **{suma_pesos:.1f}%** (deben sumar 100%). La Curva S se normalizó automáticamente.")

f_min = df_limpio["Fecha Inicio"].min()
f_max = df_limpio["Fecha Término"].max()
if fecha_corte is not None:
    if fecha_corte < f_min:
        st.warning("La Fecha de Corte es anterior al inicio del proyecto; no se mostrará avance real.")
        fecha_corte_eff = None
    else:
        fecha_corte_eff = fecha_corte
        f_max = max(f_max, fecha_corte_eff)
else:
    fecha_corte_eff = None

fechas, plan_acum, real_acum, carga_semanal, mapa_idx = calcular_curva_s_fechas(df_limpio, fecha_corte_eff)
duracion_total = (df_limpio["Fecha Término"].max() - f_min).days + 1

if fecha_corte_eff is not None and fecha_corte_eff in mapa_idx:
    idx_c = mapa_idx[fecha_corte_eff]
    plan_actual = plan_acum[idx_c]
    real_actual = real_acum[idx_c]
    spi = (real_actual / plan_actual) if plan_actual > 0 else 1.0
    sufijo_archivo = fecha_corte_eff.strftime("%Y%m%d")
else:
    plan_actual = 0.0
    real_actual = 0.0
    spi = None
    sufijo_archivo = "LineaBase"

c1, c2, c3, c4 = st.columns(4)
c1.metric("Horizonte", f"{fmt_fecha_corta(f_min)} → {fmt_fecha_corta(df_limpio['Fecha Término'].max())}")
c2.metric("Duración", f"{duracion_total} días ({duracion_total / 7:.1f} sem)")
c3.metric(
    "Avance Real vs Plan",
    f"{real_actual:.1f}%" if spi is not None else "Línea Base",
    delta=f"{real_actual - plan_actual:+.1f} pp" if spi is not None else None,
)
c4.metric("SPI", f"{spi:.2f}" if spi is not None else "N/A")

alto_gantt = max(5.2, len(df_limpio) * 0.42 + 2.0)

fig_gantt, ax_g = plt.subplots(figsize=(14.5, alto_gantt))
dibujar_gantt(ax_g, df_limpio, f_min, f_max, fecha_corte_eff, f"Carta Gantt — {nombre_proyecto}", mostrar_resp, densidad_fechas)
plt.tight_layout()
png_gantt = fig_a_png(fig_gantt, dpi_export, fondo_transparente)

fig_curva, ax_s = plt.subplots(figsize=(13, 5.4))
dibujar_curva_s(ax_s, fechas, plan_acum, real_acum, carga_semanal, mapa_idx, f_min, f_max, fecha_corte_eff, f"Curva S — {nombre_proyecto}", mostrar_barras_sem, mostrar_kpi_box, densidad_fechas)
plt.tight_layout()
png_curva = fig_a_png(fig_curva, dpi_export, fondo_transparente)

fig_combo, (ax_cg, ax_cs) = plt.subplots(2, 1, figsize=(14.5, alto_gantt + 5.0), gridspec_kw={"height_ratios": [1.35, 1]})
dibujar_gantt(ax_cg, df_limpio, f_min, f_max, fecha_corte_eff, f"Carta Gantt & Curva S — {nombre_proyecto}", mostrar_resp, densidad_fechas)
dibujar_curva_s(ax_cs, fechas, plan_acum, real_acum, carga_semanal, mapa_idx, f_min, f_max, fecha_corte_eff, "Curva S Acumulada (%)", mostrar_barras_sem, mostrar_kpi_box, densidad_fechas)
plt.tight_layout(h_pad=2.6)
png_combo = fig_a_png(fig_combo, dpi_export, fondo_transparente)

st.subheader("2. Exportar Imágenes para PPT")
col_b1, col_b2, col_b3 = st.columns(3)
col_b1.download_button("Descargar Gantt (PNG)", data=png_gantt, file_name=f"Gantt_{sufijo_archivo}.png", mime="image/png", use_container_width=True)
col_b2.download_button("Descargar Curva S (PNG)", data=png_curva, file_name=f"CurvaS_{sufijo_archivo}.png", mime="image/png", use_container_width=True)
col_b3.download_button("Descargar Panel Combinado (PNG)", data=png_combo, file_name=f"Panel_Gantt_CurvaS_{sufijo_archivo}.png", mime="image/png", use_container_width=True)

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
