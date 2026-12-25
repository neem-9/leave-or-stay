import base64
import json
import os
import urllib.request

BASE = "http://localhost:3000"
USER = "admin"
PASSWORD = os.environ.get("GRAFANA_PASSWORD", "change-me-in-class")
TOKEN = base64.b64encode(f"{USER}:{PASSWORD}".encode()).decode()


def call(method, path, body=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(BASE + path, data=data, method=method)
    req.add_header("Authorization", "Basic " + TOKEN)
    req.add_header("Content-Type", "application/json")
    with urllib.request.urlopen(req) as resp:
        return json.loads(resp.read())


sources = [d for d in call("GET", "/api/datasources") if d["type"] == "prometheus"]
ds = {"type": "prometheus", "uid": sources[0]["uid"]}


def panel(pid, title, expr, x, y, kind="timeseries", unit=None, legend=None, instant=False):
    target = {"refId": "A", "expr": expr, "datasource": ds}
    if legend:
        target["legendFormat"] = legend
    if instant:
        target["instant"] = True
        target["range"] = False
    p = {
        "id": pid, "title": title, "type": kind, "datasource": ds,
        "gridPos": {"h": 8, "w": 12, "x": x, "y": y},
        "targets": [target],
        "fieldConfig": {"defaults": {}, "overrides": []},
    }
    if unit:
        p["fieldConfig"]["defaults"]["unit"] = unit
    if kind == "bargauge":
        p["options"] = {"orientation": "horizontal", "displayMode": "gradient",
                        "reduceOptions": {"calcs": ["lastNotNull"], "fields": "", "values": False}}
    return p


panels = [
    panel(1, "Requests per second",
          'sum(rate(http_requests_total{path="/predict"}[1m]))', 0, 0),
    panel(2, "p95 latency (s)",
          'histogram_quantile(0.95, sum by (le) (rate(http_request_duration_seconds_bucket{path="/predict"}[5m])))',
          12, 0, unit="s"),
    panel(3, "Error rate",
          '(sum(rate(http_requests_total{path="/predict",status=~"5.."}[5m])) or vector(0)) / sum(rate(http_requests_total{path="/predict"}[5m]))',
          0, 8, unit="percentunit"),
    panel(4, "Prediction distribution",
          'sum by (le) (rate(churn_prediction_probability_bucket[5m]))',
          12, 8, kind="bargauge", legend="le={{le}}", instant=True),
    panel(5, "LLM tokens per second",
          'sum(rate(llm_generation_tokens_total[1m]))', 0, 16, legend="generated"),
    panel(6, "LLM request latency p95 (s)",
          'histogram_quantile(0.95, sum by (le) (rate(llm_request_latency_seconds_bucket[5m])))',
          12, 16, unit="s", legend="p95"),
]

dash = {"uid": "churn-api-overview", "title": "churn-api-overview", "panels": panels,
        "time": {"from": "now-30m", "to": "now"}, "refresh": "10s", "schemaVersion": 39}
print(call("POST", "/api/dashboards/db", {"dashboard": dash, "overwrite": True}))

saved = call("GET", "/api/dashboards/uid/churn-api-overview")["dashboard"]
saved["id"] = None
os.makedirs("monitoring", exist_ok=True)
with open("monitoring/dashboard.json", "w") as f:
    json.dump(saved, f, indent=2)
print("saved monitoring/dashboard.json")
