# Generador de Carta Gantt y Curva S por Fechas (Streamlit)

Aplicación web en Python/Streamlit para gestionar cronogramas detallados con fechas reales de calendario (`Fecha Inicio` a `Fecha Término`), calcular la Curva S de avance físico (Planificado vs. Real y SPI) y exportar gráficos de alta resolución (hasta 400 DPI) listos para presentaciones ejecutivas (PPT).

## Características
- Cronograma basado en fechas exactas (`DD/MM/YYYY`), no en números de semana genéricos.
- Cálculo diario de la Curva S acumulada (Valor Ganado e indicador SPI) con selector de fecha de corte.
- Modo Línea Base (Kick-off) ocultando la fecha de corte o modo Seguimiento Activo.
- Exportación directa a PNG de alta resolución (Carta Gantt, Curva S y Panel Combinado) con opción de fondo transparente.
- Importación y respaldo local en `.csv` (compatible con Excel en UTF-8).

## Ejecución local
```bash
python3 -m venv .venv
source .venv/bin/activate  # En Windows: .venv\Scripts\Activate.ps1
pip install -r requirements.txt
streamlit run app.py
```

## Despliegue en Streamlit Community Cloud
1. Sube este repositorio a GitHub.
2. Ingresa a [share.streamlit.io](https://share.streamlit.io) y crea una nueva app apuntando a `app.py`.
3. Importa tus cronogramas reales únicamente en sesión mediante el botón **Cargar cronograma (.csv)**.
