# BEMO Delivery History

Larger priority numbers are more urgent. This file is append-only.

| Time | Event | Task | Priority | Payload | Pickup | Destination | Detail |
|---|---|---|---:|---|---|---|---|
| 2026-12-08T17:51:59 | ACCEPTED | D1 | 2 | medical item | Pharmacy | Ward | priority 2, authorization 1 |
| 2026-12-08T17:51:59 | ACCEPTED | D2 | 1 | medical item | Laboratory | Reception | priority 1, authorization 1 |
| 2026-12-08T17:51:59 | ACCEPTED | D3 | 1 | medical item | Pharmacy | Emergency | priority 1, authorization 1 |
| 2026-12-08T17:51:59 | STARTED | D1 | 2 | medical item | Pharmacy | Ward | pickup stage; target Pharmacy |
| 2026-12-08T17:51:59 | ROUTE_PLANNED | D1 | 2 | medical item | Pharmacy | Ward | initial: 3.6 m to Pharmacy (astar8, 430 cells expanded) |
| 2026-12-08T17:52:10 | PICKED_UP | D1 | 2 | medical item | Pharmacy | Ward | medical item collected at Pharmacy |
| 2026-12-08T17:52:13 | ROUTE_PLANNED | D1 | 2 | medical item | Pharmacy | Ward | initial: 6.3 m to Ward (astar8, 3648 cells expanded) |
| 2026-12-08T17:52:24 | REPLANNED | D1 | 2 | medical item | Pharmacy | Ward | route blocked by a static obstacle: 3.4 m to Ward (astar8, 399 cells expanded) |
| 2026-12-08T17:52:33 | COMPLETED | D1 | 2 | medical item | Pharmacy | Ward | medical item delivered to Ward |
| 2026-12-08T17:52:34 | STARTED | D2 | 1 | medical item | Laboratory | Reception | pickup stage; target Laboratory |
| 2026-12-08T17:52:35 | ROUTE_PLANNED | D2 | 1 | medical item | Laboratory | Reception | initial: 9.4 m to Laboratory (astar8, 4405 cells expanded) |
| 2026-12-08T17:52:49 | REPLANNED | D2 | 1 | medical item | Laboratory | Reception | a moving obstacle stays on the route: 6.8 m to Laboratory (astar8, 2337 cells expanded) |
| 2026-12-08T17:53:09 | PICKED_UP | D2 | 1 | medical item | Laboratory | Reception | medical item collected at Laboratory |
| 2026-12-08T17:53:11 | ROUTE_PLANNED | D2 | 1 | medical item | Laboratory | Reception | initial: 6.8 m to Reception (astar8, 5484 cells expanded) |
| 2026-12-08T17:53:14 | REPLANNED | D2 | 1 | medical item | Laboratory | Reception | a moving obstacle stays on the route: 6.9 m to Reception (astar8, 3689 cells expanded) |
| 2026-12-08T17:53:18 | REPLANNED | D2 | 1 | medical item | Laboratory | Reception | a moving obstacle stays on the route: 5.7 m to Reception (astar8, 2839 cells expanded) |
| 2026-12-08T17:53:23 | REPLANNED | D2 | 1 | medical item | Laboratory | Reception | a moving obstacle stays on the route: 4.5 m to Reception (astar8, 1593 cells expanded) |
| 2026-12-08T17:53:35 | COMPLETED | D2 | 1 | medical item | Laboratory | Reception | medical item delivered to Reception |
| 2026-12-08T17:53:36 | STARTED | D3 | 1 | medical item | Pharmacy | Emergency | pickup stage; target Pharmacy |
| 2026-12-08T17:53:36 | ROUTE_PLANNED | D3 | 1 | medical item | Pharmacy | Emergency | initial: 12.0 m to Pharmacy (astar8, 8367 cells expanded) |
| 2026-12-08T17:53:46 | REPLANNED | D3 | 1 | medical item | Pharmacy | Emergency | route blocked by a static obstacle: 10.6 m to Pharmacy (astar8, 5065 cells expanded) |
| 2026-12-08T17:54:18 | PICKED_UP | D3 | 1 | medical item | Pharmacy | Emergency | medical item collected at Pharmacy |
| 2026-12-08T17:54:21 | ROUTE_PLANNED | D3 | 1 | medical item | Pharmacy | Emergency | initial: 12.6 m to Emergency (astar8, 3228 cells expanded) |
| 2026-12-08T17:55:00 | COMPLETED | D3 | 1 | medical item | Pharmacy | Emergency | medical item delivered to Emergency |
