import pytest
import requests

from ruta_oviedo import osrm
from ruta_oviedo.modelos import DatosInvalidos, ErrorOSRM, Punto, RutaImposible

from .conftest import Respuesta


def test_matriz_se_parsea_y_redondea(falso_osrm, puntos):
    matriz = osrm.obtener_matriz(puntos)
    n = len(puntos)
    assert len(matriz.tiempos_s) == n
    assert all(len(fila) == n for fila in matriz.tiempos_s)
    assert all(isinstance(t, int) for fila in matriz.tiempos_s for t in fila)
    assert matriz.tiempos_s[0][0] == 0
    assert matriz.desplazamientos_m == [5.0] * n


def test_punto_inalcanzable(falso_osrm, puntos):
    n = len(puntos)
    durations = [[0] * n for _ in range(n)]
    durations[1][2] = None
    falso_osrm.respuesta = Respuesta({"code": "Ok", "durations": durations})
    with pytest.raises(RutaImposible, match="Parada 1"):
        osrm.obtener_matriz(puntos)


def test_codigo_de_error_de_osrm(falso_osrm, puntos):
    falso_osrm.respuesta = Respuesta({"code": "NoSegment", "message": "sin carretera"})
    with pytest.raises(ErrorOSRM, match="NoSegment"):
        osrm.obtener_matriz(puntos)


def test_error_http(falso_osrm, puntos):
    falso_osrm.respuesta = Respuesta({}, status_code=429)
    with pytest.raises(ErrorOSRM, match="429"):
        osrm.obtener_matriz(puntos)


def test_timeout_se_convierte_en_error_osrm(falso_osrm, puntos):
    falso_osrm.excepcion = requests.Timeout("lento")
    with pytest.raises(ErrorOSRM, match="Fallo al consultar OSRM"):
        osrm.obtener_matriz(puntos)


def test_respuesta_no_json(falso_osrm, puntos):
    falso_osrm.respuesta = Respuesta(ValueError("no json"))
    with pytest.raises(ErrorOSRM, match="JSON"):
        osrm.obtener_matriz(puntos)


def test_matriz_con_forma_inesperada(falso_osrm, puntos):
    falso_osrm.respuesta = Respuesta({"code": "Ok", "durations": [[0, 1], [1, 0]]})
    with pytest.raises(ErrorOSRM, match="forma"):
        osrm.obtener_matriz(puntos)


def test_demasiados_puntos(falso_osrm):
    muchos = [Punto(f"p{i}", 43.36, -5.85) for i in range(osrm.MAX_PUNTOS_TABLA + 1)]
    with pytest.raises(DatosInvalidos, match="máximo"):
        osrm.obtener_matriz(muchos)
    assert falso_osrm.llamadas == []


def test_tramos_uno_por_leg(falso_osrm, puntos):
    ruta = [*puntos, puntos[0]]
    tramos = osrm.obtener_tramos(ruta)
    assert len(tramos) == len(ruta) - 1
    assert all(len(t.coords) >= 2 and t.duracion_s > 0 for t in tramos)
    assert len(falso_osrm.llamadas) == 1  # una sola petición para toda la ruta


def test_tramos_con_formato_inesperado(falso_osrm, puntos):
    falso_osrm.respuesta = Respuesta({"code": "Ok", "routes": []})
    with pytest.raises(ErrorOSRM, match="formato"):
        osrm.obtener_tramos([*puntos, puntos[0]])


def test_cache_de_matriz_evita_segunda_peticion(falso_osrm, puntos, tmp_path):
    primera = osrm.obtener_matriz(puntos, cache_dir=tmp_path)
    segunda = osrm.obtener_matriz(puntos, cache_dir=tmp_path)
    assert len(falso_osrm.llamadas) == 1
    assert primera == segunda


def test_cache_corrupta_se_ignora_y_se_reescribe(falso_osrm, puntos, tmp_path):
    osrm.obtener_matriz(puntos, cache_dir=tmp_path)
    (archivo,) = tmp_path.glob("matriz-*.json")
    archivo.write_text("esto no es json", encoding="utf-8")

    osrm.obtener_matriz(puntos, cache_dir=tmp_path)  # vuelve a pedir y repara
    assert len(falso_osrm.llamadas) == 2
    osrm.obtener_matriz(puntos, cache_dir=tmp_path)  # ya vuelve a usar la caché
    assert len(falso_osrm.llamadas) == 2


def test_cache_de_tramos(falso_osrm, puntos, tmp_path):
    ruta = [*puntos, puntos[0]]
    primera = osrm.obtener_tramos(ruta, cache_dir=tmp_path)
    segunda = osrm.obtener_tramos(ruta, cache_dir=tmp_path)
    assert len(falso_osrm.llamadas) == 1
    assert primera == segunda


def test_avisos_de_ajuste(puntos):
    avisos = osrm.avisos_ajuste(puntos, [0.0, 120.0, 10.0, 51.0], umbral_m=50)
    assert len(avisos) == 2
    assert "Parada 1" in avisos[0]
    assert "Parada 3" in avisos[1]
