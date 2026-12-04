FROM python:3.12-slim-bookworm

COPY --from=ghcr.io/astral-sh/uv:latest /uv /bin/uv

WORKDIR /app

COPY api/requirements.txt /app/requirements.txt
RUN uv pip install --system "-r" requirements.txt

COPY api/ /app

RUN useradd --system --uid 10001 --create-home --shell /usr/sbin/nologin healthcore \
    && chown -R healthcore:healthcore /app
USER healthcore

EXPOSE 8001

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8001", "--reload"]
