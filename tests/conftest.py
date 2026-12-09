"""Fixtures compartidas: un OSRM falso para no depender de la red en los tests."""

from __future__ import annotations

import math

import pytest
import requests

from ruta_oviedo import osrm
from ruta_oviedo.modelos import Punto


def _distancia_m(a: tuple[float, float], b: tuple[float, float]) -> float:
    radio = 6371000
    la1, lo1, la2, lo2 = map(math.radians, (*a, *b))
    h = (
        math.sin((la2 - la1) / 2) ** 2
        + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    )
    return 2 * radio * math.asin(math.sqrt(h))


class Respuesta:
    def __init__(self, datos, status_code: int = 200):
        self._datos = datos
        self.status_code = status_code

    def json(self):
        if isinstance(self._datos, Exception):
            raise self._datos
        return self._datos

    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.HTTPError(f"HTTP {self.status_code}")


class FalsoOSRM:
    """Sustituye a requests.get: genera respuestas coherentes o fuerza fallos."""

    VELOCIDAD_MS = 8.0

    def __init__(self):
        self.llamadas: list[str] = []
        self.excepcion: Exception | None = None  # se lanza en cada llamada
        self.respuesta: Respuesta | None = None  # respuesta fija (anula la generada)

    def __call__(self, url, params=None, timeout=None):
        self.llamadas.append(url)
        if self.excepcion is not None:
            raise self.excepcion
        if self.respuesta is not None:
            return self.respuesta
        return Respuesta(self._generar(url))

    def _generar(self, url: str) -> dict:
        coords = url.split("/driving/")[1]
        pts = [tuple(float(x) for x in c.split(","))[::-1] for c in coords.split(";")]
        if "/table/" in url:
            return {
                "code": "Ok",
                "durations": [[_distancia_m(a, b) / self.VELOCIDAD_MS for b in pts] for a in pts],
                "sources": [{"distance": 5.0} for _ in pts],
            }
        legs = []
        for a, b in zip(pts, pts[1:]):
            medio = ((a[0] + b[0]) / 2 + 0.0003, (a[1] + b[1]) / 2)
            d = _distancia_m(a, b)
            legs.append(
                {
                    "duration": d / self.VELOCIDAD_MS,
                    "distance": d,
                    "steps": [
                        {"geometry": {"coordinates": [[a[1], a[0]], [medio[1], medio[0]]]}},
                        {"geometry": {"coordinates": [[medio[1], medio[0]], [b[1], b[0]]]}},
                    ],
                }
            )
        return {"code": "Ok", "routes": [{"legs": legs}]}


@pytest.fixture
def falso_osrm(monkeypatch) -> FalsoOSRM:
    falso = FalsoOSRM()
    monkeypatch.setattr(osrm.requests, "get", falso)
    return falso


@pytest.fixture
def puntos() -> list[Punto]:
    return [
        Punto("Almacén", 43.3663, -5.8548),
        Punto("Parada 1", 43.3638, -5.8495),
        Punto("Parada 2", 43.3624, -5.8475),
        Punto("Parada 3", 43.3642, -5.8442),
    ]
