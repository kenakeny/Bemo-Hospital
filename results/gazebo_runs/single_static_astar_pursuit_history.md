# BEMO Delivery History

Larger priority numbers are more urgent. This file is append-only.

| Time | Event | Task | Priority | Payload | Pickup | Destination | Detail |
|---|---|---|---:|---|---|---|---|
| 2026-12-02T17:26:44 | ACCEPTED | S1 | 2 | medical item | Pharmacy | Ward | priority 2, authorization 1 |
| 2026-12-02T17:26:44 | STARTED | S1 | 2 | medical item | Pharmacy | Ward | pickup stage; target Pharmacy |
| 2026-12-02T17:26:44 | ROUTE_PLANNED | S1 | 2 | medical item | Pharmacy | Ward | initial: 4.3 m to Pharmacy (astar, 670 cells expanded) |
| 2026-12-02T17:26:44 | ACCEPTED | S2 | 1 | medical item | Laboratory | Reception | priority 1, authorization 1 |
| 2026-12-02T17:26:46 | ACCEPTED | S3 | 1 | medical item | Pharmacy | Emergency | priority 1, authorization 1 |
| 2026-12-02T17:26:48 | SCAN_INVALID | S1 | 2 | medical item | Pharmacy | Ward | front scan missing, invalid, or stale |
| 2026-12-02T17:26:48 | SCAN_INVALID | S1 | 2 | medical item | Pharmacy | Ward | front scan missing, invalid, or stale |
| 2026-12-02T17:26:59 | PICKED_UP | S1 | 2 | medical item | Pharmacy | Ward | medical item collected at Pharmacy |
| 2026-12-02T17:27:01 | ROUTE_PLANNED | S1 | 2 | medical item | Pharmacy | Ward | initial: 6.6 m to Ward (astar, 1290 cells expanded) |
| 2026-12-02T17:27:27 | COMPLETED | S1 | 2 | medical item | Pharmacy | Ward | medical item delivered to Ward |
| 2026-12-02T17:27:28 | STARTED | S2 | 1 | medical item | Laboratory | Reception | pickup stage; target Laboratory |
| 2026-12-02T17:27:28 | ROUTE_PLANNED | S2 | 1 | medical item | Laboratory | Reception | initial: 10.7 m to Laboratory (astar, 3067 cells expanded) |
| 2026-12-02T17:28:05 | PICKED_UP | S2 | 1 | medical item | Laboratory | Reception | medical item collected at Laboratory |
| 2026-12-02T17:28:07 | ROUTE_PLANNED | S2 | 1 | medical item | Laboratory | Reception | initial: 7.5 m to Reception (astar, 2808 cells expanded) |
| 2026-12-02T17:28:36 | COMPLETED | S2 | 1 | medical item | Laboratory | Reception | medical item delivered to Reception |
| 2026-12-02T17:28:37 | STARTED | S3 | 1 | medical item | Pharmacy | Emergency | pickup stage; target Pharmacy |
| 2026-12-02T17:28:37 | ROUTE_PLANNED | S3 | 1 | medical item | Pharmacy | Emergency | initial: 13.5 m to Pharmacy (astar, 6214 cells expanded) |
| 2026-12-02T17:28:52 | REPLANNED | S3 | 1 | medical item | Pharmacy | Emergency | route blocked by a static obstacle: 11.0 m to Pharmacy (astar, 3445 cells expanded) |
| 2026-12-02T17:29:24 | PICKED_UP | S3 | 1 | medical item | Pharmacy | Emergency | medical item collected at Pharmacy |
| 2026-12-02T17:29:26 | ROUTE_PLANNED | S3 | 1 | medical item | Pharmacy | Emergency | initial: 14.1 m to Emergency (astar, 4285 cells expanded) |
| 2026-12-02T17:29:42 | REPLANNED | S3 | 1 | medical item | Pharmacy | Emergency | route blocked by a static obstacle: 8.7 m to Emergency (astar, 5818 cells expanded) |
| 2026-12-02T17:30:05 | COMPLETED | S3 | 1 | medical item | Pharmacy | Emergency | medical item delivered to Emergency |
