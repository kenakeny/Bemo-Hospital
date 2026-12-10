# BEMO Delivery History

Larger priority numbers are more urgent. This file is append-only.

| Time | Event | Task | Priority | Payload | Pickup | Destination | Detail |
|---|---|---|---:|---|---|---|---|
| 2026-12-08T17:32:08 | ACCEPTED | S1 | 2 | medical item | Pharmacy | Ward | priority 2, authorization 1 |
| 2026-12-08T17:32:08 | ACCEPTED | S2 | 1 | medical item | Laboratory | Reception | priority 1, authorization 1 |
| 2026-12-08T17:32:08 | ACCEPTED | S3 | 1 | medical item | Pharmacy | Emergency | priority 1, authorization 1 |
| 2026-12-08T17:32:08 | STARTED | S1 | 2 | medical item | Pharmacy | Ward | pickup stage; target Pharmacy |
| 2026-12-08T17:32:08 | ROUTE_PLANNED | S1 | 2 | medical item | Pharmacy | Ward | initial: 3.6 m to Pharmacy (astar8, 430 cells expanded) |
| 2026-12-08T17:32:19 | PICKED_UP | S1 | 2 | medical item | Pharmacy | Ward | medical item collected at Pharmacy |
| 2026-12-08T17:32:21 | ROUTE_PLANNED | S1 | 2 | medical item | Pharmacy | Ward | initial: 5.9 m to Ward (astar8, 1347 cells expanded) |
| 2026-12-08T17:32:34 | REPLANNED | S1 | 2 | medical item | Pharmacy | Ward | route blocked by a static obstacle: 2.8 m to Ward (astar8, 350 cells expanded) |
| 2026-12-08T17:32:42 | COMPLETED | S1 | 2 | medical item | Pharmacy | Ward | medical item delivered to Ward |
| 2026-12-08T17:32:43 | STARTED | S2 | 1 | medical item | Laboratory | Reception | pickup stage; target Laboratory |
| 2026-12-08T17:32:43 | ROUTE_PLANNED | S2 | 1 | medical item | Laboratory | Reception | initial: 9.8 m to Laboratory (astar8, 6252 cells expanded) |
| 2026-12-08T17:32:46 | REPLANNED | S2 | 1 | medical item | Laboratory | Reception | a moving obstacle stays on the route: 9.7 m to Laboratory (astar8, 5151 cells expanded) |
| 2026-12-08T17:32:53 | REPLANNED | S2 | 1 | medical item | Laboratory | Reception | route blocked by a static obstacle: 8.1 m to Laboratory (astar8, 4639 cells expanded) |
| 2026-12-08T17:33:18 | PICKED_UP | S2 | 1 | medical item | Laboratory | Reception | medical item collected at Laboratory |
| 2026-12-08T17:33:20 | ROUTE_PLANNED | S2 | 1 | medical item | Laboratory | Reception | initial: 7.2 m to Reception (astar8, 3890 cells expanded) |
| 2026-12-08T17:33:43 | COMPLETED | S2 | 1 | medical item | Laboratory | Reception | medical item delivered to Reception |
| 2026-12-08T17:33:45 | STARTED | S3 | 1 | medical item | Pharmacy | Emergency | pickup stage; target Pharmacy |
| 2026-12-08T17:33:45 | ROUTE_PLANNED | S3 | 1 | medical item | Pharmacy | Emergency | initial: 13.2 m to Pharmacy (astar8, 11767 cells expanded) |
| 2026-12-08T17:34:06 | REPLANNED | S3 | 1 | medical item | Pharmacy | Emergency | route blocked by a static obstacle: 7.5 m to Pharmacy (astar8, 6506 cells expanded) |
| 2026-12-08T17:34:13 | REPLANNED | S3 | 1 | medical item | Pharmacy | Emergency | a moving obstacle stays on the route: 8.0 m to Pharmacy (astar8, 9290 cells expanded) |
| 2026-12-08T17:34:33 | REPLANNED | S3 | 1 | medical item | Pharmacy | Emergency | a moving obstacle stays on the route: 1.5 m to Pharmacy (astar8, 215 cells expanded) |
| 2026-12-08T17:34:37 | PICKED_UP | S3 | 1 | medical item | Pharmacy | Emergency | medical item collected at Pharmacy |
| 2026-12-08T17:34:40 | ROUTE_PLANNED | S3 | 1 | medical item | Pharmacy | Emergency | initial: 12.6 m to Emergency (astar8, 2926 cells expanded) |
| 2026-12-08T17:34:43 | REPLANNED | S3 | 1 | medical item | Pharmacy | Emergency | a moving obstacle stays on the route: 12.3 m to Emergency (astar8, 9789 cells expanded) |
| 2026-12-08T17:35:19 | COMPLETED | S3 | 1 | medical item | Pharmacy | Emergency | medical item delivered to Emergency |
