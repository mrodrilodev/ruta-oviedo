# Optimización de ruta de reparto en Oviedo

![CI](https://github.com/mrodrilodev/ruta-oviedo/actions/workflows/ci.yml/badge.svg)

Calcula el orden óptimo para visitar un conjunto de paradas en coche, saliendo y
volviendo al almacén, usando **tiempos de conducción sobre calles reales** (respeta
sentidos únicos), y dibuja el resultado en un mapa interactivo.

- **Matriz de tiempos y trazado:** [OSRM](https://project-osrm.org/)
- **Optimización:** fuerza bruta (óptimo garantizado) hasta 9 nodos y
  [OR-Tools](https://developers.google.com/optimization) (búsqueda local guiada) para más
- **Mapa:** [folium](https://python-visualization.github.io/folium/)

![Mapa de la ruta optimizada](docs/mapa.png)

## Instalación

```bash
python3 -m venv .venv
source .venv/bin/activate          # en Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
```

## Uso

```bash
python -m ruta_oviedo                                  # usa puntos.json
python -m ruta_oviedo --puntos otros.json --json resultado.json
python -m ruta_oviedo --help
```

El primer punto del JSON es el almacén (salida y llegada):

```json
[{"nombre": "Almacén", "lat": 43.3663, "lon": -5.8548}, ...]
```

Imprime el orden óptimo, el tiempo estimado y el ahorro frente al orden original de la
lista, y genera `ruta_oviedo.html` (mapa) y, opcionalmente, un JSON con el resultado.

| Opción | Descripción |
|---|---|
| `--puntos` | JSON con las paradas (por defecto `puntos.json`) |
| `--salida` | Mapa HTML (por defecto `ruta_oviedo.html`) |
| `--json` | Exporta orden, tiempos y distancias a JSON |
| `--tiempo-limite` | Segundos de búsqueda de OR-Tools (solo instancias grandes) |
| `--cache-dir` / `--sin-cache` | Caché en disco de las respuestas de OSRM (`.cache/osrm`) |
| `--umbral-ajuste` | Metros a partir de los cuales avisa de que OSRM movió un punto |
| `-v` | Mensajes de diagnóstico |

## Estructura

```
ruta_oviedo/
├── modelos.py    # dataclasses y excepciones propias
├── ficheros.py   # lectura de puntos y exportación a JSON
├── osrm.py       # cliente OSRM + caché + aviso de puntos ajustados
├── solver.py     # fuerza bruta / OR-Tools
├── mapa.py       # mapa folium
└── cli.py        # línea de comandos
tests/            # pytest (OSRM simulado, no necesita red)
```

## Tests y calidad

```bash
pytest
ruff check . && ruff format --check .
```

Los tests no usan la red: sustituyen OSRM por un servidor simulado. Comprueban el solver
(contrastado con fuerza bruta, matrices asimétricas), el cliente (errores, caché,
respuestas inválidas), la lectura de datos, el mapa y el flujo completo de la CLI.
GitHub Actions ejecuta lint y tests en cada push.

## Limitaciones

- Los tiempos son estimaciones en **flujo libre**: no incluyen tráfico en vivo ni tiempo
  de servicio en cada parada.
- Se usa el servidor demo público de OSRM (política de uso razonable, máximo 100 puntos
  por matriz). Para uso intensivo, se puede levantar uno propio con Docker y un extracto
  de OpenStreetMap de [Geofabrik](https://download.geofabrik.de/europe/spain.html).
- OSRM ajusta cada punto a la carretera más cercana; el programa avisa si lo mueve más de
  50 m, pero conviene revisar esas coordenadas.
- Un solo vehículo, sin capacidades ni ventanas horarias.

## Siguientes pasos

- Varios vehículos, capacidades y ventanas horarias (VRPTW).
- Geocodificación de direcciones con Nominatim.
- Instancias de 20-50 paradas y comparación con heurísticas simples.

## Licencia

MIT
