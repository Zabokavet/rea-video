# Build from the repository root:  docker build -f kreyoldub/Dockerfile -t kreyoldub .
FROM python:3.12-slim
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY kreyoldub/requirements.txt kreyoldub/requirements.txt
RUN pip install --no-cache-dir -r kreyoldub/requirements.txt
# rea_video provides the local dialogue/background separation model wrapper
COPY rea_video/__init__.py rea_video/util.py rea_video/stems.py rea_video/
COPY kreyoldub kreyoldub
ENV KREYOLDUB_DATA_DIR=/data REA_VIDEO_MODELS=/data/models PORT=8000
VOLUME /data
EXPOSE 8000
# Refuses to start on 0.0.0.0 without KREYOLDUB_PASSWORD, so the app is never exposed unprotected.
CMD ["sh", "-c", "python -m kreyoldub --host 0.0.0.0 --port ${PORT}"]
