FROM python:3.12-slim

WORKDIR /app

# Dependencias del sistema para Pillow (conversión WebP) y PostgreSQL.
# Git ya no vive en el contenedor: el git pull del auto-despliegue lo hace el host (RPi).
RUN apt-get update && apt-get install -y --no-install-recommends \
    libwebp-dev \
    libjpeg-dev \
    zlib1g-dev \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY alembic.ini .
COPY ./app ./app
RUN mkdir -p /app/media

EXPOSE 8000

# --reload recarga en <0.5s cualquier cambio en /app/app sin reconstruir el contenedor
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--reload"]
