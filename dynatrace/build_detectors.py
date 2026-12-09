"""Render three service-scoped ERROR detectors for the Davis lab."""
import argparse
import json
import re
from pathlib import Path
from uuid import UUID

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--host", required=True)
parser.add_argument("--actor", required=True, type=UUID)
parser.add_argument("--gateway", required=True)
parser.add_argument("--reservations", required=True)
parser.add_argument("--catalog", required=True)
parser.add_argument("--out", required=True, type=Path)
args = parser.parse_args()

if not re.fullmatch(r"HOST-[A-Fa-f0-9]{16}", args.host):
    parser.error("Enter the host ID from the OneAgent log records.")
entities = {"gateway": args.gateway, "reservations": args.reservations, "catalog": args.catalog}
if len(set(entities.values())) != len(entities) or not all(
        re.fullmatch(r"SERVICE-[A-Fa-f0-9]{16}", value) for value in entities.values()):
    parser.error("Supply three distinct Smartscape SERVICE IDs.")
query_template = Path(__file__).with_name("detector.dql").read_text(encoding="utf-8").strip()
args.out.mkdir(parents=True, exist_ok=True)
for role, source in entities.items():
    title = f"Davis RCA Lab: {role} errors"
    inputs = {
        "query": query_template.replace("__HOST__", args.host)
                    .replace("__SERVICE__", f"rca-library-{role}"),
        "threshold": "0", "alertCondition": "ABOVE", "alertOnMissingData": "false",
        "violatingSamples": "1", "slidingWindow": "3", "dealertingSamples": "2",
    }
    event_properties = {
        "event.name": title,
        "event.description": f"The library {role} reported an HTTP 5xx during the RCA lab.",
        "event.type": "ERROR_EVENT",
        "dt.event.allow_davis_merge": "true",
        "dt.smartscape_source.id": source,
    }
    detector = {
        "schemaId": "builtin:davis.anomaly-detectors",
        "scope": "environment",
        "value": {
            "enabled": True,
            "title": title,
            "source": "Davis RCA Lab",
            "description": "Correlate ERROR events across the isolated library service chain.",
            "executionSettings": {"actor": str(args.actor), "queryOffset": 3},
            "analyzer": {
                "name": "dt.statistics.ui.anomaly_detection.StaticThresholdAnomalyDetectionAnalyzer",
                "input": [{"key": key, "value": value} for key, value in inputs.items()],
            },
            "eventTemplate": {"properties": [
                {"key": key, "value": value} for key, value in event_properties.items()
            ]},
        },
    }
    (args.out / f"{role}.json").write_text(json.dumps(detector, indent=2) + "\n", encoding="utf-8")
