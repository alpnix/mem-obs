.PHONY: install install-dev smoke pilot full replay analyze test lint clean

install:
	pip install -e .

install-dev:
	pip install -e ".[dev]"

smoke:
	bash scripts/01_smoke.sh

pilot:
	bash scripts/02_pilot.sh

full:
	bash scripts/03_full_grid.sh

replay:
	bash scripts/04_run_replay_audits.sh

analyze:
	python scripts/05_analyze.py

test:
	pytest tests/ -v

lint:
	ruff check deceptive_memory/ tasks/ tests/ scripts/05_analyze.py

clean:
	find . -type d -name __pycache__ -exec rm -rf {} +
	find . -name "*.pyc" -delete
