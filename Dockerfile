FROM python:3.12-slim
WORKDIR /srv
ENV OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
COPY app/requirements.txt app/
RUN pip install --no-cache-dir -r app/requirements.txt
COPY app/ app/
COPY demo_documents/ demo_documents/
COPY data/documents/ data/documents/
COPY data/database/lanesure_claims.db data/database/
USER 10001
CMD ["python","app/app.py"]
