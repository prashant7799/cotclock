.PHONY: setup fmt lint test check measure mart

setup:
		uv sync

fmt:
		uv run ruff format .
		uv run ruff check --fix .

lint:
		uv run ruff check .
		uv run ruff format --check .
		uv run mypy src

test:
		uv run pytest

check: lint test		

measure:
		uv run cotclock measure

mart:
		uv run dbt build --project-dir dbt --profiles-dir dbt
