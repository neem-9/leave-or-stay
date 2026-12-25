# Cost estimate: churn-api on Azure

Prices are Azure pay-as-you-go prices for East US, in USD, checked on 2026-12-18. They are estimates, not a quote.

## Option A: AKS (Kubernetes) with 2 small nodes

| Item | Monthly cost (USD) |
|---|---|
| 2 small VM nodes (B2s, Linux, 730 hours at 0.0416 per hour each) | $60.74 |
| Standard Load Balancer (first 5 rules, 0.025 per hour) | $18.25 |
| Monitoring (Azure Monitor, about 5 GB logs, inside the free 5 GB) | $0 |
| **Total** | **$78.99** |

Not included: node OS disks, public IP address, outbound traffic. The real bill is a bit higher.

## Option B: Azure Container Apps (scales to zero)

Assumption: 100,000 requests per month, 0.1 s each, 0.5 vCPU and 1 GiB.

| Item | Monthly cost (USD) |
|---|---|
| Compute (about 5,000 vCPU-seconds, inside the free grant) | $0 |
| Requests (inside the 2 million free) | $0 |
| **Total** | **$0** |

## When each choice wins

- AKS wins when traffic is steady and high, or when we need full control (Argo CD, Prometheus, custom network).
- Container Apps wins when traffic is low or spiky, because it scales to zero and costs almost nothing when idle.
- The trade-off: Container Apps may be slow on the first request after idle (cold start, the model must load), and AKS costs money all month even when nobody calls it.

# Lab 6: cost of serving an LLM

The model is qwen2.5:3b, served with Ollama behind my gateway. The cloud-size run uses the same image on my laptop, limited to 2 vCPU and 4 GiB. The price is 0.216 USD per hour, which is what Azure Container Apps charges for that size while running (checked from the lab sheet).

## Benchmark: laptop and cloud size

| Run | Concurrency | TTFT median (s) | Tokens per second | Cost per 1M tokens (USD) |
|---|---|---|---|---|
| My laptop, CPU (Part 1) | 1 | 0.07 | 15.9 | not priced (my own machine) |
| My laptop, CPU (Part 1) | 4 | 10.33 | 19.7 | not priced (my own machine) |
| Cloud size, 2 vCPU and 4 GiB (Part 2) | 1 | 0.49 | 2.4 | 25.44 |
| Cloud size, 2 vCPU and 4 GiB (Part 2) | 4 | 42.04 | 2.9 | 20.52 |

TTFT means time to first token. The laptop run used the default 128 tokens per answer. The cloud-size run used 64 tokens per answer (`--max-tokens 64`) to save time.

Formula: cost per 1M tokens = price per hour / (tokens per second x 3600) x 1,000,000.

## What I learned from the numbers

- The cloud size is about 6.6 times slower than my laptop at concurrency 1 (2.4 against 15.9 tokens per second), because it has only 2 CPU cores.
- With 4 requests at once, the speed grows only a little (2.4 to 2.9). The requests wait in a queue. The first token takes 42 seconds. The cost per token looks lower (20.52), but the users wait much longer.
- If the server runs all month, it costs 0.216 x 730 = 157.68 USD, even when nobody uses it.

## Cold start

The container answered after 6.0 seconds (time until /v1/models works). Scale to zero costs nothing when idle, but the first request waits at least this long. The first real question can take longer, because the model has to load into memory. I did not measure that part.

## When a hosted API is cheaper

A hosted API is cheaper when traffic is low or comes in bursts, because I pay per token and nothing while it is idle. My own CPU server costs 157.68 USD a month even with no users, and it gives only 2.4 tokens per second. Running my own server makes sense when traffic is steady and high, or when the data must stay with me.

## Monitoring

Prometheus reads the gateway metrics (llm_generation_tokens_total and llm_request_latency_seconds). The dashboard churn-api-overview has two new panels: LLM tokens per second, and LLM request latency p95.
