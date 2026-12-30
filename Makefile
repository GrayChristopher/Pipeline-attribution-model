.PHONY: install lint test coverage generate run dq all

install:
	python -m pip install -r requirements.txt

lint:
	python -m ruff check .

test:
	python -m pytest -q

coverage:
	python -m pytest --cov=attribution_engine --cov-report=term-missing --cov-fail-under=90

generate:
	python -m attribution_engine generate

run:
	python -m attribution_engine run

dbt:
	dbt build --project-dir . --profiles-dir .

dq:
	python -m attribution_engine dq

sensitivity:
	python -m attribution_engine sensitivity

all: lint coverage run
