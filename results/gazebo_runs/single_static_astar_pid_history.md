# BEMO Delivery History

Larger priority numbers are more urgent. This file is append-only.

| Time | Event | Task | Priority | Payload | Pickup | Destination | Detail |
|---|---|---|---:|---|---|---|---|
| 2026-12-02T17:31:04 | ACCEPTED | S1 | 2 | medical item | Pharmacy | Ward | priority 2, authorization 1 |
| 2026-12-02T17:31:04 | ACCEPTED | S2 | 1 | medical item | Laboratory | Reception | priority 1, authorization 1 |
| 2026-12-02T17:31:04 | STARTED | S1 | 2 | medical item | Pharmacy | Ward | pickup stage; target Pharmacy |
| 2026-12-02T17:31:04 | ROUTE_PLANNED | S1 | 2 | medical item | Pharmacy | Ward | initial: 4.3 m to Pharmacy (astar, 670 cells expanded) |
| 2026-12-02T17:31:04 | ACCEPTED | S3 | 1 | medical item | Pharmacy | Emergency | priority 1, authorization 1 |
| 2026-12-02T17:31:13 | PICKED_UP | S1 | 2 | medical item | Pharmacy | Ward | medical item collected at Pharmacy |
| 2026-12-02T17:31:15 | ROUTE_PLANNED | S1 | 2 | medical item | Pharmacy | Ward | initial: 6.6 m to Ward (astar, 1290 cells expanded) |
| 2026-12-02T17:31:21 | REPLANNED | S1 | 2 | medical item | Pharmacy | Ward | route blocked by a static obstacle: 6.5 m to Ward (astar, 2490 cells expanded) |
| 2026-12-02T17:31:36 | COMPLETED | S1 | 2 | medical item | Pharmacy | Ward | medical item delivered to Ward |
| 2026-12-02T17:31:37 | STARTED | S2 | 1 | medical item | Laboratory | Reception | pickup stage; target Laboratory |
| 2026-12-02T17:31:37 | ROUTE_PLANNED | S2 | 1 | medical item | Laboratory | Reception | initial: 10.6 m to Laboratory (astar, 1998 cells expanded) |
| 2026-12-02T17:31:51 | REPLANNED | S2 | 1 | medical item | Laboratory | Reception | a moving obstacle stays on the route: 8.0 m to Laboratory (astar, 1919 cells expanded) |
| 2026-12-02T17:32:09 | PICKED_UP | S2 | 1 | medical item | Laboratory | Reception | medical item collected at Laboratory |
| 2026-12-02T17:32:11 | ROUTE_PLANNED | S2 | 1 | medical item | Laboratory | Reception | initial: 7.5 m to Reception (astar, 2882 cells expanded) |
| 2026-12-02T17:32:18 | REPLANNED | S2 | 1 | medical item | Laboratory | Reception | route blocked by a static obstacle: 7.9 m to Reception (astar, 5369 cells expanded) |
| 2026-12-02T17:32:37 | COMPLETED | S2 | 1 | medical item | Laboratory | Reception | medical item delivered to Reception |
| 2026-12-02T17:32:38 | STARTED | S3 | 1 | medical item | Pharmacy | Emergency | pickup stage; target Pharmacy |
| 2026-12-02T17:32:38 | ROUTE_PLANNED | S3 | 1 | medical item | Pharmacy | Emergency | initial: 13.6 m to Pharmacy (astar, 6289 cells expanded) |
| 2026-12-02T17:32:55 | REPLANNED | S3 | 1 | medical item | Pharmacy | Emergency | a moving obstacle stays on the route: 9.3 m to Pharmacy (astar, 3062 cells expanded) |
| 2026-12-02T17:33:18 | PICKED_UP | S3 | 1 | medical item | Pharmacy | Emergency | medical item collected at Pharmacy |
| 2026-12-02T17:33:20 | ROUTE_PLANNED | S3 | 1 | medical item | Pharmacy | Emergency | initial: 14.8 m to Emergency (astar, 8005 cells expanded) |
| 2026-12-02T17:33:36 | REPLANNED | S3 | 1 | medical item | Pharmacy | Emergency | route blocked by a static obstacle: 8.4 m to Emergency (astar, 3199 cells expanded) |
| 2026-12-02T17:33:56 | COMPLETED | S3 | 1 | medical item | Pharmacy | Emergency | medical item delivered to Emergency |
