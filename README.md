# Generador de Carta Gantt y Curva S (Streamlit)

Aplicación web en Python/Streamlit para gestionar cronogramas semanales, calcular la Curva S de avance físico (Valor Ganado y SPI) y exportar gráficos de alta resolución (hasta 400 DPI, con opción de fondo transparente) listos para presentaciones ejecutivas (PPT).

## Características
- Edición interactiva de actividades, fases, responsables, pesos y avance real.
- Cálculo automático de Curva S (Planificado vs. Real) e indicador de desempeño de cronograma (SPI).
- Exportación directa a PNG de alta resolución: Carta Gantt, Curva S y Panel Combinado.
- Importación y respaldo local en formato `.csv` (sin almacenamiento persistente en el servidor).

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
