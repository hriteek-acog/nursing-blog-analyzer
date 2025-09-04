# Makefile for nursing-blog-analyzer

.PHONY: build install test clean install-dev

build:
	python -m build

install:
	pip install --upgrade --force-reinstall dist/*.whl

install-dev:
	pip install -e .
	pip install pytest pytest-asyncio

test:
	pip install pytest pytest-asyncio --quiet
	pytest tests/ --maxfail=2 --disable-warnings -v

clean:
	rm -rf dist build *.egg-info __pycache__ .pytest_cache
	find . -name "*.pyc" -delete
	find . -name "__pycache__" -type d -exec rm -rf {} + 2>/dev/null || true
