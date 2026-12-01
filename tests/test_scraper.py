import json
from pathlib import Path

import pytest

import scraper

FIXTURE = Path(__file__).parent / "fixtures" / "bna_ejemplo.html"


def test_parse_number():
    assert scraper.parse_number("1575,00") == 1575.0
    assert scraper.parse_number("1.575,50") == 1575.5
    assert scraper.parse_number("$ 980") == 980.0
    # tabla de divisas: punto decimal y 4 decimales
    assert scraper.parse_number("1596.0000") == 1596.0
    assert scraper.parse_number("1605.5000") == 1605.5
    # solo puntos de miles
    assert scraper.parse_number("1.575") == 1575.0
    assert scraper.parse_number("1.575.000") == 1575000.0


def test_num_re_acepta_ambos_formatos():
    for s in ["1575,00", "1.575,50", "1596.0000", "980"]:
        assert scraper.NUM_RE.fullmatch(s), s


def test_parse_cotizacion_toma_billetes_y_no_divisas():
    r = scraper.parse_cotizacion(FIXTURE.read_text(encoding="utf-8"))
    assert r == {
        "fecha": "2026-11-27",
        "hora": "17:00",
        "compra": 1575.0,
        "venta": 1625.0,
        "divisa_compra": 1590.0,
        "divisa_venta": 1610.0,
        "divisa_fecha": "2026-11-26",
    }


def _tabla(fecha, compra, venta):
    return (
        f"<table><thead><tr><th>{fecha}</th><th>Compra</th><th>Venta</th></tr></thead>"
        f"<tbody><tr><td>Dolar U.S.A</td><td>{compra}</td><td>{venta}</td></tr></tbody></table>"
    )


@pytest.mark.parametrize(
    "texto, esperado",
    [
        ("1/12/2026", "2026-12-01"),   # día sin cero (caso real del 1/12/2026)
        ("5/9/2026", "2026-09-05"),    # día y mes sin cero
        ("30/11/2026", "2026-11-30"),  # formato con dos dígitos
        ("09/03/2026", "2026-03-09"),
    ],
)
def test_fechas_con_y_sin_ceros(texto, esperado):
    html = f"<div id='billetes'>{_tabla(texto, '1580,00', '1630,00')}</div>"
    assert scraper.parse_cotizacion(html)["fecha"] == esperado


def test_no_toma_fragmento_de_una_fecha_mas_larga():
    # "11/12/2026" no debe leerse como "1/12/2026"
    html = f"<div id='billetes'>{_tabla('11/12/2026', '1580,00', '1630,00')}</div>"
    assert scraper.parse_cotizacion(html)["fecha"] == "2026-12-11"


def test_parse_divisa_sin_ids_usa_segunda_tabla():
    html = "<html><body>" + _tabla("27/11/2026", "1575,00", "1625,00") + _tabla("27/11/2026", "1590,00", "1610,00") + "</body></html>"
    r = scraper.parse_cotizacion(html)
    assert (r["compra"], r["venta"]) == (1575.0, 1625.0)
    assert (r["divisa_compra"], r["divisa_venta"]) == (1590.0, 1610.0)


def test_parse_sin_divisa_guarda_solo_billete():
    r = scraper.parse_cotizacion("<html><body>" + _tabla("27/11/2026", "1575,00", "1625,00") + "</body></html>")
    assert "divisa_compra" not in r and r["venta"] == 1625.0


def test_cambio_en_divisa_cuenta_como_registro_nuevo():
    base = {"fecha": "2026-11-27", "hora": "17:00", "compra": 1575.0, "venta": 1625.0}
    hist: list[dict] = []
    assert scraper.agregar(hist, {**base, "divisa_compra": 1590.0, "divisa_venta": 1610.0})
    assert scraper.agregar(hist, {**base, "divisa_compra": 1591.0, "divisa_venta": 1610.0})


def test_parse_sin_tabla_levanta_error():
    with pytest.raises(scraper.ParseError):
        scraper.parse_cotizacion("<html><body><p>mantenimiento</p></body></html>")


def test_parse_sin_fecha_levanta_error():
    html = "<div id='billetes'><table><tr><td>Dolar U.S.A</td><td>1500,00</td><td>1550,00</td></tr></table></div>"
    with pytest.raises(scraper.ParseError):
        scraper.parse_cotizacion(html)


def test_agregar_evita_duplicados():
    reg = {"fecha": "2026-11-27", "hora": "17:00", "compra": 1575.0, "venta": 1625.0}
    hist: list[dict] = []
    assert scraper.agregar(hist, dict(reg)) is True
    assert scraper.agregar(hist, dict(reg)) is False
    assert scraper.agregar(hist, {**reg, "venta": 1630.0}) is True
    assert len(hist) == 2


def test_guardar_crea_historial_y_latest(tmp_path):
    reg = {"fecha": "2026-11-27", "hora": "17:00", "compra": 1575.0, "venta": 1625.0}
    assert scraper.guardar(dict(reg), tmp_path) is True
    assert scraper.guardar(dict(reg), tmp_path) is False
    hist = json.loads((tmp_path / "cotizaciones.json").read_text(encoding="utf-8"))
    latest = json.loads((tmp_path / "latest.json").read_text(encoding="utf-8"))
    assert len(hist) == 1 and latest["venta"] == 1625.0


def test_main_offline(tmp_path, monkeypatch):
    monkeypatch.setattr(scraper, "DATA_DIR", tmp_path)
    assert scraper.main(["--html", str(FIXTURE)]) == 0
    assert (tmp_path / "latest.json").exists()
    # segunda corrida con la misma cotización: no duplica
    assert scraper.main(["--html", str(FIXTURE)]) == 0
    hist = json.loads((tmp_path / "cotizaciones.json").read_text(encoding="utf-8"))
    assert len(hist) == 1
