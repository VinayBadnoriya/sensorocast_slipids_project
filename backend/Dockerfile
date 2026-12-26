FROM python:3.11-slim

WORKDIR /app

# System deps for PyMuPDF (some PDF libraries need libgl, libglib)
RUN apt-get update && apt-get install -y --no-install-recommends \
    libgl1 libglib2.0-0 build-essential \
 && rm -rf /var/lib/apt/lists/*

# Copy backend requirements first (cache layer for pip)
COPY backend/requirements.txt /app/requirements.txt

# Install Python deps — CPU-only torch to avoid 2 GB CUDA bloat
RUN pip install --no-cache-dir --upgrade pip \
 && pip install --no-cache-dir \
      torch --index-url https://download.pytorch.org/whl/cpu \
 && pip install --no-cache-dir -r /app/requirements.txt

# Copy backend code + data (PDFs)
COPY backend/ /app/

# HF Spaces expects port 7860
EXPOSE 7860

# Environment defaults (real secrets come from Space secrets)
ENV VECTOR_DB_PATH=/app/vector_db \
    PORT=7860

# Start FastAPI
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "7860"]