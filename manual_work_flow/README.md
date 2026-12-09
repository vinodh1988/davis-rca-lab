# Manual Dynatrace setup · Davis AI root-cause lab

Set up the library outage exercise in the Dynatrace UI. The configuration has **three service alerts**. Davis analyzes the service dependency chain and correlates alerts when the evidence supports it. This lab uses the Problems app and does not require a Dynatrace Workflows automation or dtctl.

## 1. Start the lab and confirm telemetry

Start the Gateway from the lab folder. Compose starts Catalog, Reservations, and the Collector as dependencies. These commands use the legacy Docker Compose file format already supplied in the project:

```bash
docker-compose -f docker-compose.yml up -d --build rca-library-gateway
curl -fsS http://127.0.0.1:8095/health
docker-compose -f docker-compose.yml run --rm traffic traffic --phase-seconds 3 --interval 0.5
```

For the hosted lab, use the two-file command in [INSTRUCTOR.md](../INSTRUCTOR.md). For a participant’s own deployment, ensure OneAgent collects the container logs and configure OTLP export to the same Dynatrace tenant. The local debug Collector alone displays spans locally.

In **Notebooks**, run [01-find-host.dql](01-find-host.dql) and copy the `HOST-...` ID for the machine running the three services. Run [02-find-services.dql](02-find-services.dql) and copy the separate `SERVICE-...` IDs for Gateway, Reservations, and Catalog.

| Lookup in the shared lab | Verified ID |
| --- | --- |
| OneAgent host used in the log query | `HOST-FD32B9D92BF0EF98` |
| `rca-library-gateway` | `SERVICE-B7F881CE71620D92` |
| `rca-library-reservations` | `SERVICE-BCD785D7DB894715` |
| `rca-library-catalog` | `SERVICE-141D31A75752A682` |

In a new tenant or on another host, use the IDs returned by your own Notebook. Check a trace or the service topology for **Gateway → Reservations → Catalog**. The UI investigation requires a tenant that supports OpenTelemetry root-cause analysis. [Dynatrace OpenTelemetry root-cause requirements](https://docs.dynatrace.com/docs/dynatrace-intelligence/root-cause-analysis/causal-ai-rca-in-ot)

## 2. Create one alert for each service

In **Settings → Analyze and alert → Alerts → All alerts → Custom alerts**, select **New alert → Create your own custom alert → Advanced**. Under **Set scope**, select **Timeseries**. Pick one query from the table, replace `HOST-REPLACE_WITH_YOURS`, and paste it into **Query**.

| Alert title and event name | Query | Event source |
| --- | --- | --- |
| `Davis RCA Lab: gateway errors` | [03-gateway-error-alert.dql](03-gateway-error-alert.dql) | Gateway’s `SERVICE-...` ID |
| `Davis RCA Lab: reservations errors` | [04-reservations-error-alert.dql](04-reservations-error-alert.dql) | Reservations’ `SERVICE-...` ID |
| `Davis RCA Lab: catalog errors` | [05-catalog-error-alert.dql](05-catalog-error-alert.dql) | Catalog’s `SERVICE-...` ID |

Use the same conditions in all three alerts. The query counts HTTP 5xx records in one-minute buckets.

| Alert condition | Value |
| --- | --- |
| Analyzer | Static threshold |
| Threshold | Above `0` |
| Violating samples | `1` |
| Sliding window | `3` minutes |
| Healthy samples to resolve | `2` |
| Query offset | `3` minutes |
| Alert on missing data | Off |

Under **Add details → Create event template**, set the event properties below. Use dedicated name and type fields if the editor shows them.

| Property | Value |
| --- | --- |
| `event.name` | The exact alert name from the table above |
| `event.type` | Select **Error** if shown as a friendly label. The verified Settings API value is `ERROR_EVENT`. |
| `event.description` | For example, “The library Gateway reported HTTP 5xx during the RCA lab.” |
| `dt.smartscape_source.id` | This alert’s own `SERVICE-...` ID. The host ID belongs in the DQL filter. |

Leave `dt.event.allow_davis_merge` out of the manual event properties. If the editor offers a dedicated **Allow merge** control, turn it on. Otherwise, leave merge at the platform default and verify correlation in step 4. The Settings API lab templates specify the merge property explicitly.

Save and enable each alert. The actor or owner must have permission to read the relevant Grail logs and bucket. Keep the root-cause entity unset so Davis determines it from the observed signals. [Advanced custom alerts](https://docs.dynatrace.com/docs/dynatrace-intelligence/anomaly-detection/anomaly-detection-app/configure-an-advanced-ad) · [Davis merge property](https://docs.dynatrace.com/docs/dynatrace-intelligence/root-cause-analysis/event-analysis-and-correlation)

## 3. Trigger the outage

Confirm any old lab problem is closed. From your local Davis lab folder, run:

```bash
docker-compose -f docker-compose.yml run --rm traffic traffic --phase-seconds 120 --interval 2
```

On `softwares`, use `sudo docker compose -f docker-compose.yml -f docker-compose.hosted.yml` followed by the same `run` arguments. Record the printed `run_id`. The traffic starts with baseline, injects a Catalog failure during the outage, and then runs recovery. Allow a few minutes for ingest and detector evaluation.

## 4. Prove detection, correlation, and root cause separately

1. Run [06-verify-service-events.dql](06-verify-service-events.dql). Confirm three `ERROR` events and compare their source IDs with the service map.
2. Run [07-verify-correlated-problem.dql](07-verify-correlated-problem.dql) or open **Problems**. Verify that the same problem links the three events. The query excludes duplicate problem records.
3. Read `root_cause.smartscape_entity`. Compare its ID with the Catalog ID. In the verified run, problem **P-26120993** was titled **Davis RCA Lab: gateway errors**, and Davis selected **Catalog** as the root-cause entity.
4. Run [08-investigate-run-logs.dql](08-investigate-run-logs.dql) with the traffic run ID. Pick a failed request. Verify `catalog_unavailable` at Catalog and `dependency_error` in the two callers.
5. Paste the trace ID into [09-investigate-trace.dql](09-investigate-trace.dql). Inspect the three server spans. Find a later HTTP 200 recovery request, then check when the linked problem closes.

For the hosted replay, use run `87b00a508975` and the Notebook’s absolute range **07:24–07:36 IST on 9 December 2026**. Remove the explicit `from: -2h` when selecting that range. More evidence is in [VERIFICATION.md](../VERIFICATION.md).

## Troubleshoot

| Symptom | Check |
| --- | --- |
| No service IDs | Check trace export, Service Detection, and the Notebook time range. |
| No 5xx alert | Confirm the logs arrived, the host ID is correct, and the alert is enabled. The threshold is a record count. |
| Three events and no correlated problem | Check that each event belongs to its own service, each is an Error, merging is enabled, and the tenant supports OpenTelemetry RCA. |
| A merged problem has no root-cause entity | Confirm the three service dependencies in Smartscape and inspect the raw event source IDs. Record what Davis returned and what the trace independently proves. |

Use [EXERCISE.md](../EXERCISE.md) as the participant worksheet. Disable the three lab alerts if you retire the exercise.
