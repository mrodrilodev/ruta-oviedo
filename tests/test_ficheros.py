import json

import pytest

from ruta_oviedo.ficheros import cargar_puntos, exportar_resultado
from ruta_oviedo.modelos import DatosInvalidos, Solucion, Tramo


def escribir(tmp_path, contenido) -> str:
    archivo = tmp_path / "puntos.json"
    archivo.write_text(
        contenido if isinstance(contenido, str) else json.dumps(contenido), encoding="utf-8"
    )
    return archivo


VALIDOS = [
    {"nombre": "A", "lat": 43.36, "lon": -5.85},
    {"nombre": "B", "lat": 43.37, "lon": -5.84},
    {"nombre": "C", "lat": 43.35, "lon": -5.86},
]


def test_carga_correcta(tmp_path):
    puntos = cargar_puntos(escribir(tmp_path, VALIDOS))
    assert [p.nombre for p in puntos] == ["A", "B", "C"]


def test_archivo_inexistente(tmp_path):
    with pytest.raises(DatosInvalidos, match="No existe"):
        cargar_puntos(tmp_path / "nada.json")


def test_json_invalido(tmp_path):
    with pytest.raises(DatosInvalidos, match="JSON"):
        cargar_puntos(escribir(tmp_path, "{no es json"))


def test_faltan_campos(tmp_path):
    with pytest.raises(DatosInvalidos, match="nombre"):
        cargar_puntos(escribir(tmp_path, [{"nombre": "A", "lat": 1}] * 3))


def test_coordenadas_fuera_de_rango(tmp_path):
    malos = [*VALIDOS[:2], {"nombre": "X", "lat": 95, "lon": 0}]
    with pytest.raises(DatosInvalidos, match="fuera de rango"):
        cargar_puntos(escribir(tmp_path, malos))


def test_pocos_puntos(tmp_path):
    with pytest.raises(DatosInvalidos, match="al menos 3"):
        cargar_puntos(escribir(tmp_path, VALIDOS[:2]))


def test_exportar_resultado(tmp_path, puntos):
    ruta = [*puntos, puntos[0]]
    tramos = [Tramo([(0.0, 0.0), (1.0, 1.0)], 60.0, 500.0) for _ in range(len(ruta) - 1)]
    solucion = Solucion(orden=[0, 1, 2, 3, 0], coste_s=240, coste_original_s=300, metodo="test")
    destino = tmp_path / "res.json"

    exportar_resultado(destino, ruta, tramos, solucion)

    datos = json.loads(destino.read_text(encoding="utf-8"))
    assert datos["tiempo_total_s"] == 240
    assert datos["ahorro_pct"] == 20.0
    assert len(datos["paradas"]) == 5
    assert datos["tramos"][0] == {
        "desde": "Almacén",
        "hasta": "Parada 1",
        "duracion_s": 60.0,
        "distancia_m": 500.0,
    }
