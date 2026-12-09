# Student worksheet · Which service caused the outage?

Allow 30 minutes. Start with the symptom **Library availability returns HTTP 503**. Ask the instructor for the traffic run ID and incident time.

1. **Check the baseline.** Run [logs.dql](dynatrace/logs.dql) with your run ID. Find a successful request and verify the three services return HTTP 200.
2. **Inspect the problem.** In **Problems**, look for recent **Davis RCA Lab** events or problems. Record the problem ID, affected services, and any suggested root cause.
3. **Follow the failed request.** Copy a request ID and find all three log records. Compare the Catalog reason with the two upstream reasons. Copy the trace ID and run [trace.dql](dynatrace/trace.dql) or open Distributed Tracing. Use the spans to confirm call direction.
4. **Compare telemetry with the automated result.** Does Davis point to the service where the failure actually starts? Record how many events were linked and report any missing root-cause field.
5. **Verify recovery.** Find a later HTTP 200 request across the three services and confirm the associated problem resolves after evaluation.

In a Notebook, use:

```dql
fetch dt.davis.problems, from: -2h
| filter contains(event.name, "Davis RCA Lab")
| filter not(dt.davis.is_duplicate)
| sort timestamp desc
| fields display_id, event.name, event.status, dt.davis.event_ids,
    smartscape.affected_entities, root_cause.smartscape_entity
```

## Submit

| Evidence | Your finding |
| --- | --- |
| Problem ID and linked event count | |
| Entity reported by Davis, if any | |
| Failed request ID and trace ID | |
| Service where failure began, with evidence | |
| Recovery request ID and timestamp | |

**Instructor key:** Catalog reports `catalog_unavailable`. Reservations and Gateway report `dependency_error`. All three return 503 for the same request. The trace shows the dependency chain. What Davis reports depends on the tenant's engine and the observed topology.
