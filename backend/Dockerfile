# Dockerfile
FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE 1
ENV PYTHONUNBUFFERED 1

WORKDIR /code

# System dependencies
RUN apt-get update && apt-get install -y build-essential libpq-dev netcat-openbsd --no-install-recommends && rm -rf /var/lib/apt/lists/*

# Copy requirements and install
COPY requirements.txt /code/
RUN pip install --upgrade pip
RUN pip install -r requirements.txt

# Copy project
COPY . /code/

# Make entrypoint.sh executable
RUN chmod +x /code/entrypoint.sh

# Make static and media folders
RUN mkdir -p /code/staticfiles /code/media

EXPOSE 8000

# Entrypoint
ENTRYPOINT ["/code/entrypoint.sh"]
