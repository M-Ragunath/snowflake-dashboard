SHELL := /bin/bash

PYTHON ?= python3
UV ?= uv
UV_INSTALL_URL ?= https://astral.sh/uv/install.sh
VENV_DIR ?= .venv
VENV_BIN := $(VENV_DIR)/bin
STREAMLIT := $(VENV_BIN)/streamlit
APP := app.py

.PHONY: help bootstrap-uv setup setup-uv setup-venv run run-uv run-venv check lock clean clean-cache clean-venv

help:
	@printf '%s\n' \
		'Available targets:' \
		'  make bootstrap-uv - install uv if it is not already available' \
		'  make setup        - bootstrap uv and sync the local .venv' \
		'  make setup-uv     - explicit uv-based local environment setup' \
		'  make setup-venv   - alias for the uv-based local environment setup' \
		'  make run        - start Streamlit using the local .venv when available' \
		'  make run-uv     - start Streamlit through uv run' \
		'  make run-venv   - start Streamlit from the local .venv directly' \
		'  make check     - run a lightweight syntax check' \
		'  make lock      - refresh uv.lock' \
		'  make clean     - remove virtualenv and caches'

bootstrap-uv:
	@if ! command -v $(UV) >/dev/null 2>&1; then \
		printf '%s\n' 'Installing uv with the official installer...'; \
		curl -LsSf $(UV_INSTALL_URL) | sh; \
	else \
		printf '%s\n' 'uv is already installed.'; \
	fi

setup: bootstrap-uv setup-uv

setup-uv:
	command -v $(UV) >/dev/null 2>&1
	$(UV) venv $(VENV_DIR)
	$(UV) sync

setup-venv:
	$(MAKE) setup-uv

run: run-venv-or-uv

run-venv-or-uv:
	@if [[ -x "$(STREAMLIT)" ]]; then \
		$(STREAMLIT) run $(APP); \
	elif command -v $(UV) >/dev/null 2>&1; then \
		$(UV) run streamlit run $(APP); \
	else \
		printf '%s\n' "No local .venv found and uv is not installed. Run 'make setup-venv' first." >&2; \
		exit 1; \
	fi

run-uv:
	$(UV) run streamlit run $(APP)

run-venv:
	$(STREAMLIT) run $(APP)

check:
	$(PYTHON) -m compileall $(APP) queries.py classification finops governance

lock:
	$(UV) lock

clean: clean-cache clean-venv

clean-cache:
	rm -rf __pycache__ .pytest_cache .ruff_cache .mypy_cache .coverage .streamlit/cache

clean-venv:
	rm -rf $(VENV_DIR)