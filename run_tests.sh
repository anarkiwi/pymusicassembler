#!/bin/sh
set -e
black --check src/pymusicassembler tests scripts
pylint src/pymusicassembler tests scripts
pysayme check --behaviour
pytest -p no:pysayme -n auto --dist=worksteal --cov=pymusicassembler --cov-report=term-missing --cov-fail-under=85
