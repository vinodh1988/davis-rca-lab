# Hosted verification

Verified on 9 December 2026 on `softwares`. The lab runs as an independent Compose project with its Gateway on host loopback port 8095. Both Compose files passed configuration validation with standalone `docker-compose` 1.29.2.

| Check | Result |
| --- | --- |
| Controlled run | `87b00a508975` |
| Client response counts | 35 HTTP 200 in baseline, 35 HTTP 503 during the outage, 35 HTTP 200 during recovery |
| Alert category and scope | Three `ERROR_EVENT` events categorized as `ERROR`, each with its own Smartscape service ID |
| Correlated problem | `P-26120993`, with all three service events in `dt.davis.event_ids` |
| Duplicate records | `P-26120994` and `P-26120995` had `dt.davis.is_duplicate = true`. Filter those out when counting correlated problems. |
| Problem title | `Davis RCA Lab: gateway errors`. The visible symptom came from Gateway. |
| Davis root-cause entity | `SERVICE-141D31A75752A682`, the Catalog service |
| Example failed request | `9a62de0faf4747ebabab6d9bb8e8fe83` |
| Example trace | `0a529eb2acb705f1c2d9e78bc66de374`, six spans including the Catalog server span |

## Reproduce the analysis

1. Open problem `P-26120993` and inspect its linked events and root-cause entity. Compare the problem title with the Catalog root-cause finding.
2. Load the example run in [logs.dql](dynatrace/logs.dql). The Catalog log reports `catalog_unavailable`; the two caller services report `dependency_error`.
3. Load the example trace in [trace.dql](dynatrace/trace.dql). Confirm the dependency chain and all three HTTP 503 server spans.
4. For a historical lab session, remove the DQL query's explicit `from: -2h` and select an absolute Notebook time range around 07:24–07:36 IST on 9 December 2026.
