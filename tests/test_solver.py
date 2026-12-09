import itertools
import random

import pytest

from ruta_oviedo.modelos import DatosInvalidos
from ruta_oviedo.solver import (
    coste_ruta,
    resolver_fuerza_bruta,
    resolver_ortools,
    resolver_ruta,
)

# 4 nodos sobre una recta en las posiciones 0, 3, 1, 2 -> coste = distancia absoluta
POS = [0, 3, 1, 2]
MATRIZ_RECTA = [[abs(a - b) for b in POS] for a in POS]


def matriz_aleatoria(n: int, semilla: int = 42) -> list[list[int]]:
    rnd = random.Random(semilla)
    return [[0 if i == j else rnd.randint(1, 100) for j in range(n)] for i in range(n)]


def optimo_independiente(matriz) -> int:
    n = len(matriz)
    return min(coste_ruta(matriz, [0, *p, 0]) for p in itertools.permutations(range(1, n)))


def test_coste_orden_original():
    assert coste_ruta(MATRIZ_RECTA, [0, 1, 2, 3, 0]) == 8


def test_fuerza_bruta_encuentra_el_optimo():
    orden = resolver_fuerza_bruta(MATRIZ_RECTA)
    assert orden[0] == orden[-1] == 0
    assert coste_ruta(MATRIZ_RECTA, orden) == 6


def test_ortools_alcanza_el_optimo_en_matriz_asimetrica():
    m = matriz_aleatoria(6)
    orden = resolver_ortools(m, tiempo_limite_s=1)
    assert sorted(orden[:-1]) == list(range(6))
    assert coste_ruta(m, orden) == optimo_independiente(m)


def test_sentido_unico():
    # Ir 0->1->2->0 cuesta 3; el sentido contrario cuesta 30
    m = [[0, 1, 10], [10, 0, 1], [1, 10, 0]]
    assert resolver_ruta(m).coste_s == 3


def test_resolver_ruta_usa_fuerza_bruta_si_es_pequeno():
    sol = resolver_ruta(MATRIZ_RECTA)
    assert "fuerza bruta" in sol.metodo
    assert sol.coste_s == 6
    assert sol.coste_original_s == 8
    assert sol.ahorro_pct == pytest.approx(25.0)


def test_resolver_ruta_usa_ortools_si_es_grande():
    m = matriz_aleatoria(10)
    sol = resolver_ruta(m, tiempo_limite_s=1)
    assert "OR-Tools" in sol.metodo
    assert sorted(sol.orden[:-1]) == list(range(10))
    assert sol.coste_s <= sol.coste_original_s


@pytest.mark.parametrize("matriz", [[], [[0]], [[0, 1], [1]]])
def test_matriz_invalida(matriz):
    with pytest.raises(DatosInvalidos):
        resolver_ruta(matriz)
