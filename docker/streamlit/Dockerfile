FROM python:3.12-slim

WORKDIR /app

COPY requirements/base.txt requirements/base.txt
COPY requirements/dashboard.txt requirements/dashboard.txt
COPY requirements/pipeline.txt requirements/pipeline.txt
RUN pip install --no-cache-dir -r requirements/dashboard.txt -r requirements/pipeline.txt

COPY src/ src/
COPY config/ config/

EXPOSE 8501

CMD ["streamlit", "run", "src/dashboard/app.py", "--server.port=8501", "--server.address=0.0.0.0"]
