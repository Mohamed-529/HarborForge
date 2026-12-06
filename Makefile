.PHONY: help setup generate demo verify lint test dashboard deck

PYTHON ?= .venv/bin/python
HARBOR ?= .venv/bin/harbor
PYTEST ?= .venv/bin/pytest
UVICORN ?= .venv/bin/uvicorn

help:
	@echo "Click Harbor Task Factory (pallets/click@8.5.1 · Harbor v0.25.0)"
	@echo "  make generate   - Synthesize & package 8 non-upstream Click 8.5.1 feature tasks (no Docker)"
	@echo "  make demo       - Run full 4-stage pipeline + 5-gate Docker & AST Mutation verification"
	@echo "  make verify     - Re-verify existing tasks/ across all gates"
	@echo "  make lint       - Run 'harbor lint --select ALL' on every generated task"
	@echo "  make test       - Run pipeline unit + API test suite (pytest)"
	@echo "  make dashboard  - Launch FastAPI Observability Studio on http://localhost:8000"
	@echo "  make deck       - Rebuild official 11-slide Innodata PPTX deck from live report.json"

generate:
	PYTHONPATH=. $(PYTHON) generate.py --num-tasks 8 --no-verify

demo:
	PYTHONPATH=. $(PYTHON) generate.py --num-tasks 8

verify:
	PYTHONPATH=. $(PYTHON) generate.py --verify-only

lint:
	@for d in tasks/*/; do echo "Linting $$d"; $(HARBOR) lint --select ALL "$$d" || exit 1; done
	@echo "All tasks passed harbor lint --select ALL with 0 findings."

test:
	PYTHONPATH=. $(PYTEST) -v tests/test_pipeline.py

dashboard:
	PYTHONPATH=. $(UVICORN) pipeline.api:app --host 0.0.0.0 --port 8000

deck:
	PYTHONPATH=. $(PYTHON) scripts/build_submission_deck.py
