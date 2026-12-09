# Instructor setup

## 1. Route telemetry

Use the commands in [README.md](README.md). The local Collector prints spans. For a fresh remote deployment, set `RCA_OTLP_ENDPOINT` and `RCA_OTLP_HEADERS` to your Dynatrace OTLP/HTTP endpoint and credentials before creating the containers. Use the ignored `.env` file and enable OneAgent container log collection. [OTLP ingest reference](https://docs.dynatrace.com/docs/dynatrace-api/environment-api/opentelemetry/post-traces)

On `softwares`, the checkout is `~/davis-rca-lab`. Its optional Compose override reaches the existing Collector and OneAgent relay over a private Docker network. The configured endpoint is `http://otel-collector:4318/v1/traces`.

```bash
cd ~/davis-rca-lab
sudo docker compose -f docker-compose.yml -f docker-compose.hosted.yml up -d --build rca-library-gateway
curl -fsS http://127.0.0.1:8095/health
sudo docker compose -f docker-compose.yml -f docker-compose.hosted.yml run --rm traffic traffic --phase-seconds 3 --interval 0.5
```

## 2. Identify the services in Dynatrace

Run [service-ids.dql](dynatrace/service-ids.dql) in a Notebook. Find the three distinct `SERVICE-...` IDs for Gateway, Reservations, and Catalog. Check both adjacent service relationships in Smartscape and follow an example end-to-end trace. Copy the OneAgent log's `dt.smartscape.host` as the detector's host scope.

OpenTelemetry RCA starts at SaaS 1.349 and is available by default for the Enhanced group. Some Standard and Intermediate environments require Dynatrace Support to enable it. Service detection and ingestion can work before this feature is enabled. [Dynatrace's OpenTelemetry RCA prerequisites](https://docs.dynatrace.com/docs/dynatrace-intelligence/root-cause-analysis/causal-ai-rca-in-ot)

## 3. Create the three service-scoped alerts

For a Dynatrace UI-only setup, start with the [manual setup kit](manual_work_flow/README.md).

Run the renderer with your real service and host IDs and an actor UUID with Grail log read permissions. Replace every example ID below.

```bash
python dynatrace/build_detectors.py --host HOST-YOURHOSTID \
  --actor YOUR_ACTOR_UUID --gateway SERVICE-GATEWAYID \
  --reservations SERVICE-RESERVATIONSID --catalog SERVICE-CATALOGID --out rendered
dtctl apply -f rendered/catalog.json
dtctl apply -f rendered/reservations.json
dtctl apply -f rendered/gateway.json
```

Each detector counts one service’s HTTP 5xx logs per minute. The threshold is above zero, with one violating sample in three minutes, two healthy samples to resolve, and a three-minute query offset. Each deployed detector uses API event type `ERROR_EVENT` (the error category in causal analysis), allows correlation, and carries that service's `dt.smartscape_source.id`. The configuration leaves the root-cause entity for Davis to determine. A generic `CUSTOM_ALERT` does not start OpenTelemetry root-cause search. [Dynatrace event type requirements](https://docs.dynatrace.com/docs/dynatrace-intelligence/root-cause-analysis/causal-ai-rca-in-ot)

## 4. Run a controlled incident and verify

```bash
docker-compose -f docker-compose.yml run --rm traffic traffic --phase-seconds 120 --interval 2
```

On the hosted VM include both Compose files and use the plugin. The traffic generator runs baseline, outage, and recovery for two minutes each. Copy the printed run ID. Allow for log ingestion and evaluation, open **Problems**, and follow [the student exercise](EXERCISE.md).

Three triggered events prove detection. Multiple event IDs in one problem show correlation. A populated `root_cause.smartscape_entity` is evidence of attribution. If you see separate problems, verify the service IDs, event types, overlapping timestamps, topology, and RCA engine support.

## 5. Repeat or stop

Wait for the previous problem to close before another run. For a comparison, an instructor can temporarily disable just the Reservations detector before a fresh run and compare the number of linked events. Restore it afterward.

To retire the exercise, bring down only this Compose project and disable the three **Davis RCA Lab** detectors in Anomaly Detection.
