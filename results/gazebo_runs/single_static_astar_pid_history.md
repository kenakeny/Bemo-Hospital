# BEMO Delivery History

Larger priority numbers are more urgent. This file is append-only.

| Time | Event | Task | Priority | Payload | Pickup | Destination | Detail |
|---|---|---|---:|---|---|---|---|
| 2026-12-02T11:48:46 | ACCEPTED | S1 | 2 | medical item | Pharmacy | Ward | priority 2, authorization 1 |
| 2026-12-02T11:48:46 | ACCEPTED | S2 | 1 | medical item | Laboratory | Reception | priority 1, authorization 1 |
| 2026-12-02T11:48:46 | ACCEPTED | S3 | 1 | medical item | Pharmacy | Emergency | priority 1, authorization 1 |
| 2026-12-02T11:48:46 | STARTED | S1 | 2 | medical item | Pharmacy | Ward | pickup stage; target Pharmacy |
| 2026-12-02T11:48:46 | ROUTE_PLANNED | S1 | 2 | medical item | Pharmacy | Ward | initial: 4.3 m to Pharmacy (astar, 670 cells expanded) |
| 2026-12-02T11:48:56 | PICKED_UP | S1 | 2 | medical item | Pharmacy | Ward | medical item collected at Pharmacy |
| 2026-12-02T11:48:58 | ROUTE_PLANNED | S1 | 2 | medical item | Pharmacy | Ward | initial: 6.6 m to Ward (astar, 1356 cells expanded) |
| 2026-12-02T11:49:05 | REPLANNED | S1 | 2 | medical item | Pharmacy | Ward | a moving obstacle stays on the route: 5.8 m to Ward (astar, 1550 cells expanded) |
| 2026-12-02T11:49:19 | COMPLETED | S1 | 2 | medical item | Pharmacy | Ward | medical item delivered to Ward |
| 2026-12-02T11:49:20 | STARTED | S2 | 1 | medical item | Laboratory | Reception | pickup stage; target Laboratory |
| 2026-12-02T11:49:20 | ROUTE_PLANNED | S2 | 1 | medical item | Laboratory | Reception | initial: 10.6 m to Laboratory (astar, 1967 cells expanded) |
| 2026-12-02T11:49:52 | PICKED_UP | S2 | 1 | medical item | Laboratory | Reception | medical item collected at Laboratory |
| 2026-12-02T11:49:54 | ROUTE_PLANNED | S2 | 1 | medical item | Laboratory | Reception | initial: 7.6 m to Reception (astar, 2942 cells expanded) |
| 2026-12-02T11:50:18 | COMPLETED | S2 | 1 | medical item | Laboratory | Reception | medical item delivered to Reception |
| 2026-12-02T11:50:19 | STARTED | S3 | 1 | medical item | Pharmacy | Emergency | pickup stage; target Pharmacy |
| 2026-12-02T11:50:19 | ROUTE_PLANNED | S3 | 1 | medical item | Pharmacy | Emergency | initial: 13.5 m to Pharmacy (astar, 6214 cells expanded) |
| 2026-12-02T11:50:34 | REPLANNED | S3 | 1 | medical item | Pharmacy | Emergency | route blocked by a static obstacle: 9.4 m to Pharmacy (astar, 2085 cells expanded) |
| 2026-12-02T11:51:00 | PICKED_UP | S3 | 1 | medical item | Pharmacy | Emergency | medical item collected at Pharmacy |
| 2026-12-02T11:51:02 | ROUTE_PLANNED | S3 | 1 | medical item | Pharmacy | Emergency | initial: 14.1 m to Emergency (astar, 4254 cells expanded) |
| 2026-12-02T11:51:40 | COMPLETED | S3 | 1 | medical item | Pharmacy | Emergency | medical item delivered to Emergency |
