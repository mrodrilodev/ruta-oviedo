"""Cliente de OSRM (matriz de tiempos y trazado) con caché en disco."""

from __future__ import annotations

import hashlib
import json
import logging
from pathlib import Path
from typing import Any

import requests

from .modelos import DatosInvalidos, ErrorOSRM, MatrizOSRM, Punto, RutaImposible, Tramo

# El servidor público es un demo con política de uso razonable.
# Para uso intensivo, levanta tu propio OSRM (ver README).
OSRM_URL = "https://router.project-osrm.org"
TIMEOUT_S = 15
MAX_PUNTOS_TABLA = 100  # límite por defecto del servicio 'table' en OSRM
UMBRAL_AJUSTE_M = 50.0

log = logging.getLogger(__name__)


# --------------------------------------------------------------------------- #
# Utilidades
# --------------------------------------------------------------------------- #
def _coords_str(puntos: list[Punto]) -> str:
    # OSRM espera "lon,lat" separados por ";"
    return ";".join(f"{p.lon},{p.lat}" for p in puntos)


def _peticion(ruta: str, params: dict[str, str]) -> dict[str, Any]:
    """GET a OSRM. Cualquier fallo (red, HTTP, JSON, código) se convierte en ErrorOSRM."""
    try:
        resp = requests.get(f"{OSRM_URL}/{ruta}", params=params, timeout=TIMEOUT_S)
        resp.raise_for_status()
        datos = resp.json()
    except requests.RequestException as e:
        raise ErrorOSRM(f"Fallo al consultar OSRM: {e}") from e
    except ValueError as e:
        raise ErrorOSRM("OSRM devolvió una respuesta que no es JSON válido.") from e

    if not isinstance(datos, dict) or datos.get("code") != "Ok":
        codigo = datos.get("code") if isinstance(datos, dict) else "?"
        mensaje = datos.get("message", "") if isinstance(datos, dict) else ""
        raise ErrorOSRM(f"OSRM respondió '{codigo}': {mensaje}".rstrip(": "))
    return datos


def _clave(prefijo: str, puntos: list[Punto]) -> str:
    base = f"{OSRM_URL}|{prefijo}|{_coords_str(puntos)}"
    return hashlib.sha256(base.encode()).hexdigest()[:16]


def _leer_cache(archivo: Path) -> Any:
    try:
        return json.loads(archivo.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def _escribir_cache(archivo: Path, datos: Any) -> None:
    try:
        archivo.parent.mkdir(parents=True, exist_ok=True)
        archivo.write_text(json.dumps(datos), encoding="utf-8")
    except OSError as e:
        log.warning("Aviso: no se pudo escribir la caché (%s).", e)


# --------------------------------------------------------------------------- #
# Matriz de tiempos
# --------------------------------------------------------------------------- #
def _matriz_cache_valida(datos: Any, n: int) -> bool:
    try:
        tiempos = datos["tiempos_s"]
        desplaz = datos["desplazamientos_m"]
        return (
            len(tiempos) == n
            and all(len(fila) == n and all(isinstance(t, int) for t in fila) for fila in tiempos)
            and len(desplaz) == n
        )
    except (KeyError, TypeError):
        return False


def _parsear_tiempos(datos: dict[str, Any], puntos: list[Punto]) -> list[list[int]]:
    n = len(puntos)
    duraciones = datos.get("durations")
    if not duraciones or len(duraciones) != n or any(len(f) != n for f in duraciones):
        raise ErrorOSRM("OSRM devolvió una matriz con forma inesperada.")
    matriz = []
    for i, fila in enumerate(duraciones):
        if any(t is None for t in fila):
            raise RutaImposible(
                f"No hay ruta posible desde '{puntos[i].nombre}' hacia algún otro punto."
            )
        matriz.append([round(t) for t in fila])
    return matriz


def obtener_matriz(puntos: list[Punto], cache_dir: Path | None = None) -> MatrizOSRM:
    """Matriz NxN de tiempos de conducción en segundos (asimétrica: respeta sentidos)."""
    n = len(puntos)
    if n > MAX_PUNTOS_TABLA:
        raise DatosInvalidos(
            f"{n} puntos superan el máximo del servidor demo ({MAX_PUNTOS_TABLA}). "
            "Usa un OSRM propio o divide el problema."
        )

    archivo = None
    if cache_dir is not None:
        archivo = Path(cache_dir) / f"matriz-{_clave('table', puntos)}.json"
        guardado = _leer_cache(archivo)
        if _matriz_cache_valida(guardado, n):
            log.debug("Matriz leída de la caché: %s", archivo)
            return MatrizOSRM(guardado["tiempos_s"], guardado["desplazamientos_m"])

    datos = _peticion(f"table/v1/driving/{_coords_str(puntos)}", {"annotations": "duration"})
    tiempos = _parsear_tiempos(datos, puntos)
    desplazamientos = [float(s.get("distance", 0.0)) for s in datos.get("sources", [])]
    if len(desplazamientos) != n:
        desplazamientos = [0.0] * n

    if archivo is not None:
        _escribir_cache(archivo, {"tiempos_s": tiempos, "desplazamientos_m": desplazamientos})
    return MatrizOSRM(tiempos, desplazamientos)


def avisos_ajuste(
    puntos: list[Punto],
    desplazamientos_m: list[float],
    umbral_m: float = UMBRAL_AJUSTE_M,
) -> list[str]:
    """Avisa de los puntos que OSRM ha tenido que mover mucho para ajustarlos a una vía."""
    return [
        f"'{p.nombre}' está a {d:.0f} m de la carretera más cercana; "
        "OSRM la ha movido. Revisa sus coordenadas."
        for p, d in zip(puntos, desplazamientos_m)
        if d > umbral_m
    ]


# --------------------------------------------------------------------------- #
# Trazado de la ruta
# --------------------------------------------------------------------------- #
def _tramos_a_json(tramos: list[Tramo]) -> list[dict[str, Any]]:
    return [
        {"coords": t.coords, "duracion_s": t.duracion_s, "distancia_m": t.distancia_m}
        for t in tramos
    ]


def _tramos_desde_json(datos: Any, esperados: int) -> list[Tramo] | None:
    try:
        tramos = [
            Tramo(
                coords=[(float(lat), float(lon)) for lat, lon in t["coords"]],
                duracion_s=float(t["duracion_s"]),
                distancia_m=float(t["distancia_m"]),
            )
            for t in datos["tramos"]
        ]
    except (KeyError, TypeError, ValueError):
        return None
    return tramos if len(tramos) == esperados else None


def obtener_tramos(ruta: list[Punto], cache_dir: Path | None = None) -> list[Tramo]:
    """Trazado real de cada tramo con UNA sola petición (un 'leg' por tramo)."""
    esperados = len(ruta) - 1

    archivo = None
    if cache_dir is not None:
        archivo = Path(cache_dir) / f"ruta-{_clave('route', ruta)}.json"
        en_cache = _tramos_desde_json(_leer_cache(archivo), esperados)
        if en_cache is not None:
            log.debug("Trazado leído de la caché: %s", archivo)
            return en_cache

    datos = _peticion(
        f"route/v1/driving/{_coords_str(ruta)}",
        {"overview": "false", "steps": "true", "geometries": "geojson"},
    )
    try:
        tramos = [
            Tramo(
                coords=[
                    (lat, lon)
                    for step in leg["steps"]
                    for lon, lat in step["geometry"]["coordinates"]
                ],
                duracion_s=float(leg["duration"]),
                distancia_m=float(leg["distance"]),
            )
            for leg in datos["routes"][0]["legs"]
        ]
    except (KeyError, IndexError, TypeError, ValueError) as e:
        raise ErrorOSRM(f"Respuesta de ruta con formato inesperado: {e!r}") from e
    if len(tramos) != esperados:
        raise ErrorOSRM("OSRM devolvió un número de tramos inesperado.")

    if archivo is not None:
        _escribir_cache(archivo, {"tramos": _tramos_a_json(tramos)})
    return tramos
