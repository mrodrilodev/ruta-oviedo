from ruta_oviedo.mapa import dibujar_mapa
from ruta_oviedo.modelos import Punto, Tramo


def test_mapa_se_genera_y_escapa_html(tmp_path):
    malicioso = "<script>alert(1)</script>"
    ruta = [
        Punto("Almacén", 43.36, -5.85),
        Punto(malicioso, 43.37, -5.84),
        Punto("Almacén", 43.36, -5.85),
    ]
    tramos = [
        Tramo([(43.36, -5.85), (43.37, -5.84)], 90, 800),
        Tramo([(43.37, -5.84), (43.36, -5.85)], 80, 750),
    ]
    salida = tmp_path / "mapa.html"

    dibujar_mapa(ruta, tramos, salida)

    contenido = salida.read_text(encoding="utf-8")
    assert "<script>alert(1)</script>" not in contenido
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in contenido
    assert "leaflet.textpath" in contenido  # flechas de dirección
    assert contenido.count('"iconAnchor": [13, 13]') == 2  # un marcador por parada
