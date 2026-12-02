# BEMO Delivery History

Larger priority numbers are more urgent. This file is append-only.

| Time | Event | Task | Priority | Payload | Pickup | Destination | Detail |
|---|---|---|---:|---|---|---|---|
| 2026-12-02T20:08:55 | ACCEPTED | S1 | 2 | medical item | Pharmacy | Ward | priority 2, authorization 1 |
| 2026-12-02T20:08:55 | ACCEPTED | S2 | 1 | medical item | Laboratory | Reception | priority 1, authorization 1 |
| 2026-12-02T20:08:55 | ACCEPTED | S3 | 1 | medical item | Pharmacy | Emergency | priority 1, authorization 1 |
| 2026-12-02T20:08:55 | STARTED | S1 | 2 | medical item | Pharmacy | Ward | pickup stage; target Pharmacy |
| 2026-12-02T20:08:55 | ROUTE_PLANNED | S1 | 2 | medical item | Pharmacy | Ward | initial: 3.6 m to Pharmacy (astar8, 430 cells expanded) |
| 2026-12-02T20:09:06 | PICKED_UP | S1 | 2 | medical item | Pharmacy | Ward | medical item collected at Pharmacy |
| 2026-12-02T20:09:08 | ROUTE_PLANNED | S1 | 2 | medical item | Pharmacy | Ward | initial: 5.9 m to Ward (astar8, 341 cells expanded) |
| 2026-12-02T20:09:25 | COMPLETED | S1 | 2 | medical item | Pharmacy | Ward | medical item delivered to Ward |
| 2026-12-02T20:09:26 | STARTED | S2 | 1 | medical item | Laboratory | Reception | pickup stage; target Laboratory |
| 2026-12-02T20:09:27 | ROUTE_PLANNED | S2 | 1 | medical item | Laboratory | Reception | initial: 9.3 m to Laboratory (astar8, 4555 cells expanded) |
| 2026-12-02T20:09:54 | PICKED_UP | S2 | 1 | medical item | Laboratory | Reception | medical item collected at Laboratory |
| 2026-12-02T20:09:56 | ROUTE_PLANNED | S2 | 1 | medical item | Laboratory | Reception | initial: 7.0 m to Reception (astar8, 3799 cells expanded) |
| 2026-12-02T20:10:16 | COMPLETED | S2 | 1 | medical item | Laboratory | Reception | medical item delivered to Reception |
| 2026-12-02T20:10:17 | STARTED | S3 | 1 | medical item | Pharmacy | Emergency | pickup stage; target Pharmacy |
| 2026-12-02T20:10:18 | ROUTE_PLANNED | S3 | 1 | medical item | Pharmacy | Emergency | initial: 13.2 m to Pharmacy (astar8, 11776 cells expanded) |
| 2026-12-02T20:10:39 | REPLANNED | S3 | 1 | medical item | Pharmacy | Emergency | route blocked by a static obstacle: 12.9 m to Pharmacy (astar8, 19389 cells expanded) |
| 2026-12-02T20:11:13 | PICKED_UP | S3 | 1 | medical item | Pharmacy | Emergency | medical item collected at Pharmacy |
| 2026-12-02T20:11:15 | ROUTE_PLANNED | S3 | 1 | medical item | Pharmacy | Emergency | initial: 12.6 m to Emergency (astar8, 2735 cells expanded) |
| 2026-12-02T20:11:17 | REPLANNED | S3 | 1 | medical item | Pharmacy | Emergency | a moving obstacle stays on the route: 12.8 m to Emergency (astar8, 11641 cells expanded) |
| 2026-12-02T20:11:28 | REPLANNED | S3 | 1 | medical item | Pharmacy | Emergency | route blocked by a static obstacle: 8.4 m to Emergency (astar8, 5460 cells expanded) |
| 2026-12-02T20:11:50 | COMPLETED | S3 | 1 | medical item | Pharmacy | Emergency | medical item delivered to Emergency |
