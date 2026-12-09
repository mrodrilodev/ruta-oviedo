"""Dibujo del resultado en un mapa interactivo (folium)."""

from __future__ import annotations

import html
from pathlib import Path

import folium
from folium.plugins import PolyLineTextPath

from .modelos import Punto, Tramo, formatear_duracion

COLORES_TRAMOS = ["#16a34a", "#0284c7", "#2563eb", "#7c3aed", "#db2777", "#dc2626"]


def _seguro(texto: str) -> str:
    """Escapa HTML y los caracteres que romperían las plantillas JS de folium."""
    return html.escape(texto).replace("`", "&#96;").replace("$", "&#36;")


def dibujar_mapa(ruta: list[Punto], tramos: list[Tramo], salida: Path) -> None:
    mapa = folium.Map(location=[ruta[0].lat, ruta[0].lon], zoom_start=15)

    for i, (origen, destino, tramo) in enumerate(zip(ruta, ruta[1:], tramos)):
        color = COLORES_TRAMOS[i % len(COLORES_TRAMOS)]
        linea = folium.PolyLine(
            tramo.coords,
            color=color,
            weight=5,
            opacity=0.85,
            tooltip=(
                f"Tramo {i + 1}: {_seguro(origen.nombre)} → {_seguro(destino.nombre)} "
                f"({formatear_duracion(tramo.duracion_s)}, {tramo.distancia_m / 1000:.2f} km)"
            ),
        ).add_to(mapa)
        # Flechas repetidas a lo largo del trazado, orientadas con el sentido de la línea
        PolyLineTextPath(
            linea,
            "     ►     ",
            repeat=True,
            offset=6,
            attributes={"fill": color, "font-size": "16", "font-weight": "bold"},
        ).add_to(mapa)

    for orden, punto in enumerate(ruta[:-1]):  # el último es la vuelta al almacén
        etiqueta = "A" if orden == 0 else str(orden)
        fondo = "#dc2626" if orden == 0 else "#1e293b"
        icono = folium.DivIcon(
            icon_size=(26, 26),
            icon_anchor=(13, 13),  # centra el círculo sobre la coordenada
            html=(
                f'<div style="background:{fondo};color:white;border-radius:50%;'
                "width:26px;height:26px;text-align:center;line-height:26px;"
                'font-weight:bold;border:2px solid white;">'
                f"{etiqueta}</div>"
            ),
        )
        folium.Marker(
            (punto.lat, punto.lon),
            popup=f"Parada {etiqueta}: {_seguro(punto.nombre)}",
            icon=icono,
        ).add_to(mapa)

    lats = [p.lat for p in ruta]
    lons = [p.lon for p in ruta]
    mapa.fit_bounds([[min(lats), min(lons)], [max(lats), max(lons)]])
    mapa.save(salida)
