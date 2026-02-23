.PHONY: install test lint format type-check clean

install:
	pip install -r requirements.txt

test:
	pytest test_electric_bill_system.py -v --cov=electric_bill_system

lint:
	flake8 electric_bill_system.py test_electric_bill_system.py
	black --check electric_bill_system.py test_electric_bill_system.py

format:
	black electric_bill_system.py test_electric_bill_system.py

type-check:
	mypy electric_bill_system.py test_electric_bill_system.py

clean:
	rm -rf __pycache__
	rm -rf .pytest_cache
	rm -rf .coverage
	rm -rf htmlcov
	find . -type f -name "*.pyc" -delete 