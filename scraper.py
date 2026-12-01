"""Scraper de la cotización de billetes (Dólar U.S.A) del Banco Nación Argentina.

Descarga https://www.bna.com.ar/Personas, extrae compra/venta, fecha y hora de
actualización, y las agrega a un historial JSON que consume la página pública
(docs/index.html). Opcionalmente también escribe en Google Sheets.

Uso:
    python scraper.py                      # descarga la página real
    python scraper.py --html pagina.html   # prueba offline con un HTML guardado
"""
from __future__ import annotations

import argparse
import json
import logging
import os
import re
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import requests
from bs4 import BeautifulSoup

try:  # .env es opcional: en GitHub Actions se usan variables de entorno / secrets
    from dotenv import load_dotenv

    load_dotenv()
except ImportError:  # pragma: no cover
    pass

log = logging.getLogger("bna")

BNA_URL = os.getenv("BNA_URL", "https://www.bna.com.ar/Personas")
DATA_DIR = Path(os.getenv("DATA_DIR", "docs/data"))
HISTORY_FILE = "cotizaciones.json"
LATEST_FILE = "latest.json"
USER_AGENT = os.getenv(
    "USER_AGENT",
    "Mozilla/5.0 (compatible; bna-cotizacion/1.0; +https://github.com/)",
)

DOLAR_RE = re.compile(r"d[oó]lar\s*u\.?\s*s\.?\s*a", re.IGNORECASE)
NUM_RE = re.compile(r"\d{1,3}(?:\.\d{3})+(?:,\d+)?|\d+(?:[.,]\d+)?")
# El BNA escribe la fecha sin ceros a la izquierda los primeros días/meses: "1/12/2026", "5/9/2026"
FECHA_RE = re.compile(r"(?<!\d)(\d{1,2})/(\d{1,2})/(\d{4})(?!\d)")
HORA_RE = re.compile(r"Hora\s+Actualizaci[oó]n:\s*(\d{1,2}:\d{2})", re.IGNORECASE)


class ParseError(Exception):
    """La página cambió o no contiene la cotización esperada."""


# --------------------------------------------------------------------------- #
# Descarga
# --------------------------------------------------------------------------- #
def fetch_html(url: str = BNA_URL, intentos: int = 3, espera: float = 5.0) -> str:
    ultimo_error: Exception | None = None
    for intento in range(1, intentos + 1):
        try:
            log.info("Descargando %s (intento %d/%d)", url, intento, intentos)
            resp = requests.get(url, headers={"User-Agent": USER_AGENT}, timeout=30)
            resp.raise_for_status()
            return resp.text
        except requests.RequestException as exc:
            ultimo_error = exc
            log.warning("Falló la descarga: %s", exc)
            if intento < intentos:
                time.sleep(espera * intento)
    raise RuntimeError(f"No se pudo descargar {url}") from ultimo_error


# --------------------------------------------------------------------------- #
# Parseo
# --------------------------------------------------------------------------- #
def parse_number(texto: str) -> float:
    """'1575,00' -> 1575.0 ; '1.575,50' -> 1575.5 ; '1596.0000' -> 1596.0"""
    t = texto.strip().replace("$", "").replace(" ", "")
    if "," in t:  # formato argentino: punto de miles, coma decimal
        t = t.replace(".", "").replace(",", ".")
    elif t.count(".") == 1 and len(t.split(".")[1]) != 3:
        pass  # punto decimal (la tabla de divisas trae 4 decimales: 1596.0000)
    else:
        t = t.replace(".", "")  # solo puntos de miles: 1.575 o 1.575.000
    return float(t)


def _filas_dolar(tablas):
    """Itera (tabla, compra, venta) por la fila 'Dolar U.S.A' de cada tabla."""
    for tabla in tablas:
        for fila in tabla.find_all("tr"):
            celdas = [c.get_text(" ", strip=True) for c in fila.find_all(["td", "th"])]
            if not celdas or not DOLAR_RE.match(celdas[0]):
                continue
            numeros = [c for c in celdas[1:] if NUM_RE.fullmatch(c)]
            if len(numeros) >= 2:
                yield tabla, parse_number(numeros[0]), parse_number(numeros[1])
                break  # una fila por tabla


def parse_cotizacion(html: str) -> dict:
    """Extrae la cotización del dólar.

    Devuelve {'fecha': 'AAAA-MM-DD', 'hora': 'HH:MM', 'compra', 'venta'} (billete) y,
    si la página la trae, 'divisa_compra' y 'divisa_venta'.
    """
    soup = BeautifulSoup(html, "html.parser")
    cont_billetes = soup.find(id="billetes")
    cont_divisas = soup.find(id="divisas")
    todas = soup.find_all("table")

    tablas_billetes = cont_billetes.find_all("table") if cont_billetes else todas
    encontrado = next(_filas_dolar(tablas_billetes), None)
    if not encontrado:
        raise ParseError("No encontré la fila 'Dolar U.S.A' en la tabla de billetes")

    tabla, compra, venta = encontrado
    zona = cont_billetes or soup
    fecha = _buscar_fecha(tabla) or _buscar_fecha(zona)
    if not fecha:
        raise ParseError("Encontré el dólar pero no la fecha de la cotización")
    m_hora = HORA_RE.search(zona.get_text(" ", strip=True)) or HORA_RE.search(
        soup.get_text(" ", strip=True)
    )
    hora = m_hora.group(1).zfill(5) if m_hora else None
    registro = {"fecha": fecha, "hora": hora, "compra": compra, "venta": venta}

    # Divisa: opcional. Sin contenedor propio, se toma la segunda tabla con el dólar.
    if cont_divisas:
        divisa = next(_filas_dolar(cont_divisas.find_all("table")), None)
    else:
        filas = list(_filas_dolar(todas))
        divisa = filas[1] if len(filas) > 1 else None
    if divisa:
        registro["divisa_compra"], registro["divisa_venta"] = divisa[1], divisa[2]
        # La tabla de divisas puede traer su propia fecha (distinta de la del billete)
        registro["divisa_fecha"] = _buscar_fecha(divisa[0]) or fecha
    else:
        log.warning("No encontré la cotización de divisa; se guarda solo billete")
    return registro


def _buscar_fecha(nodo) -> str | None:
    m = FECHA_RE.search(nodo.get_text(" ", strip=True))
    if not m:
        return None
    dd, mm, aaaa = m.groups()
    return f"{aaaa}-{mm.zfill(2)}-{dd.zfill(2)}"


# --------------------------------------------------------------------------- #
# Almacenamiento
# --------------------------------------------------------------------------- #
def load_history(path: Path) -> list[dict]:
    if not path.exists():
        return []
    return json.loads(path.read_text(encoding="utf-8"))


def agregar(historial: list[dict], registro: dict) -> bool:
    """Agrega el registro si es distinto del último. Devuelve True si agregó."""
    if historial:
        ult = historial[-1]
        clave = ("fecha", "hora", "compra", "venta", "divisa_compra", "divisa_venta", "divisa_fecha")
        if all(ult.get(k) == registro.get(k) for k in clave):
            return False
    historial.append(registro)
    return True


def guardar(registro: dict, data_dir: Path | None = None) -> bool:
    data_dir = data_dir or DATA_DIR
    data_dir.mkdir(parents=True, exist_ok=True)
    ruta = data_dir / HISTORY_FILE
    historial = load_history(ruta)
    nuevo = agregar(historial, registro)
    if nuevo:
        ruta.write_text(
            json.dumps(historial, ensure_ascii=False, indent=1) + "\n", encoding="utf-8"
        )
        (data_dir / LATEST_FILE).write_text(
            json.dumps(registro, ensure_ascii=False, indent=1) + "\n", encoding="utf-8"
        )
    return nuevo


def subir_a_sheets(registro: dict) -> None:
    """Opcional: solo corre si hay GOOGLE_SHEETS_ID y GOOGLE_CREDENTIALS_JSON."""
    sheet_id = os.getenv("GOOGLE_SHEETS_ID")
    creds = os.getenv("GOOGLE_CREDENTIALS_JSON")
    if not (sheet_id and creds):
        log.debug("Google Sheets no configurado; se omite")
        return
    import gspread  # import tardío: solo hace falta si se usa

    gc = gspread.service_account_from_dict(json.loads(creds))
    hoja = gc.open_by_key(sheet_id).sheet1
    hoja.append_row(
        [
            registro["fecha"],
            registro["hora"],
            registro["compra"],
            registro["venta"],
            registro["capturado_utc"],
        ],
        value_input_option="USER_ENTERED",
    )
    log.info("Fila agregada a Google Sheets")


# --------------------------------------------------------------------------- #
# Entrada principal
# --------------------------------------------------------------------------- #
def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--html", help="usar un HTML local en lugar de descargar")
    args = ap.parse_args(argv)

    logging.basicConfig(
        level=os.getenv("LOG_LEVEL", "INFO"),
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )

    try:
        html = Path(args.html).read_text(encoding="utf-8") if args.html else fetch_html()
        registro = parse_cotizacion(html)
    except ParseError as exc:
        log.error("La estructura de la página cambió: %s", exc)
        return 2
    except RuntimeError as exc:
        log.error("%s", exc)
        return 1

    registro["capturado_utc"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    log.info(
        "Dólar BNA %s %s: billete %.2f/%.2f · divisa %s/%s",
        registro["fecha"],
        registro["hora"],
        registro["compra"],
        registro["venta"],
        registro.get("divisa_compra"),
        registro.get("divisa_venta"),
    )

    if guardar(registro):
        log.info("Historial actualizado en %s", DATA_DIR)
        try:
            subir_a_sheets(registro)
        except Exception:  # Sheets es accesorio: no debe romper la publicación
            log.exception("No se pudo escribir en Google Sheets")
    else:
        log.info("Sin cambios respecto de la última cotización")
    return 0


if __name__ == "__main__":
    sys.exit(main())
