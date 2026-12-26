.PHONY: up down schema test psql

up:
	docker compose up -d --wait

down:
	docker compose down

schema:
	docker compose exec -T db sh -c 'cat /docker-entrypoint-initdb.d/20_esquema.sql /docker-entrypoint-initdb.d/30_estado.sql | psql -v ON_ERROR_STOP=1 -U $$POSTGRES_USER -d $$POSTGRES_DB'

test:
	uv run ruff check .
	uv run pytest -q

psql:
	docker compose exec db sh -c 'psql -U $$POSTGRES_USER -d $$POSTGRES_DB'
