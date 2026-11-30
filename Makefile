PYTHON ?= python3
VENV   ?= venv
BIN     = $(VENV)/bin

.PHONY: install run test smoke clean

install:            ## create the virtualenv and install dependencies
	$(PYTHON) -m venv $(VENV)
	$(BIN)/pip install -r requirements-dev.txt
	@test -f .env || cp .env.example .env

run:                ## start the API with auto-reload
	$(BIN)/uvicorn src.main:app --reload

test:               ## run the test suite (live tests skip without GEMINI_API_KEY)
	$(BIN)/python -m pytest -v

smoke:              ## send sample tickets to a running server
	$(BIN)/python scripts/smoke_test.py

clean:              ## remove generated files
	rm -f data/*.db
	find . -name __pycache__ -type d -prune -exec rm -rf {} +
