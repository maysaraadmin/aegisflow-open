.PHONY: install setup test lint run clean deploy ui ui-install ui-start

install:
	pip install -r requirements/base.txt
	pip install -r requirements/ai.txt
	pip install -r requirements/dev.txt

setup:
	chmod +x scripts/setup_environment.sh
	./scripts/setup_environment.sh
	docker-compose up -d postgres redis minio
	python scripts/init_database.py

test:
	pytest src/tests/ -v --cov=src --cov-report=html --cov-report=term

lint:
	black src/ --check
	flake8 src/
	mypy src/

format:
	black src/
	isort src/

run:
	docker-compose up --build

run-local:
	uvicorn src.main:app --reload --host 0.0.0.0 --port 8000

run-pipeline:
	python -m src.pipelines.ticket_intelligence

run-worker:
	python -m src.orchestration.worker_pool

monitor:
	open http://localhost:3000  # Grafana
	open http://localhost:9090  # Prometheus
	open http://localhost:4200  # Prefect UI

clean:
	find . -type d -name "__pycache__" -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete
	rm -rf .pytest_cache .coverage htmlcov
	docker-compose down -v

deploy:
	docker build -t aegisflow:latest .
	docker-compose -f docker-compose.prod.yml up -d

logs:
	docker-compose logs -f aegisflow

db-migrate:
	alembic upgrade head

db-seed:
	python scripts/seed_data.py

backup:
	python scripts/backup_data.py

health:
	python scripts/health_check.py

ui-install:
	cd ui && npm install

ui-start:
	cd ui && npm run dev

ui: ui-install ui-start
