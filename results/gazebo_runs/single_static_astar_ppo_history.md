# BEMO Delivery History

Larger priority numbers are more urgent. This file is append-only.

| Time | Event | Task | Priority | Payload | Pickup | Destination | Detail |
|---|---|---|---:|---|---|---|---|
| 2026-12-02T11:35:09 | ACCEPTED | S1 | 2 | medical item | Pharmacy | Ward | priority 2, authorization 1 |
| 2026-12-02T11:35:09 | ACCEPTED | S2 | 1 | medical item | Laboratory | Reception | priority 1, authorization 1 |
| 2026-12-02T11:35:09 | STARTED | S1 | 2 | medical item | Pharmacy | Ward | pickup stage; target Pharmacy |
| 2026-12-02T11:35:09 | ROUTE_PLANNED | S1 | 2 | medical item | Pharmacy | Ward | initial: 4.3 m to Pharmacy (astar, 670 cells expanded) |
| 2026-12-02T11:35:09 | ACCEPTED | S3 | 1 | medical item | Pharmacy | Emergency | priority 1, authorization 1 |
| 2026-12-02T11:35:23 | PICKED_UP | S1 | 2 | medical item | Pharmacy | Ward | medical item collected at Pharmacy |
| 2026-12-02T11:35:25 | ROUTE_PLANNED | S1 | 2 | medical item | Pharmacy | Ward | initial: 7.2 m to Ward (astar, 4023 cells expanded) |
| 2026-12-02T11:35:33 | REPLANNED | S1 | 2 | medical item | Pharmacy | Ward | route blocked by a static obstacle: 5.3 m to Ward (astar, 1767 cells expanded) |
| 2026-12-02T11:35:46 | COMPLETED | S1 | 2 | medical item | Pharmacy | Ward | medical item delivered to Ward |
| 2026-12-02T11:35:47 | STARTED | S2 | 1 | medical item | Laboratory | Reception | pickup stage; target Laboratory |
| 2026-12-02T11:35:47 | ROUTE_PLANNED | S2 | 1 | medical item | Laboratory | Reception | initial: 11.3 m to Laboratory (astar, 7014 cells expanded) |
| 2026-12-02T11:36:20 | PICKED_UP | S2 | 1 | medical item | Laboratory | Reception | medical item collected at Laboratory |
| 2026-12-02T11:36:22 | ROUTE_PLANNED | S2 | 1 | medical item | Laboratory | Reception | initial: 8.0 m to Reception (astar, 3431 cells expanded) |
| 2026-12-02T11:36:32 | REPLANNED | S2 | 1 | medical item | Laboratory | Reception | a moving obstacle stays on the route: 5.4 m to Reception (astar, 1429 cells expanded) |
| 2026-12-02T11:36:38 | REPLANNED | S2 | 1 | medical item | Laboratory | Reception | a moving obstacle stays on the route: 3.9 m to Reception (astar, 592 cells expanded) |
| 2026-12-02T11:36:40 | REPLANNED | S2 | 1 | medical item | Laboratory | Reception | route blocked by a static obstacle: 3.8 m to Reception (astar, 537 cells expanded) |
| 2026-12-02T11:36:41 | YIELD | S2 | 1 | medical item | Laboratory | Reception | something came within 0.63 m: stepping away |
| 2026-12-02T11:36:50 | COMPLETED | S2 | 1 | medical item | Laboratory | Reception | medical item delivered to Reception |
| 2026-12-02T11:36:51 | STARTED | S3 | 1 | medical item | Pharmacy | Emergency | pickup stage; target Pharmacy |
| 2026-12-02T11:36:52 | ROUTE_PLANNED | S3 | 1 | medical item | Pharmacy | Emergency | initial: 13.5 m to Pharmacy (astar, 5841 cells expanded) |
| 2026-12-02T11:36:57 | REPLANNED | S3 | 1 | medical item | Pharmacy | Emergency | a moving obstacle stays on the route: 16.0 m to Pharmacy (astar, 10822 cells expanded) |
| 2026-12-02T11:37:17 | STUCK | S3 | 1 | medical item | Pharmacy | Emergency | no progress for 8 s: backing up and replanning |
| 2026-12-02T11:37:20 | REPLANNED | S3 | 1 | medical item | Pharmacy | Emergency | recovered from a blocked stop: 19.0 m to Pharmacy (astar, 20828 cells expanded) |
| 2026-12-02T11:38:12 | PICKED_UP | S3 | 1 | medical item | Pharmacy | Emergency | medical item collected at Pharmacy |
| 2026-12-02T11:38:14 | ROUTE_PLANNED | S3 | 1 | medical item | Pharmacy | Emergency | initial: 13.7 m to Emergency (astar, 4002 cells expanded) |
| 2026-12-02T11:38:20 | REPLANNED | S3 | 1 | medical item | Pharmacy | Emergency | route blocked by a static obstacle: 16.5 m to Emergency (astar, 25083 cells expanded) |
| 2026-12-02T11:38:24 | REPLANNED | S3 | 1 | medical item | Pharmacy | Emergency | route blocked by a static obstacle: 11.1 m to Emergency (astar, 3814 cells expanded) |
| 2026-12-02T11:38:54 | COMPLETED | S3 | 1 | medical item | Pharmacy | Emergency | medical item delivered to Emergency |
