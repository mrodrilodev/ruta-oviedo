"""Resolución del orden de visita (TSP asimétrico con salida y vuelta al almacén)."""

from __future__ import annotations

import itertools

from ortools.constraint_solver import pywrapcp, routing_enums_pb2

from .modelos import DatosInvalidos, RutaImposible, Solucion

# Hasta este nº de nodos (almacén incluido) la fuerza bruta es instantánea:
# 8! = 40.320 permutaciones, y garantiza el óptimo.
UMBRAL_FUERZA_BRUTA = 9


def _validar(matriz: list[list[int]]) -> None:
    n = len(matriz)
    if n < 2 or any(len(fila) != n for fila in matriz):
        raise DatosInvalidos("La matriz de costes debe ser cuadrada y de al menos 2x2.")


def coste_ruta(matriz: list[list[int]], orden: list[int]) -> int:
    """Coste total de recorrer 'orden' tal cual (incluye la vuelta si acaba en 0)."""
    return sum(matriz[a][b] for a, b in zip(orden, orden[1:]))


def resolver_fuerza_bruta(matriz: list[list[int]]) -> list[int]:
    """Prueba todas las permutaciones: óptimo garantizado, solo viable para n pequeño."""
    n = len(matriz)
    mejor_orden: list[int] = []
    mejor_coste: float = float("inf")
    for permutacion in itertools.permutations(range(1, n)):
        orden = [0, *permutacion, 0]
        coste = coste_ruta(matriz, orden)
        if coste < mejor_coste:
            mejor_orden, mejor_coste = orden, coste
    return mejor_orden


def resolver_ortools(matriz: list[list[int]], tiempo_limite_s: int = 2) -> list[int]:
    """Heurística de OR-Tools (búsqueda local guiada): escala a muchos nodos."""
    n = len(matriz)
    manager = pywrapcp.RoutingIndexManager(n, 1, 0)
    routing = pywrapcp.RoutingModel(manager)

    def coste(desde: int, hasta: int) -> int:
        return matriz[manager.IndexToNode(desde)][manager.IndexToNode(hasta)]

    idx = routing.RegisterTransitCallback(coste)
    routing.SetArcCostEvaluatorOfAllVehicles(idx)

    params = pywrapcp.DefaultRoutingSearchParameters()
    params.first_solution_strategy = routing_enums_pb2.FirstSolutionStrategy.PATH_CHEAPEST_ARC
    params.local_search_metaheuristic = (
        routing_enums_pb2.LocalSearchMetaheuristic.GUIDED_LOCAL_SEARCH
    )
    params.time_limit.seconds = tiempo_limite_s

    solucion = routing.SolveWithParameters(params)
    if solucion is None:
        raise RutaImposible("OR-Tools no encontró ninguna solución.")

    orden = []
    index = routing.Start(0)
    while not routing.IsEnd(index):
        orden.append(manager.IndexToNode(index))
        index = solucion.Value(routing.NextVar(index))
    orden.append(0)
    return orden


def resolver_ruta(
    matriz: list[list[int]],
    tiempo_limite_s: int = 2,
    umbral_fuerza_bruta: int = UMBRAL_FUERZA_BRUTA,
) -> Solucion:
    """Elige el método según el tamaño: fuerza bruta si es pequeño, OR-Tools si no."""
    _validar(matriz)
    n = len(matriz)
    if n <= umbral_fuerza_bruta:
        orden = resolver_fuerza_bruta(matriz)
        metodo = "fuerza bruta (óptimo garantizado)"
    else:
        orden = resolver_ortools(matriz, tiempo_limite_s)
        metodo = "OR-Tools (búsqueda local guiada)"
    return Solucion(
        orden=orden,
        coste_s=coste_ruta(matriz, orden),
        coste_original_s=coste_ruta(matriz, [*range(n), 0]),
        metodo=metodo,
    )
