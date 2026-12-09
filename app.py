"""A small library checkout dependency chain for a controlled RCA exercise."""
import argparse
import json
import os
import time
from collections import Counter
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
from uuid import uuid4

from opentelemetry import propagate, trace
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.trace import SpanKind, StatusCode

LAB = "davis-rca-lab"
SERVICES = ("rca-library-gateway", "rca-library-reservations", "rca-library-catalog")
PHASES = ("baseline", "outage", "recovery")
TRACER = trace.get_tracer(LAB)
HEADER_FIELDS = {"X-Lab-Run": "run_id", "X-Lab-Phase": "phase", "X-Request-Id": "request_id"}


def emit(event, role, **fields):
    current = trace.get_current_span().get_span_context()
    record = {"lab": LAB, "event": event, "service": role, **fields}
    if current.is_valid:
        record["trace_id"] = f"{current.trace_id:032x}"
    print(json.dumps(record, separators=(",", ":")), flush=True)


def call_service(target, fields):
    path = "/availability"
    headers = {header: fields[key] for header, key in HEADER_FIELDS.items()}
    with TRACER.start_as_current_span("GET " + path, kind=SpanKind.CLIENT, attributes={
        "server.address": target, "server.port": 8080, "http.request.method": "GET",
        "lab.run_id": fields["run_id"], "lab.phase": fields["phase"],
    }) as span:
        propagate.inject(headers)
        try:
            with urlopen(Request(f"http://{target}:8080{path}", headers=headers), timeout=3) as response:
                status = response.status
        except HTTPError as error:
            status = error.code
            error.close()
        except (TimeoutError, URLError):
            status = 502
        span.set_attribute("http.response.status_code", status)
        if status >= 500:
            span.set_status(StatusCode.ERROR)
        return status


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *_args):
        return

    def reply(self, status):
        body = json.dumps({"available": status == 200}).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == "/health":
            self.reply(200)
            return
        if self.path != "/availability":
            self.reply(404)
            return
        fields = {key: self.headers.get(header, "") for header, key in HEADER_FIELDS.items()}
        if not all(0 < len(value) <= 80 for value in fields.values()) or fields["phase"] not in PHASES:
            self.reply(400)
            return

        role = self.server.role
        start = time.monotonic()
        with TRACER.start_as_current_span("GET /availability", kind=SpanKind.SERVER,
            context=propagate.extract(self.headers), attributes={
                "http.request.method": "GET", "http.route": "/availability",
                "lab.run_id": fields["run_id"], "lab.phase": fields["phase"],
                "lab.request_id": fields["request_id"],
            }) as span:
            injected = role == SERVICES[2] and fields["phase"] == "outage"
            if role == SERVICES[2]:
                status = 503 if injected else 200
            else:
                status = call_service(SERVICES[SERVICES.index(role) + 1], fields)
            span.set_attribute("http.response.status_code", status)
            if status >= 500:
                span.set_status(StatusCode.ERROR)
            reason = "catalog_unavailable" if injected else "dependency_error" if status >= 500 else "available"
            emit("availability", role, **fields, http_status=status, reason=reason,
                 duration_ms=round((time.monotonic() - start) * 1000, 2),
                 observed_at=datetime.now(timezone.utc).isoformat())
            self.reply(status)


def run_traffic(seconds, interval, run_id):
    for phase in PHASES:
        counts = Counter()
        deadline = time.monotonic() + seconds
        while time.monotonic() < deadline:
            fields = {"run_id": run_id, "phase": phase, "request_id": uuid4().hex}
            counts[call_service(SERVICES[0], fields)] += 1
            time.sleep(interval)
        emit("phase_summary", "rca-library-traffic", run_id=run_id, phase=phase, statuses=dict(counts))
        expected = 503 if phase == "outage" else 200
        if set(counts) != {expected}:
            return 1
    return 0


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("role", choices=(*SERVICES, "traffic"))
    parser.add_argument("--phase-seconds", type=int, default=120)
    parser.add_argument("--interval", type=float, default=2)
    args = parser.parse_args()
    if not 2 <= args.phase_seconds <= 900 or not 0.25 <= args.interval <= 30:
        parser.error("Use phase seconds between 2 and 900 and an interval between 0.25 and 30 seconds.")

    role = "rca-library-traffic" if args.role == "traffic" else args.role
    provider = TracerProvider(resource=Resource.create({"service.name": role, "service.namespace": LAB}))
    exporter = OTLPSpanExporter(endpoint=os.environ["OTEL_EXPORTER_OTLP_TRACES_ENDPOINT"], timeout=3)
    provider.add_span_processor(BatchSpanProcessor(exporter, max_queue_size=256, max_export_batch_size=64, schedule_delay_millis=500))
    trace.set_tracer_provider(provider)
    if args.role == "traffic":
        try:
            return run_traffic(args.phase_seconds, args.interval, uuid4().hex[:12])
        finally:
            provider.shutdown()

    with ThreadingHTTPServer(("0.0.0.0", 8080), Handler) as server:
        server.role = role
        server.serve_forever()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
