.PHONY: install test build clean

install:
	pip install -r requirements.txt
	pip install -e .

test:
	python tests/test_basic.py

build:
	python build.py

clean:
	rmdir /s /q build dist __pycache__ 2>nul || true
	del /q *.spec.bak 2>nul || true

dev:
	pip install -e .
	python tests/test_basic.py
