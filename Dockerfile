FROM python:3.12-slim

WORKDIR /srv
ENV PYTHONUNBUFFERED=1 \
    HF_HOME=/srv/models \
    MODEL_NAME=sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2

# CPU-only PyTorch keeps the image much smaller
RUN pip install --no-cache-dir torch --index-url https://download.pytorch.org/whl/cpu
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Download the model while building, not on a visitor's first upload
RUN python -c "import os; from sentence_transformers import SentenceTransformer; SentenceTransformer(os.environ['MODEL_NAME'])"

COPY app app
COPY static static

# Don't run the server as root
RUN useradd --create-home appuser
USER appuser
ENV HF_HUB_OFFLINE=1

EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "1"]