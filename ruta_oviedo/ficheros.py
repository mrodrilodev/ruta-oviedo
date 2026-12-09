"""Lectura de paradas (JSON) y exportación del resultado."""

from __future__ import annotations

import json
from pathlib import Path

from .modelos import DatosInvalidos, Punto, Solucion, Tramo


def cargar_puntos(ruta_json: Path) -> list[Punto]:
    """Lee la lista de paradas. El primer punto es el almacén (salida y llegada)."""
    try:
        with Path(ruta_json).open(encoding="utf-8") as f:
            datos = json.load(f)
    except FileNotFoundError as e:
        raise DatosInvalidos(f"No existe el archivo de puntos: {ruta_json}") from e
    except json.JSONDecodeError as e:
        raise DatosInvalidos(f"{ruta_json} no es un JSON válido: {e}") from e

    try:
        puntos = [Punto(str(p["nombre"]), float(p["lat"]), float(p["lon"])) for p in datos]
    except (KeyError, TypeError, ValueError) as e:
        raise DatosInvalidos(
            f"Cada punto debe ser un objeto con 'nombre', 'lat' y 'lon' numéricos ({e!r})."
        ) from e

    if len(puntos) < 3:
        raise DatosInvalidos("Se necesitan al menos 3 puntos (almacén + 2 paradas).")
    return puntos


def exportar_resultado(
    destino: Path, ruta: list[Punto], tramos: list[Tramo], solucion: Solucion
) -> None:
    """Guarda el orden, los tiempos y las distancias en un JSON legible."""
    resultado = {
        "metodo": solucion.metodo,
        "tiempo_total_s": solucion.coste_s,
        "tiempo_orden_original_s": solucion.coste_original_s,
        "ahorro_pct": round(solucion.ahorro_pct, 2),
        "paradas": [
            {"orden": i, "nombre": p.nombre, "lat": p.lat, "lon": p.lon} for i, p in enumerate(ruta)
        ],
        "tramos": [
            {
                "desde": origen.nombre,
                "hasta": destino_p.nombre,
                "duracion_s": round(t.duracion_s, 1),
                "distancia_m": round(t.distancia_m, 1),
            }
            for origen, destino_p, t in zip(ruta, ruta[1:], tramos)
        ],
    }
    Path(destino).write_text(json.dumps(resultado, ensure_ascii=False, indent=2), encoding="utf-8")
