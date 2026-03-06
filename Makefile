.PHONY: test lint format check all eval

# Setup the environment using uv
setup:
	uv sync

# Run tests using pytest with coverage
test:
	uv run pytest --cov=src --cov-report=term-missing tests/ -v

# Run the rigorous evaluation runner
eval:
	uv run python scripts/run_evals.py

# Run the ruff linter
lint:
	uv run ruff check .

# Run the ruff formatter
format:
	uv run ruff format .

# Run static type checking
typecheck:
	uv run basedpyright

# Run all checks (format, lint, typecheck, test)
check: format lint typecheck test
	@echo "All checks passed!"

all: setup check
