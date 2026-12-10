# BEMO Delivery History

Larger priority numbers are more urgent. This file is append-only.

| Time | Event | Task | Priority | Payload | Pickup | Destination | Detail |
|---|---|---|---:|---|---|---|---|
| 2026-12-08T17:27:42 | ACCEPTED | S1 | 2 | medical item | Pharmacy | Ward | priority 2, authorization 1 |
| 2026-12-08T17:27:42 | ACCEPTED | S2 | 1 | medical item | Laboratory | Reception | priority 1, authorization 1 |
| 2026-12-08T17:27:42 | ACCEPTED | S3 | 1 | medical item | Pharmacy | Emergency | priority 1, authorization 1 |
| 2026-12-08T17:27:42 | STARTED | S1 | 2 | medical item | Pharmacy | Ward | pickup stage; target Pharmacy |
| 2026-12-08T17:27:42 | ROUTE_PLANNED | S1 | 2 | medical item | Pharmacy | Ward | initial: 4.3 m to Pharmacy (dijkstra, 4789 cells expanded) |
| 2026-12-08T17:27:56 | PICKED_UP | S1 | 2 | medical item | Pharmacy | Ward | medical item collected at Pharmacy |
| 2026-12-08T17:27:58 | ROUTE_PLANNED | S1 | 2 | medical item | Pharmacy | Ward | initial: 6.5 m to Ward (dijkstra, 14000 cells expanded) |
| 2026-12-08T17:28:25 | COMPLETED | S1 | 2 | medical item | Pharmacy | Ward | medical item delivered to Ward |
| 2026-12-08T17:28:26 | STARTED | S2 | 1 | medical item | Laboratory | Reception | pickup stage; target Laboratory |
| 2026-12-08T17:28:26 | ROUTE_PLANNED | S2 | 1 | medical item | Laboratory | Reception | initial: 10.7 m to Laboratory (dijkstra, 26984 cells expanded) |
| 2026-12-08T17:29:08 | PICKED_UP | S2 | 1 | medical item | Laboratory | Reception | medical item collected at Laboratory |
| 2026-12-08T17:29:10 | ROUTE_PLANNED | S2 | 1 | medical item | Laboratory | Reception | initial: 7.5 m to Reception (dijkstra, 22252 cells expanded) |
| 2026-12-08T17:29:42 | COMPLETED | S2 | 1 | medical item | Laboratory | Reception | medical item delivered to Reception |
| 2026-12-08T17:29:43 | STARTED | S3 | 1 | medical item | Pharmacy | Emergency | pickup stage; target Pharmacy |
| 2026-12-08T17:29:44 | ROUTE_PLANNED | S3 | 1 | medical item | Pharmacy | Emergency | initial: 13.5 m to Pharmacy (dijkstra, 33456 cells expanded) |
| 2026-12-08T17:30:01 | REPLANNED | S3 | 1 | medical item | Pharmacy | Emergency | route blocked by a static obstacle: 10.0 m to Pharmacy (dijkstra, 28024 cells expanded) |
| 2026-12-08T17:30:32 | PICKED_UP | S3 | 1 | medical item | Pharmacy | Emergency | medical item collected at Pharmacy |
| 2026-12-08T17:30:35 | ROUTE_PLANNED | S3 | 1 | medical item | Pharmacy | Emergency | initial: 14.1 m to Emergency (dijkstra, 36318 cells expanded) |
| 2026-12-08T17:31:19 | COMPLETED | S3 | 1 | medical item | Pharmacy | Emergency | medical item delivered to Emergency |
