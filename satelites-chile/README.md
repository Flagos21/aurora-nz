# Satélites chilenos en vivo

Rastreador web de los satélites chilenos que siguen en órbita: un globo 3D con todos
los satélites y sus órbitas a la vez, un mapa plano alternativo y el próximo paso de
cada uno sobre ciudades de Chile y Nueva Zelanda.

| Satélite | NORAD | Operador |
| --- | --- | --- |
| SUCHAI-4 | 69911 | Universidad de Chile (2026) |
| LEMU NGE | 60532 | Lemu (2024) |
| FASat-Charlie (SSOT) | 38011 | Fuerza Aérea de Chile (2011) |
| FASat-Bravo | 25395 | Fuerza Aérea de Chile, inactivo (1998) |

## Cómo funciona

- `server.py` (solo librería estándar de Python) sirve la página y un endpoint
  `/api/tle` que descarga los elementos orbitales (TLE) de
  [CelesTrak](https://celestrak.org), uno por satélite, y los guarda en caché 6 horas.
  Si CelesTrak no responde usa la última copia buena, y si no hay ninguna, `web/tle.txt`.
- La página calcula las posiciones en el navegador con SGP4
  ([satellite.js](https://github.com/shashwatak/satellite-js)) y dibuja el globo con
  [three.js](https://threejs.org) y el mapa con [d3](https://d3js.org).

## Correr con Docker

```bash
# Solo este servicio
docker build -t satelites-chile satelites-chile
docker run -p 8091:8080 -v satdata:/data satelites-chile

# O junto al resto de Aurora NZ
docker compose up satelites
```

Luego abre http://localhost:8091. El puerto 8091 se cambia con `SATELITES_PORT` en un `.env` junto a `docker-compose.yml`.

| Variable | Por defecto | Qué hace |
| --- | --- | --- |
| `SAT_IDS` | `69911,60532,38011,25395` | Números NORAD a seguir |
| `TLE_TTL_HOURS` | `6` | Cada cuánto se renuevan los TLE |
| `PORT` | `8080` | Puerto del servidor |

## Tests

```bash
cd satelites-chile && python -m unittest discover -s tests -v
```
