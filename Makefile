.PHONY: help install test test-http test-https test-fast test-slow report clean

help:
	@echo "Forward Proxy E2E Test Framework"
	@echo ""
	@echo "Targets:"
	@echo "  install     Install Python dependencies"
	@echo "  test        Run all tests"
	@echo "  test-http   Run HTTP plaintext tests"
	@echo "  test-https  Run HTTPS TLS tests"
	@echo "  test-fast   Run fast tests (skip slow)"
	@echo "  test-slow   Run slow tests (connection stress)"
	@echo "  report      Open Allure report in browser"
	@echo "  clean       Remove cache and report files"
	@echo ""
	@echo "Configuration: framework/proxy/config.yaml"

install:
	pip3 install -r requirements.txt

test:
	python3 -m pytest -v

test-http:
	python3 -m pytest -m http -v

test-https:
	python3 -m pytest -m https -v

test-fast:
	python3 -m pytest -m "not slow" -v

test-slow:
	python3 -m pytest -m slow -v

report:
	allure serve reports/allure-results

clean:
	rm -rf reports/* .pytest_cache/
	find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete
