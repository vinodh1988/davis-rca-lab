# Davis AI Root-Cause Lab

A standalone library availability exercise. Calls travel through **Gateway → Reservations → Catalog**. Only Catalog originates a failure during the simulated outage. All three services return HTTP 503 during the outage and HTTP 200 during baseline and recovery.

Students identify the affected services, use trace evidence to locate the first failure, and compare their conclusion with the root-cause entity reported by Dynatrace.

| Asset | Purpose |
| --- | --- |
| `app.py` | Service roles, phase-based failure, traffic driver, structured logs, and OpenTelemetry spans |
| `Dockerfile`, `docker-compose.yml`, `otel-collector.yml` | Self-contained Docker lab with local trace logging |
| `docker-compose.hosted.yml` | Optional connection to the hosted VM's private telemetry network |
| `dynatrace/` | Service discovery, logs, traces, and a generator for three service-scoped ERROR detectors |
| [INSTRUCTOR.md](INSTRUCTOR.md) | Deployment, detector configuration, and troubleshooting |
| [Manual Dynatrace setup](manual_work_flow/README.md) | Paste-ready queries and UI instructions for all three Davis alerts |
| [Participant HTML guide](participant-guide.html) | Shareable, standalone instructions for the class |
| [EXERCISE.md](EXERCISE.md) | Student instructions and investigation worksheet |
| [VERIFICATION.md](VERIFICATION.md) | Confirmed problem, root-cause entity, and example request |

## Quick start

Run from this folder. The API publishes only to loopback. The Compose file uses legacy format 2.4.

```bash
docker-compose -f docker-compose.yml config -q
docker-compose -f docker-compose.yml up -d --build rca-library-gateway
curl -fsS http://127.0.0.1:8095/health
docker-compose -f docker-compose.yml run --rm traffic traffic --phase-seconds 3 --interval 0.5
```

Use `docker compose` on a current installation. For the full Dynatrace exercise, follow the instructor guide before running a longer traffic cycle.
