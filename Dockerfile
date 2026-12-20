FROM python:3.12-slim
WORKDIR /app
LABEL wasl.runtime="orientation-v1"
COPY requirements.txt .
COPY infrastructure/requirements-linux.lock /tmp/dependencies.lock
RUN --mount=type=bind,target=/build if ls /build/.local/wheels/fastapi-*.whl >/dev/null 2>&1; then pip install --no-index --find-links=/build/.local/wheels -r /tmp/dependencies.lock; else pip install --no-cache-dir -r /tmp/dependencies.lock; fi
ARG MATCH_ENCODER=lexical
RUN --mount=type=bind,target=/build if [ "$MATCH_ENCODER" = "minilm" ]; then pip install --no-cache-dir --find-links=/build/.local/wheels -r /build/ai/embeddings/requirements.txt; fi
COPY backend backend
COPY ai ai
COPY pipelines pipelines
COPY frontend frontend
COPY data/references data/references
USER 65534
CMD ["python","-m","uvicorn","backend.app.main:app","--host","0.0.0.0","--port","8000"]

