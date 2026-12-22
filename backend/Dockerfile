# ---- build stage: install dependencies into a virtualenv ----
FROM python:3.13-slim AS build
WORKDIR /app
RUN python -m venv /venv
COPY requirements.txt .
RUN /venv/bin/pip install --no-cache-dir -r requirements.txt

# ---- runtime stage: only the venv + our code, run as a non-root user ----
FROM python:3.13-slim
WORKDIR /app
COPY --from=build /venv /venv
COPY app ./app
COPY samples ./samples
RUN useradd --create-home appuser
USER appuser
ENV PATH="/venv/bin:$PATH" PYTHONUNBUFFERED=1
EXPOSE 8000
# Render sets $PORT; default to 8000 locally
CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000} --proxy-headers"]
