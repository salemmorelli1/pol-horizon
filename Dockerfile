FROM python:3.12-slim AS builder
WORKDIR /build
COPY pyproject.toml README.md ./
COPY src/ src/
RUN python -m pip wheel --no-cache-dir --wheel-dir /wheels .

FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
RUN --mount=type=bind,from=builder,source=/wheels,target=/wheels \
    python -m pip install --no-cache-dir --no-index --find-links=/wheels pol-horizon \
    && useradd --create-home --uid 10001 horizon
USER horizon
WORKDIR /home/horizon
EXPOSE 8006
HEALTHCHECK --interval=10s --timeout=3s --start-period=5s --retries=3 CMD ["python","-c","from urllib.request import urlopen; urlopen('http://127.0.0.1:8006/healthz',timeout=2).read()"]
CMD ["python","-m","uvicorn","pol_horizon.api.main:create_app","--factory","--host","0.0.0.0","--port","8006"]
