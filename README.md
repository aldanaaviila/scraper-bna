# Cotización dólar billete · Banco Nación

Scraper en Python que registra la cotización del dólar billete del Banco Nación (BNA) y la publica en una página web gratuita, con gráfico, historial y consulta por fecha.

**Qué incluye la página (pensada para quienes trabajan en contabilidad):**

- Cotización **billete y divisa** (selector arriba).
- **Cotización por fecha**: si ese día no hubo (fin de semana o feriado), muestra la del último día hábil anterior.
- **Conversor** de USD a pesos con compra o venta, para la fecha elegida.
- **Resumen de un período**: promedios, máximo, mínimo y variación.
- **Cierres de mes**: última cotización y promedio de cada mes.
- **Descarga en CSV** del período y de los cierres mensuales, listo para Excel en español.

**Cómo funciona (todo gratis):**

1. **GitHub Actions** corre `scraper.py` cada 30 minutos en horario bancario.
2. El scraper guarda el historial en `docs/data/cotizaciones.json`.
3. **GitHub Pages** sirve `docs/index.html`, que lee ese JSON. No hay servidor ni base de datos.

## Probarlo en tu máquina

```bash
pip install -r requirements.txt
python -m pytest -q          # tests
python scraper.py            # descarga la cotización y actualiza docs/data/
python -m http.server -d docs 8000   # abrí http://localhost:8000
```

Para probar sin red: `python scraper.py --html tests/fixtures/bna_ejemplo.html` (el fixture tiene valores inventados).

## Publicarlo

1. Subí el proyecto a un repositorio público de GitHub.
2. En **Settings → Pages**, elegí *Deploy from a branch*, rama `main`, carpeta `/docs`.
3. En **Actions**, abrí "Actualizar cotización" y tocá **Run workflow** para la primera corrida.
4. Tu página queda en `https://TU_USUARIO.github.io/bna-cotizacion/`.
5. Reemplazá `TU_USUARIO` en el link del footer de `docs/index.html`.

## Google Sheets (opcional)

Si además querés cada fila en una planilla, agregá dos *secrets* en el repo: `GOOGLE_SHEETS_ID` y `GOOGLE_CREDENTIALS_JSON` (el JSON de la cuenta de servicio, compartida como editora de la planilla). Sin esos secrets, el paso se omite. **Nunca subas el JSON de credenciales al repo.**

## Estructura

```
scraper.py                   descarga, parseo, historial, Sheets opcional
tests/                       pytest + fixture HTML
docs/index.html              página pública (HTML + JS, sin dependencias)
docs/data/cotizaciones.json  historial (lo actualiza el workflow)
.github/workflows/           cron de GitHub Actions
```

## Limitaciones

- Si el BNA cambia el HTML de su página, el scraper falla con un error claro (código de salida 2) y el workflow queda en rojo.
- GitHub puede demorar o saltear ejecuciones programadas, y pausa los workflows con cron si el repo pasa 60 días sin actividad (se reactivan desde Actions).
- La divisa se toma de la tabla de divisas del BNA; si la página no la trae, se guarda solo el billete y se registra una advertencia. Los días anteriores a que se sumó la divisa quedan sin ese dato.
- Datos informativos y no oficiales: antes de usarlos en un documento contable o fiscal, confirmá la cotización y el criterio aplicable.
