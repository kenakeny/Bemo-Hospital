# BEMO Delivery History

Larger priority numbers are more urgent. This file is append-only.

| Time | Event | Task | Priority | Payload | Pickup | Destination | Detail |
|---|---|---|---:|---|---|---|---|
| 2026-12-02T19:37:29 | ACCEPTED | S1 | 2 | medical item | Pharmacy | Ward | priority 2, authorization 1 |
| 2026-12-02T19:37:29 | ACCEPTED | S2 | 1 | medical item | Laboratory | Reception | priority 1, authorization 1 |
| 2026-12-02T19:37:30 | ACCEPTED | S3 | 1 | medical item | Pharmacy | Emergency | priority 1, authorization 1 |
| 2026-12-02T19:37:30 | STARTED | S1 | 2 | medical item | Pharmacy | Ward | pickup stage; target Pharmacy |
| 2026-12-02T19:37:30 | ROUTE_PLANNED | S1 | 2 | medical item | Pharmacy | Ward | initial: 3.6 m to Pharmacy (astar8, 430 cells expanded) |
| 2026-12-02T19:37:30 | SCAN_INVALID | S1 | 2 | medical item | Pharmacy | Ward | front scan missing, invalid, or stale |
| 2026-12-02T19:37:34 | REPLANNED | S1 | 2 | medical item | Pharmacy | Ward | a moving obstacle stays on the route: 3.2 m to Pharmacy (astar8, 821 cells expanded) |
| 2026-12-02T19:37:41 | PICKED_UP | S1 | 2 | medical item | Pharmacy | Ward | medical item collected at Pharmacy |
| 2026-12-02T19:37:43 | ROUTE_PLANNED | S1 | 2 | medical item | Pharmacy | Ward | initial: 5.9 m to Ward (astar8, 293 cells expanded) |
| 2026-12-02T19:38:02 | COMPLETED | S1 | 2 | medical item | Pharmacy | Ward | medical item delivered to Ward |
| 2026-12-02T19:38:03 | STARTED | S2 | 1 | medical item | Laboratory | Reception | pickup stage; target Laboratory |
| 2026-12-02T19:38:03 | ROUTE_PLANNED | S2 | 1 | medical item | Laboratory | Reception | initial: 9.1 m to Laboratory (astar8, 4365 cells expanded) |
| 2026-12-02T19:38:07 | REPLANNED | S2 | 1 | medical item | Laboratory | Reception | a moving obstacle stays on the route: 9.9 m to Laboratory (astar8, 5329 cells expanded) |
| 2026-12-02T19:38:33 | PICKED_UP | S2 | 1 | medical item | Laboratory | Reception | medical item collected at Laboratory |
| 2026-12-02T19:38:35 | ROUTE_PLANNED | S2 | 1 | medical item | Laboratory | Reception | initial: 6.9 m to Reception (astar8, 3599 cells expanded) |
| 2026-12-02T19:38:57 | COMPLETED | S2 | 1 | medical item | Laboratory | Reception | medical item delivered to Reception |
| 2026-12-02T19:38:58 | STARTED | S3 | 1 | medical item | Pharmacy | Emergency | pickup stage; target Pharmacy |
| 2026-12-02T19:38:59 | ROUTE_PLANNED | S3 | 1 | medical item | Pharmacy | Emergency | initial: 12.0 m to Pharmacy (astar8, 10042 cells expanded) |
| 2026-12-02T19:39:02 | REPLANNED | S3 | 1 | medical item | Pharmacy | Emergency | a moving obstacle stays on the route: 13.2 m to Pharmacy (astar8, 9248 cells expanded) |
| 2026-12-02T19:39:21 | REPLANNED | S3 | 1 | medical item | Pharmacy | Emergency | route blocked by a static obstacle: 7.8 m to Pharmacy (astar8, 6979 cells expanded) |
| 2026-12-02T19:39:27 | REPLANNED | S3 | 1 | medical item | Pharmacy | Emergency | a moving obstacle stays on the route: 7.3 m to Pharmacy (astar8, 6583 cells expanded) |
| 2026-12-02T19:39:49 | PICKED_UP | S3 | 1 | medical item | Pharmacy | Emergency | medical item collected at Pharmacy |
| 2026-12-02T19:39:51 | ROUTE_PLANNED | S3 | 1 | medical item | Pharmacy | Emergency | initial: 12.8 m to Emergency (astar8, 3373 cells expanded) |
| 2026-12-02T19:40:06 | REPLANNED | S3 | 1 | medical item | Pharmacy | Emergency | route blocked by a static obstacle: 8.1 m to Emergency (astar8, 5541 cells expanded) |
| 2026-12-02T19:40:29 | COMPLETED | S3 | 1 | medical item | Pharmacy | Emergency | medical item delivered to Emergency |
