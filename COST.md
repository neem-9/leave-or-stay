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
