.PHONY: up down logs test build seo-content backend-dev frontend-dev

up:
	docker compose up --build -d

down:
	docker compose down

logs:
	docker compose logs -f --tail=200

test:
	docker compose run --rm backend pytest -q

build: seo-content
	docker compose build

seo-content:
	cd backend && .venv/bin/python scripts/export_frontend_seo_content.py

backend-dev:
	cd backend && .venv/bin/python -m uvicorn app.main:app --reload --port 8000

frontend-dev:
	cd frontend && npm run dev -- --port 3000
