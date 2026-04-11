FROM python:3.12-slim

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

COPY requirements/pipeline.txt requirements/pipeline.txt
COPY requirements/base.txt requirements/base.txt
RUN pip install --no-cache-dir -r requirements/pipeline.txt

COPY src/ src/
COPY config/ config/

CMD ["python", "-m", "src.pipeline.main"]
