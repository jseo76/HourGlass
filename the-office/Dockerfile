FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    OFFICE_HOST=0.0.0.0

WORKDIR /app
RUN useradd --create-home --uid 10001 office

COPY python/requirements.txt python/requirements.txt
RUN pip install --no-cache-dir -r python/requirements.txt

# Same layout as the repo: the server finds ../html from python/
COPY python python
COPY html html
# the volumes mount over these two folders; creating them here makes new volumes writable by the office user
RUN mkdir -p /app/python/workspace /app/python/data && chown -R office:office /app

USER office
WORKDIR /app/python
EXPOSE 8000
CMD ["python", "run.py", "serve"]
