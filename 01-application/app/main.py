import html
import os
import socket
import time
from typing import Any

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, Response
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Gauge, Histogram, generate_latest

APP_NAME = "itk-test-webapp"

HTTP_REQUESTS_TOTAL = Counter(
    "http_requests_total",
    "Total number of HTTP requests",
    ("method", "path", "status"),
)
HTTP_REQUEST_DURATION_SECONDS = Histogram(
    "http_request_duration_seconds",
    "HTTP request duration in seconds",
    ("method", "path"),
)
HTTP_REQUESTS_IN_PROGRESS = Gauge(
    "http_requests_in_progress",
    "Number of HTTP requests currently being processed",
)


def get_host_info() -> dict[str, str]:
    """Return host identity, preferring values injected by the runtime platform."""
    hostname = os.getenv("APP_HOSTNAME") or socket.gethostname()
    host_ip = os.getenv("APP_HOST_IP")

    if not host_ip:
        try:
            host_ip = socket.gethostbyname(hostname)
        except OSError:
            host_ip = "unknown"

    author = os.getenv("AUTHOR", "Not specified")
    return {
        "hostname": hostname,
        "ip_address": host_ip,
        "author": author,
    }


app = FastAPI(
    title="DevOps Test Application",
    description="A small web application for the DevOps test assignment.",
    version="1.0.0",
)


@app.middleware("http")
async def observe_http_requests(request: Request, call_next: Any) -> Response:
    """Collect request count, duration and in-progress metrics."""
    path = request.url.path
    method = request.method
    should_observe = path != "/metrics"
    started_at = time.perf_counter()

    if should_observe:
        HTTP_REQUESTS_IN_PROGRESS.inc()

    status_code = 500
    try:
        response = await call_next(request)
        status_code = response.status_code
        return response
    finally:
        if should_observe:
            route = request.scope.get("route")
            metric_path = getattr(route, "path", None) or "__unmatched__"
            HTTP_REQUESTS_TOTAL.labels(method, metric_path, str(status_code)).inc()
            HTTP_REQUEST_DURATION_SECONDS.labels(method, metric_path).observe(
                time.perf_counter() - started_at
            )
            HTTP_REQUESTS_IN_PROGRESS.dec()


@app.get("/", response_class=HTMLResponse, summary="Application information")
async def index() -> HTMLResponse:
    info = get_host_info()
    page = f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>DevOps test application</title>
  <style>
    :root {{ color-scheme: light dark; font-family: system-ui, sans-serif; }}
    body {{ max-width: 48rem; margin: 4rem auto; padding: 0 1.25rem; line-height: 1.6; }}
    main {{ border: 1px solid #8886; border-radius: 12px; padding: 1.5rem; }}
    h1 {{ margin-top: 0; }}
    dt {{ color: #888; font-size: .9rem; }}
    dd {{ margin: 0 0 1rem; overflow-wrap: anywhere; font-weight: 600; }}
  </style>
</head>
<body>
  <main>
    <h1>DevOps test application</h1>
    <p>Application is running.</p>
    <dl>
      <dt>Hostname</dt><dd>{html.escape(info["hostname"])}</dd>
      <dt>Host IP address</dt><dd>{html.escape(info["ip_address"])}</dd>
      <dt>Author</dt><dd>{html.escape(info["author"])}</dd>
    </dl>
  </main>
</body>
</html>"""
    return HTMLResponse(content=page)


@app.get("/health", summary="Combined health check")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/health/live", summary="Kubernetes liveness probe")
async def liveness() -> dict[str, str]:
    return {"status": "alive"}


@app.get("/health/ready", summary="Kubernetes readiness probe")
async def readiness() -> dict[str, str]:
    return {"status": "ready"}


@app.get("/metrics", include_in_schema=False)
async def metrics() -> Response:
    return Response(content=generate_latest(), media_type=CONTENT_TYPE_LATEST)
