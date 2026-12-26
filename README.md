# Reloj del Río

¿El río está en su hora? Monitoreo estacional de turbidez satelital en Madre de Dios.
Estado: en construcción (pasos 1 y 2). El resultado es una pista, no una prueba.

## Requisitos
Docker, [uv](https://docs.astral.sh/uv/) y `make` (en Windows, usar WSL).

## Arranque
```bash
cp .env.example .env      # cambia la clave
make up                   # PostGIS con esquema y vista
uv sync
make test
```

PostGIS se publica en `127.0.0.1:5433` (puerto interno del contenedor: `5432`).
Puedes cambiar el puerto del host con `DB_PORT` en `.env`.

La regla está en `config/umbrales_apriori.yaml`. Cualquier cambio va en un commit
con su motivo y antes de mirar resultados.
