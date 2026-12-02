# BEMO Delivery History

Larger priority numbers are more urgent. This file is append-only.

| Time | Event | Task | Priority | Payload | Pickup | Destination | Detail |
|---|---|---|---:|---|---|---|---|
| 2026-12-02T11:56:20 | ACCEPTED | S1 | 2 | medical item | Pharmacy | Ward | priority 2, authorization 1 |
| 2026-12-02T11:56:20 | ACCEPTED | S2 | 1 | medical item | Laboratory | Reception | priority 1, authorization 1 |
| 2026-12-02T11:56:20 | ACCEPTED | S3 | 1 | medical item | Pharmacy | Emergency | priority 1, authorization 1 |
| 2026-12-02T11:56:20 | STARTED | S1 | 2 | medical item | Pharmacy | Ward | pickup stage; target Pharmacy |
| 2026-12-02T11:56:20 | ROUTE_PLANNED | S1 | 2 | medical item | Pharmacy | Ward | initial: 4.3 m to Pharmacy (astar, 670 cells expanded) |
| 2026-12-02T11:56:24 | REPLANNED | S1 | 2 | medical item | Pharmacy | Ward | a moving obstacle stays on the route: 4.4 m to Pharmacy (astar, 2459 cells expanded) |
| 2026-12-02T11:56:32 | YIELD | S1 | 2 | medical item | Pharmacy | Ward | something came within 0.61 m: stepping away |
| 2026-12-02T11:56:37 | PICKED_UP | S1 | 2 | medical item | Pharmacy | Ward | medical item collected at Pharmacy |
| 2026-12-02T11:56:39 | ROUTE_PLANNED | S1 | 2 | medical item | Pharmacy | Ward | initial: 6.9 m to Ward (astar, 2014 cells expanded) |
| 2026-12-02T11:56:55 | YIELD | S1 | 2 | medical item | Pharmacy | Ward | something came within 0.46 m: stepping away |
| 2026-12-02T11:57:00 | COMPLETED | S1 | 2 | medical item | Pharmacy | Ward | medical item delivered to Ward |
| 2026-12-02T11:57:01 | STARTED | S2 | 1 | medical item | Laboratory | Reception | pickup stage; target Laboratory |
| 2026-12-02T11:57:01 | ROUTE_PLANNED | S2 | 1 | medical item | Laboratory | Reception | initial: 11.5 m to Laboratory (astar, 2722 cells expanded) |
| 2026-12-02T11:57:27 | REPLANNED | S2 | 1 | medical item | Laboratory | Reception | route blocked by a static obstacle: 3.1 m to Laboratory (astar, 906 cells expanded) |
| 2026-12-02T11:57:34 | PICKED_UP | S2 | 1 | medical item | Laboratory | Reception | medical item collected at Laboratory |
| 2026-12-02T11:57:36 | ROUTE_PLANNED | S2 | 1 | medical item | Laboratory | Reception | initial: 8.3 m to Reception (astar, 8407 cells expanded) |
| 2026-12-02T11:57:43 | REPLANNED | S2 | 1 | medical item | Laboratory | Reception | a moving obstacle stays on the route: 6.1 m to Reception (astar, 1832 cells expanded) |
| 2026-12-02T11:57:45 | REPLANNED | S2 | 1 | medical item | Laboratory | Reception | route blocked by a static obstacle: 16.3 m to Reception (astar, 12060 cells expanded) |
| 2026-12-02T11:58:01 | REPLANNED | S2 | 1 | medical item | Laboratory | Reception | a moving obstacle stays on the route: 10.8 m to Reception (astar, 4622 cells expanded) |
| 2026-12-02T11:58:11 | REPLANNED | S2 | 1 | medical item | Laboratory | Reception | route blocked by a static obstacle: 7.5 m to Reception (astar, 2938 cells expanded) |
| 2026-12-02T11:58:31 | COMPLETED | S2 | 1 | medical item | Laboratory | Reception | medical item delivered to Reception |
| 2026-12-02T11:58:32 | STARTED | S3 | 1 | medical item | Pharmacy | Emergency | pickup stage; target Pharmacy |
| 2026-12-02T11:58:33 | ROUTE_PLANNED | S3 | 1 | medical item | Pharmacy | Emergency | initial: 13.9 m to Pharmacy (astar, 5293 cells expanded) |
| 2026-12-02T11:58:49 | REPLANNED | S3 | 1 | medical item | Pharmacy | Emergency | route blocked by a static obstacle: 7.7 m to Pharmacy (astar, 1251 cells expanded) |
| 2026-12-02T11:59:11 | PICKED_UP | S3 | 1 | medical item | Pharmacy | Emergency | medical item collected at Pharmacy |
| 2026-12-02T11:59:12 | ROUTE_PLANNED | S3 | 1 | medical item | Pharmacy | Emergency | initial: 13.8 m to Emergency (astar, 4044 cells expanded) |
| 2026-12-02T11:59:14 | REPLANNED | S3 | 1 | medical item | Pharmacy | Emergency | route blocked by a static obstacle: 13.3 m to Emergency (astar, 5838 cells expanded) |
| 2026-12-02T11:59:30 | REPLANNED | S3 | 1 | medical item | Pharmacy | Emergency | a moving obstacle stays on the route: 8.3 m to Emergency (astar, 2443 cells expanded) |
| 2026-12-02T11:59:32 | REPLANNED | S3 | 1 | medical item | Pharmacy | Emergency | route blocked by a static obstacle: 8.3 m to Emergency (astar, 4995 cells expanded) |
| 2026-12-02T11:59:35 | REPLANNED | S3 | 1 | medical item | Pharmacy | Emergency | route blocked by a static obstacle: 9.5 m to Emergency (astar, 5273 cells expanded) |
| 2026-12-02T11:59:40 | REPLANNED | S3 | 1 | medical item | Pharmacy | Emergency | a moving obstacle stays on the route: 5.9 m to Emergency (astar, 3775 cells expanded) |
| 2026-12-02T11:59:55 | COMPLETED | S3 | 1 | medical item | Pharmacy | Emergency | medical item delivered to Emergency |
