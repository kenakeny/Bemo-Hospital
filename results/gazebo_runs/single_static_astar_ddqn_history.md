# BEMO Delivery History

Larger priority numbers are more urgent. This file is append-only.

| Time | Event | Task | Priority | Payload | Pickup | Destination | Detail |
|---|---|---|---:|---|---|---|---|
| 2026-12-02T11:52:27 | ACCEPTED | S1 | 2 | medical item | Pharmacy | Ward | priority 2, authorization 1 |
| 2026-12-02T11:52:27 | ACCEPTED | S2 | 1 | medical item | Laboratory | Reception | priority 1, authorization 1 |
| 2026-12-02T11:52:27 | ACCEPTED | S3 | 1 | medical item | Pharmacy | Emergency | priority 1, authorization 1 |
| 2026-12-02T11:52:27 | STARTED | S1 | 2 | medical item | Pharmacy | Ward | pickup stage; target Pharmacy |
| 2026-12-02T11:52:27 | ROUTE_PLANNED | S1 | 2 | medical item | Pharmacy | Ward | initial: 4.3 m to Pharmacy (astar, 670 cells expanded) |
| 2026-12-02T11:52:38 | PICKED_UP | S1 | 2 | medical item | Pharmacy | Ward | medical item collected at Pharmacy |
| 2026-12-02T11:52:40 | ROUTE_PLANNED | S1 | 2 | medical item | Pharmacy | Ward | initial: 7.0 m to Ward (astar, 2418 cells expanded) |
| 2026-12-02T11:53:00 | COMPLETED | S1 | 2 | medical item | Pharmacy | Ward | medical item delivered to Ward |
| 2026-12-02T11:53:01 | STARTED | S2 | 1 | medical item | Laboratory | Reception | pickup stage; target Laboratory |
| 2026-12-02T11:53:01 | ROUTE_PLANNED | S2 | 1 | medical item | Laboratory | Reception | initial: 10.9 m to Laboratory (astar, 2076 cells expanded) |
| 2026-12-02T11:53:34 | PICKED_UP | S2 | 1 | medical item | Laboratory | Reception | medical item collected at Laboratory |
| 2026-12-02T11:53:36 | ROUTE_PLANNED | S2 | 1 | medical item | Laboratory | Reception | initial: 7.7 m to Reception (astar, 3724 cells expanded) |
| 2026-12-02T11:54:00 | COMPLETED | S2 | 1 | medical item | Laboratory | Reception | medical item delivered to Reception |
| 2026-12-02T11:54:01 | STARTED | S3 | 1 | medical item | Pharmacy | Emergency | pickup stage; target Pharmacy |
| 2026-12-02T11:54:01 | ROUTE_PLANNED | S3 | 1 | medical item | Pharmacy | Emergency | initial: 13.5 m to Pharmacy (astar, 5167 cells expanded) |
| 2026-12-02T11:54:18 | REPLANNED | S3 | 1 | medical item | Pharmacy | Emergency | a moving obstacle stays on the route: 10.2 m to Pharmacy (astar, 5538 cells expanded) |
| 2026-12-02T11:54:44 | PICKED_UP | S3 | 1 | medical item | Pharmacy | Emergency | medical item collected at Pharmacy |
| 2026-12-02T11:54:46 | ROUTE_PLANNED | S3 | 1 | medical item | Pharmacy | Emergency | initial: 14.6 m to Emergency (astar, 5796 cells expanded) |
| 2026-12-02T11:54:56 | REPLANNED | S3 | 1 | medical item | Pharmacy | Emergency | route blocked by a static obstacle: 11.7 m to Emergency (astar, 2759 cells expanded) |
| 2026-12-02T11:55:08 | REPLANNED | S3 | 1 | medical item | Pharmacy | Emergency | a moving obstacle stays on the route: 8.1 m to Emergency (astar, 3599 cells expanded) |
| 2026-12-02T11:55:13 | REPLANNED | S3 | 1 | medical item | Pharmacy | Emergency | a moving obstacle stays on the route: 5.7 m to Emergency (astar, 718 cells expanded) |
| 2026-12-02T11:55:28 | COMPLETED | S3 | 1 | medical item | Pharmacy | Emergency | medical item delivered to Emergency |
