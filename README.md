# Dólar Banco Nación · cotización, conversor e historial

[![Actualizar cotización](https://github.com/aldanaaviila/scraper-bna/actions/workflows/actualizar.yml/badge.svg)](https://github.com/aldanaaviila/scraper-bna/actions/workflows/actualizar.yml)

Una página web gratuita que muestra la cotización del dólar del **Banco Nación (BNA)**, la guarda día a día y ofrece herramientas pensadas para quienes trabajan en **contabilidad y administración**: conversor, resumen por período, cierres de mes y descarga a Excel.

🔗 **Probala acá:** https://aldanaaviila.github.io/scraper-bna/

> Los datos son informativos y no oficiales. Antes de usarlos en un documento contable o fiscal, confirmá la cotización con el banco.

---

## ¿Qué podés hacer?

| Pestaña | Para qué sirve |
|---|---|
| **Hoy** | Ver la cotización más reciente (compra y venta), cuánto cambió respecto del día anterior y un gráfico de los últimos 30 días. |
| **Convertir** | Pasar dólares a pesos o pesos a dólares en la fecha que elijas. Muestra la cuenta paso a paso. Si ese día no hubo cotización (fin de semana o feriado), usa la del último día hábil anterior. |
| **Historial** | Elegir un período (con atajos: últimos 7 días, 30 días, este mes, mes anterior) y ver promedios, máximo, mínimo, variación y la tabla día por día. |
| **Cierres de mes** | Ver la última cotización de cada mes y el promedio mensual. |
| **Ayuda** | Glosario (compra, venta, billete, divisa, día hábil) y preguntas frecuentes para quien recién empieza. |

Además:

- Podés alternar entre **dólar billete** (efectivo) y **dólar divisa** (operaciones por cuenta). La divisa tiene su propia fecha, que puede ser anterior a la del billete.
- Podés **descargar el historial en CSV**, con separador `;` y coma decimal, listo para abrir en Excel en español.
- Funciona bien en celular y no necesita crear una cuenta.

---

## ¿Cómo funciona?

Todo corre gratis con herramientas de GitHub, sin servidor ni base de datos:

```
GitHub Actions ──► scraper.py ──► docs/data/cotizaciones.json ──► GitHub Pages (docs/index.html)
 (cada 30 min,      descarga       historial versionado             la página lee el JSON
  en horario         y parsea       en el propio repo                y lo muestra
  bancario)          la página
```

1. **GitHub Actions** ejecuta `scraper.py` cada 30 minutos, de lunes a viernes en horario bancario (hora Argentina).
2. El scraper descarga la página pública del BNA, extrae compra y venta de billete y de divisa, y las agrega al historial **solo si cambiaron** respecto de la última cotización guardada.
3. El workflow hace un commit con el historial actualizado.
4. **GitHub Pages** publica la carpeta `docs/`. La página (HTML + JavaScript, sin dependencias) lee el JSON y arma todo en el navegador.

### Tecnologías

- **Python 3.12** con `requests` y `BeautifulSoup` para el scraping.
- **pytest** para los tests.
- **HTML, CSS y JavaScript** sin librerías externas para la página.
- **GitHub Actions** y **GitHub Pages** para la automatización y la publicación.
- Opcional: **Google Sheets** (`gspread`) para guardar además cada fila en una planilla.

---

## Estructura del proyecto

```
.
├── scraper.py                    # descarga, parseo y guardado del historial
├── requirements.txt              # dependencias de Python
├── tests/                        # tests con pytest y un HTML de ejemplo
├── docs/
│   ├── index.html                # la página pública
│   └── data/cotizaciones.json    # historial (lo actualiza el workflow)
└── .github/workflows/
    └── actualizar.yml            # automatización con GitHub Actions
```

### Formato de los datos

Cada registro de `docs/data/cotizaciones.json` tiene esta forma:

```json
{
  "fecha": "2026-11-30",
  "hora": "17:00",
  "compra": 1580.0,
  "venta": 1630.0,
  "divisa_compra": 1601.0,
  "divisa_venta": 1610.0,
  "divisa_fecha": "2026-11-27",
  "capturado_utc": "2026-11-30T22:05:29+00:00"
}
```

Los campos de divisa son opcionales: si la página no los trae, se guarda solo el billete.

---

## Probarlo en tu computadora

```bash
git clone https://github.com/aldanaaviila/scraper-bna.git
cd scraper-bna
pip install -r requirements.txt

python -m pytest -q              # correr los tests
python scraper.py                # descargar la cotización y actualizar docs/data/
python -m http.server -d docs 8000   # ver la página en http://localhost:8000
```

Para probar sin conexión: `python scraper.py --html tests/fixtures/bna_ejemplo.html` (el archivo de ejemplo tiene valores inventados).

### Variables de entorno (opcionales)

| Variable | Para qué sirve |
|---|---|
| `LOG_LEVEL` | Nivel de logs (`INFO` por defecto). |
| `BNA_URL` | Cambiar la dirección de donde se descarga la cotización. |
| `DATA_DIR` | Carpeta donde se guarda el historial (`docs/data` por defecto). |
| `GOOGLE_SHEETS_ID` y `GOOGLE_CREDENTIALS_JSON` | Escribir además cada fila en Google Sheets. Sin ellas, se omite. |

Podés copiar `.env.example` a `.env` para usarlas en tu máquina. **Nunca subas credenciales al repositorio.**

---

## Crear tu propia copia

1. Hacé un *fork* del repositorio, o subí el código a uno nuevo y **público** (GitHub Pages gratis lo requiere).
2. En **Settings → Actions → General → Workflow permissions**, elegí *Read and write permissions*.
3. En **Settings → Pages**, elegí *Deploy from a branch*, rama `main` y carpeta `/docs`.
4. En **Actions → Actualizar cotización**, tocá **Run workflow** para la primera corrida.
5. Tu página queda en `https://TU_USUARIO.github.io/NOMBRE_DEL_REPO/`. Acordate de cambiar el link del pie en `docs/index.html`.

---

## Limitaciones

- Si el BNA cambia el HTML de su página, el scraper falla con un mensaje claro y el workflow queda en rojo. Hay que ajustar el parser en `scraper.py`.
- GitHub puede demorar o saltear algunas ejecuciones programadas, y pausa los workflows con cron si el repositorio pasa 60 días sin actividad (se reactivan desde la pestaña Actions).
- El historial empieza el día de la primera corrida: no incluye cotizaciones anteriores.
- Este proyecto no está afiliado al Banco de la Nación Argentina.

---

## Autora

Proyecto personal de **Aldana Avila**, estudiante de Desarrollo de Software con trayectoria en análisis de datos. Las sugerencias y mejoras son bienvenidas: abrí un *issue* o un *pull request*.
