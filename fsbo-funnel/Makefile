.PHONY: dev test import

dev:
	python -m uvicorn backend.app.main:app --reload --port 8000

test:
	pytest -q

import:
	python -m backend.app.importer
