.PHONY: help install migrate run test shell clean docker-up docker-down celery chaos-test cleanup-reservations

help:
	@echo "Available commands:"
	@echo "  make install              - Install dependencies"
	@echo "  make migrate              - Run database migrations"
	@echo "  make run                  - Start development server"
	@echo "  make test                 - Run all tests"
	@echo "  make shell                - Open Django shell"
	@echo "  make clean                - Remove cache files"
	@echo "  make docker-up            - Start Docker containers"
	@echo "  make docker-down          - Stop Docker containers"
	@echo "  make celery               - Start Celery worker"
	@echo "  make celery-beat          - Start Celery beat scheduler"
	@echo "  make chaos-test           - Run concurrency chaos test"
	@echo "  make cleanup-reservations - Run reservation cleanup command"

install:
	pip install -r requirements.txt

migrate:
	python manage.py makemigrations
	python manage.py migrate

run:
	python manage.py runserver

test:
	python manage.py test

shell:
	python manage.py shell

clean:
	find . -type d -name "__pycache__" -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete

docker-up:
	docker-compose up -d

docker-down:
	docker-compose down

celery:
	celery -A config worker -l info

celery-beat:
	celery -A config beat -l info

chaos-test:
	python scripts/chaos_test.py

cleanup-reservations:
	python manage.py cleanup_expired_reservations
