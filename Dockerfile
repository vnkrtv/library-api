FROM python:3.10-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1
WORKDIR /service
COPY requirements.txt .
RUN pip install -r requirements.txt \
    && useradd --create-home --uid 10001 library \
    && mkdir /service/data && chown library:library /service/data
COPY --chown=library:library app ./app
COPY --chown=library:library alembic ./alembic
COPY --chown=library:library alembic.ini .
USER library
EXPOSE 8000
CMD ["uvicorn", "app.main:create_app", "--factory", "--host", "0.0.0.0", "--port", "8000", "--no-proxy-headers"]
