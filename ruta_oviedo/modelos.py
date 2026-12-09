"""Modelos de datos, excepciones y utilidades de formato."""

from __future__ import annotations

from dataclasses import dataclass


class RutaOviedoError(Exception):
    """Base de los errores previstos del programa."""


class DatosInvalidos(RutaOviedoError):
    """Los datos de entrada (puntos, matriz...) no son válidos."""


class RutaImposible(RutaOviedoError):
    """No existe ruta entre algunos puntos o el solver no encuentra solución."""


class ErrorOSRM(RutaOviedoError):
    """Fallo al comunicarse con OSRM o respuesta inesperada."""


@dataclass(frozen=True)
class Punto:
    nombre: str
    lat: float
    lon: float

    def __post_init__(self) -> None:
        if not (-90 <= self.lat <= 90 and -180 <= self.lon <= 180):
            raise DatosInvalidos(
                f"Coordenadas fuera de rango en '{self.nombre}': ({self.lat}, {self.lon})"
            )


@dataclass(frozen=True)
class Tramo:
    coords: list[tuple[float, float]]  # (lat, lon)
    duracion_s: float
    distancia_m: float


@dataclass(frozen=True)
class MatrizOSRM:
    tiempos_s: list[list[int]]
    desplazamientos_m: list[float]  # cuánto movió OSRM cada punto para ajustarlo a la vía


@dataclass(frozen=True)
class Solucion:
    orden: list[int]  # empieza y acaba en 0 (almacén)
    coste_s: int
    coste_original_s: int
    metodo: str

    @property
    def ahorro_pct(self) -> float:
        if self.coste_original_s <= 0:
            return 0.0
        return 100 * (self.coste_original_s - self.coste_s) / self.coste_original_s


def formatear_duracion(segundos: float) -> str:
    minutos, seg = divmod(round(segundos), 60)
    return f"{minutos} min {seg} s"
