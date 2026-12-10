# BEMO Delivery History

Larger priority numbers are more urgent. This file is append-only.

| Time | Event | Task | Priority | Payload | Pickup | Destination | Detail |
|---|---|---|---:|---|---|---|---|
| 2026-12-08T17:43:00 | ACCEPTED | D1 | 2 | medical item | Pharmacy | Ward | priority 2, authorization 1 |
| 2026-12-08T17:43:00 | ACCEPTED | D2 | 1 | medical item | Laboratory | Reception | priority 1, authorization 1 |
| 2026-12-08T17:43:00 | ACCEPTED | D3 | 1 | medical item | Pharmacy | Emergency | priority 1, authorization 1 |
| 2026-12-08T17:43:00 | STARTED | D1 | 2 | medical item | Pharmacy | Ward | pickup stage; target Pharmacy |
| 2026-12-08T17:43:00 | ROUTE_PLANNED | D1 | 2 | medical item | Pharmacy | Ward | initial: 3.6 m to Pharmacy (astar8, 430 cells expanded) |
| 2026-12-08T17:43:11 | PICKED_UP | D1 | 2 | medical item | Pharmacy | Ward | medical item collected at Pharmacy |
| 2026-12-08T17:43:13 | ROUTE_PLANNED | D1 | 2 | medical item | Pharmacy | Ward | initial: 5.9 m to Ward (astar8, 467 cells expanded) |
| 2026-12-08T17:43:26 | REPLANNED | D1 | 2 | medical item | Pharmacy | Ward | route blocked by a static obstacle: 3.3 m to Ward (astar8, 530 cells expanded) |
| 2026-12-08T17:43:35 | COMPLETED | D1 | 2 | medical item | Pharmacy | Ward | medical item delivered to Ward |
| 2026-12-08T17:43:36 | STARTED | D2 | 1 | medical item | Laboratory | Reception | pickup stage; target Laboratory |
| 2026-12-08T17:43:36 | ROUTE_PLANNED | D2 | 1 | medical item | Laboratory | Reception | initial: 9.3 m to Laboratory (astar8, 4633 cells expanded) |
| 2026-12-08T17:44:09 | PICKED_UP | D2 | 1 | medical item | Laboratory | Reception | medical item collected at Laboratory |
| 2026-12-08T17:44:11 | ROUTE_PLANNED | D2 | 1 | medical item | Laboratory | Reception | initial: 6.9 m to Reception (astar8, 3644 cells expanded) |
| 2026-12-08T17:44:13 | REPLANNED | D2 | 1 | medical item | Laboratory | Reception | a moving obstacle stays on the route: 6.9 m to Reception (astar8, 3717 cells expanded) |
| 2026-12-08T17:44:17 | REPLANNED | D2 | 1 | medical item | Laboratory | Reception | a moving obstacle stays on the route: 6.3 m to Reception (astar8, 2932 cells expanded) |
| 2026-12-08T17:44:22 | REPLANNED | D2 | 1 | medical item | Laboratory | Reception | a moving obstacle stays on the route: 4.7 m to Reception (astar8, 2593 cells expanded) |
| 2026-12-08T17:44:38 | STUCK | D2 | 1 | medical item | Laboratory | Reception | no progress for 8 s: backing up and replanning |
| 2026-12-08T17:44:40 | REPLANNED | D2 | 1 | medical item | Laboratory | Reception | recovered from a blocked stop: 2.7 m to Reception (astar8, 193 cells expanded) |
| 2026-12-08T17:44:48 | COMPLETED | D2 | 1 | medical item | Laboratory | Reception | medical item delivered to Reception |
| 2026-12-08T17:44:49 | STARTED | D3 | 1 | medical item | Pharmacy | Emergency | pickup stage; target Pharmacy |
| 2026-12-08T17:44:49 | ROUTE_PLANNED | D3 | 1 | medical item | Pharmacy | Emergency | initial: 12.0 m to Pharmacy (astar8, 9288 cells expanded) |
| 2026-12-08T17:45:01 | REPLANNED | D3 | 1 | medical item | Pharmacy | Emergency | route blocked by a static obstacle: 10.4 m to Pharmacy (astar8, 4887 cells expanded) |
| 2026-12-08T17:45:32 | PICKED_UP | D3 | 1 | medical item | Pharmacy | Emergency | medical item collected at Pharmacy |
| 2026-12-08T17:45:34 | ROUTE_PLANNED | D3 | 1 | medical item | Pharmacy | Emergency | initial: 12.9 m to Emergency (astar8, 3418 cells expanded) |
| 2026-12-08T17:45:50 | REPLANNED | D3 | 1 | medical item | Pharmacy | Emergency | route blocked by a static obstacle: 8.2 m to Emergency (astar8, 5849 cells expanded) |
| 2026-12-08T17:46:14 | COMPLETED | D3 | 1 | medical item | Pharmacy | Emergency | medical item delivered to Emergency |
