# Hosted hall API (Fly). Local development uses the venv, not this image.
FROM python:3.12-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

# Soft-launch Sentry release tag. Pass at deploy:
#   --build-arg SENTRY_RELEASE="bsj-hostel-api@$(git rev-parse HEAD)"
ARG SENTRY_RELEASE=
ENV SENTRY_RELEASE=${SENTRY_RELEASE}

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app ./app
COPY openapi.yaml .
COPY start.sh .
RUN chmod +x start.sh

EXPOSE 8000
CMD ["./start.sh"]
