# BEMO Delivery History

Larger priority numbers are more urgent. This file is append-only.

| Time | Event | Task | Priority | Payload | Pickup | Destination | Detail |
|---|---|---|---:|---|---|---|---|
| 2026-12-02T18:08:04 | ACCEPTED | S1 | 2 | medical item | Pharmacy | Ward | priority 2, authorization 1 |
| 2026-12-02T18:08:05 | ACCEPTED | S2 | 1 | medical item | Laboratory | Reception | priority 1, authorization 1 |
| 2026-12-02T18:08:05 | ACCEPTED | S3 | 1 | medical item | Pharmacy | Emergency | priority 1, authorization 1 |
| 2026-12-02T18:08:05 | STARTED | S1 | 2 | medical item | Pharmacy | Ward | pickup stage; target Pharmacy |
| 2026-12-02T18:08:05 | ROUTE_PLANNED | S1 | 2 | medical item | Pharmacy | Ward | initial: 4.3 m to Pharmacy (astar, 670 cells expanded) |
| 2026-12-02T18:08:16 | PICKED_UP | S1 | 2 | medical item | Pharmacy | Ward | medical item collected at Pharmacy |
| 2026-12-02T18:08:18 | ROUTE_PLANNED | S1 | 2 | medical item | Pharmacy | Ward | initial: 6.5 m to Ward (astar, 1111 cells expanded) |
| 2026-12-02T18:08:31 | YIELD | S1 | 2 | medical item | Pharmacy | Ward | something came within 0.62 m: stepping away |
| 2026-12-02T18:08:36 | COMPLETED | S1 | 2 | medical item | Pharmacy | Ward | medical item delivered to Ward |
| 2026-12-02T18:08:37 | STARTED | S2 | 1 | medical item | Laboratory | Reception | pickup stage; target Laboratory |
| 2026-12-02T18:08:38 | ROUTE_PLANNED | S2 | 1 | medical item | Laboratory | Reception | initial: 10.9 m to Laboratory (astar, 1825 cells expanded) |
| 2026-12-02T18:09:09 | PICKED_UP | S2 | 1 | medical item | Laboratory | Reception | medical item collected at Laboratory |
| 2026-12-02T18:09:11 | ROUTE_PLANNED | S2 | 1 | medical item | Laboratory | Reception | initial: 7.7 m to Reception (astar, 3048 cells expanded) |
| 2026-12-02T18:09:32 | COMPLETED | S2 | 1 | medical item | Laboratory | Reception | medical item delivered to Reception |
| 2026-12-02T18:09:33 | STARTED | S3 | 1 | medical item | Pharmacy | Emergency | pickup stage; target Pharmacy |
| 2026-12-02T18:09:33 | ROUTE_PLANNED | S3 | 1 | medical item | Pharmacy | Emergency | initial: 13.7 m to Pharmacy (astar, 6410 cells expanded) |
| 2026-12-02T18:10:10 | PICKED_UP | S3 | 1 | medical item | Pharmacy | Emergency | medical item collected at Pharmacy |
| 2026-12-02T18:10:12 | ROUTE_PLANNED | S3 | 1 | medical item | Pharmacy | Emergency | initial: 13.6 m to Emergency (astar, 6832 cells expanded) |
| 2026-12-02T18:10:14 | REPLANNED | S3 | 1 | medical item | Pharmacy | Emergency | a moving obstacle stays on the route: 13.1 m to Emergency (astar, 3554 cells expanded) |
| 2026-12-02T18:10:47 | COMPLETED | S3 | 1 | medical item | Pharmacy | Emergency | medical item delivered to Emergency |
