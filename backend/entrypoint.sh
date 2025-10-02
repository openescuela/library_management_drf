#!/bin/sh

set -e  # Exit on error

echo "Waiting for Postgres to be ready..."
while ! nc -z $DB_HOST $DB_PORT; do
  sleep 1
done

echo "Applying migrations..."
python manage.py makemigrations
python manage.py migrate

echo "Collecting static files..."
python manage.py collectstatic --noinput || true

echo "Starting Gunicorn..."
exec gunicorn library_project.wsgi:application --bind 0.0.0.0:8000 --workers 3
