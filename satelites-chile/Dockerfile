FROM python:3.12-slim
WORKDIR /app
COPY server.py ./
COPY web ./web
RUN useradd --system app && mkdir /data && chown app /data
USER app
ENV PORT=8080 TLE_CACHE=/data/tle.txt PYTHONUNBUFFERED=1
EXPOSE 8080
HEALTHCHECK --interval=30s --timeout=5s CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8080/healthz')"
CMD ["python", "server.py"]
