"""Interfaz de línea de comandos."""

from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

from . import osrm
from .ficheros import cargar_puntos, exportar_resultado
from .mapa import dibujar_mapa
from .modelos import RutaOviedoError, formatear_duracion
from .solver import resolver_ruta

log = logging.getLogger("ruta_oviedo")


def construir_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="ruta_oviedo",
        description="Optimiza una ruta de reparto en coche sobre calles reales.",
    )
    p.add_argument("--puntos", type=Path, default=Path("puntos.json"))
    p.add_argument("--salida", type=Path, default=Path("ruta_oviedo.html"), help="mapa HTML")
    p.add_argument("--json", type=Path, default=None, help="exporta el resultado a JSON")
    p.add_argument("--tiempo-limite", type=int, default=2, help="segundos de OR-Tools")
    p.add_argument("--cache-dir", type=Path, default=Path(".cache/osrm"))
    p.add_argument("--sin-cache", action="store_true", help="no usar la caché de OSRM")
    p.add_argument(
        "--umbral-ajuste",
        type=float,
        default=osrm.UMBRAL_AJUSTE_M,
        help="metros a partir de los cuales se avisa de que OSRM movió un punto",
    )
    p.add_argument("-v", "--verbose", action="store_true", help="mensajes de diagnóstico")
    return p


def main(argv: list[str] | None = None) -> int:
    args = construir_parser().parse_args(argv)
    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.WARNING, format="%(message)s"
    )
    cache_dir = None if args.sin_cache else args.cache_dir

    try:
        puntos = cargar_puntos(args.puntos)
        print("Consultando tiempos de conducción estimados a OSRM...")
        matriz = osrm.obtener_matriz(puntos, cache_dir)
        for aviso in osrm.avisos_ajuste(puntos, matriz.desplazamientos_m, args.umbral_ajuste):
            log.warning("Aviso: %s", aviso)

        solucion = resolver_ruta(matriz.tiempos_s, args.tiempo_limite)
        ruta = [puntos[i] for i in solucion.orden]

        print("\nOrden óptimo de reparto:")
        for i, punto in enumerate(ruta):
            print(f"  {i}. {punto.nombre}")
        print(f"\nMétodo: {solucion.metodo}")
        print(f"Tiempo de conducción (sin paradas): {formatear_duracion(solucion.coste_s)}")
        print(
            f"Orden original: {formatear_duracion(solucion.coste_original_s)} "
            f"→ ahorro del {solucion.ahorro_pct:.1f}%"
        )

        tramos = osrm.obtener_tramos(ruta, cache_dir)
        dibujar_mapa(ruta, tramos, args.salida)
        print(f"\nMapa guardado en '{args.salida}'")
        if args.json is not None:
            exportar_resultado(args.json, ruta, tramos, solucion)
            print(f"Resultado exportado en '{args.json}'")
        return 0

    except RutaOviedoError as e:
        print(f"Error: {e}", file=sys.stderr)
    except OSError as e:
        print(f"Error de archivo: {e}", file=sys.stderr)
    return 1
