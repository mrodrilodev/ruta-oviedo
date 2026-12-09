import json

import requests

from ruta_oviedo.cli import main


def escribir_puntos(tmp_path):
    archivo = tmp_path / "puntos.json"
    archivo.write_text(
        json.dumps(
            [
                {"nombre": "Almacén", "lat": 43.3663, "lon": -5.8548},
                {"nombre": "Uría", "lat": 43.3638, "lon": -5.8495},
                {"nombre": "Escandalera", "lat": 43.3624, "lon": -5.8475},
                {"nombre": "Catedral", "lat": 43.3625, "lon": -5.8431},
            ]
        ),
        encoding="utf-8",
    )
    return archivo


def test_flujo_completo(falso_osrm, tmp_path, capsys):
    mapa, resultado = tmp_path / "mapa.html", tmp_path / "res.json"
    codigo = main(
        [
            "--puntos", str(escribir_puntos(tmp_path)),
            "--salida", str(mapa),
            "--json", str(resultado),
            "--cache-dir", str(tmp_path / "cache"),
        ]
    )  # fmt: skip
    salida = capsys.readouterr().out

    assert codigo == 0
    assert mapa.exists() and resultado.exists()
    assert "Orden óptimo de reparto" in salida
    assert "fuerza bruta" in salida
    assert json.loads(resultado.read_text(encoding="utf-8"))["paradas"][0]["nombre"] == "Almacén"


def test_archivo_de_puntos_inexistente(tmp_path, capsys):
    codigo = main(["--puntos", str(tmp_path / "no_existe.json")])
    assert codigo == 1
    assert "Error:" in capsys.readouterr().err


def test_osrm_caido(falso_osrm, tmp_path, capsys):
    falso_osrm.excepcion = requests.ConnectionError("sin red")
    codigo = main(["--puntos", str(escribir_puntos(tmp_path)), "--sin-cache"])
    assert codigo == 1
    assert "OSRM" in capsys.readouterr().err
