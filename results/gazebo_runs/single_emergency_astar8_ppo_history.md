# BEMO Delivery History

Larger priority numbers are more urgent. This file is append-only.

| Time | Event | Task | Priority | Payload | Pickup | Destination | Detail |
|---|---|---|---:|---|---|---|---|
| 2026-12-08T18:15:52 | ACCEPTED | R1 | 1 | medical item | Pharmacy | Laboratory | priority 1, authorization 1 |
| 2026-12-08T18:15:52 | ACCEPTED | R2 | 1 | medical item | Reception | Ward | priority 1, authorization 1 |
| 2026-12-08T18:15:52 | ACCEPTED | R3 | 1 | medical item | Laboratory | Reception | priority 1, authorization 1 |
| 2026-12-08T18:15:52 | STARTED | R1 | 1 | medical item | Pharmacy | Laboratory | pickup stage; target Pharmacy |
| 2026-12-08T18:15:52 | ROUTE_PLANNED | R1 | 1 | medical item | Pharmacy | Laboratory | initial: 3.6 m to Pharmacy (astar8, 430 cells expanded) |
| 2026-12-08T18:16:04 | PICKED_UP | R1 | 1 | medical item | Pharmacy | Laboratory | medical item collected at Pharmacy |
| 2026-12-08T18:16:07 | ROUTE_PLANNED | R1 | 1 | medical item | Pharmacy | Laboratory | initial: 6.6 m to Laboratory (astar8, 2439 cells expanded) |
| 2026-12-08T18:16:14 | ACCEPTED | U1 | 5 | medical item | Emergency | ICU | priority 5, authorization 2 |
| 2026-12-08T18:16:14 | PREEMPTED | R1 | 1 | medical item | Pharmacy | Laboratory | interrupted by U1 (priority 5) |
| 2026-12-08T18:16:14 | STARTED | U1 | 5 | medical item | Emergency | ICU | pickup stage; target Emergency |
| 2026-12-08T18:16:14 | ROUTE_PLANNED | U1 | 5 | medical item | Emergency | ICU | initial: 10.9 m to Emergency (astar8, 8227 cells expanded) |
| 2026-12-08T18:16:46 | PICKED_UP | U1 | 5 | medical item | Emergency | ICU | medical item collected at Emergency |
| 2026-12-08T18:16:48 | ROUTE_PLANNED | U1 | 5 | medical item | Emergency | ICU | initial: 6.5 m to ICU (astar8, 1310 cells expanded) |
| 2026-12-08T18:17:07 | COMPLETED | U1 | 5 | medical item | Emergency | ICU | medical item delivered to ICU |
| 2026-12-08T18:17:08 | RESUMED | R1 | 1 | medical item | Pharmacy | Laboratory | delivery stage; target Laboratory |
| 2026-12-08T18:17:09 | ROUTE_PLANNED | R1 | 1 | medical item | Pharmacy | Laboratory | initial: 13.1 m to Laboratory (astar8, 9147 cells expanded) |
| 2026-12-08T18:17:14 | REPLANNED | R1 | 1 | medical item | Pharmacy | Laboratory | a moving obstacle stays on the route: 11.8 m to Laboratory (astar8, 3912 cells expanded) |
| 2026-12-08T18:17:26 | REPLANNED | R1 | 1 | medical item | Pharmacy | Laboratory | route blocked by a static obstacle: 7.9 m to Laboratory (astar8, 4465 cells expanded) |
| 2026-12-08T18:17:51 | COMPLETED | R1 | 1 | medical item | Pharmacy | Laboratory | medical item delivered to Laboratory |
| 2026-12-08T18:17:52 | STARTED | R2 | 1 | medical item | Reception | Ward | pickup stage; target Reception |
| 2026-12-08T18:17:52 | ROUTE_PLANNED | R2 | 1 | medical item | Reception | Ward | initial: 7.1 m to Reception (astar8, 3933 cells expanded) |
| 2026-12-08T18:18:14 | PICKED_UP | R2 | 1 | medical item | Reception | Ward | medical item collected at Reception |
| 2026-12-08T18:18:16 | ROUTE_PLANNED | R2 | 1 | medical item | Reception | Ward | initial: 7.7 m to Ward (astar8, 2938 cells expanded) |
| 2026-12-08T18:18:24 | REPLANNED | R2 | 1 | medical item | Reception | Ward | a moving obstacle stays on the route: 7.8 m to Ward (astar8, 1534 cells expanded) |
| 2026-12-08T18:18:47 | COMPLETED | R2 | 1 | medical item | Reception | Ward | medical item delivered to Ward |
| 2026-12-08T18:18:48 | STARTED | R3 | 1 | medical item | Laboratory | Reception | pickup stage; target Laboratory |
| 2026-12-08T18:18:49 | ROUTE_PLANNED | R3 | 1 | medical item | Laboratory | Reception | initial: 9.3 m to Laboratory (astar8, 4644 cells expanded) |
| 2026-12-08T18:19:02 | REPLANNED | R3 | 1 | medical item | Laboratory | Reception | a moving obstacle stays on the route: 6.9 m to Laboratory (astar8, 2513 cells expanded) |
| 2026-12-08T18:19:07 | REPLANNED | R3 | 1 | medical item | Laboratory | Reception | a moving obstacle stays on the route: 6.2 m to Laboratory (astar8, 2332 cells expanded) |
| 2026-12-08T18:19:11 | REPLANNED | R3 | 1 | medical item | Laboratory | Reception | a moving obstacle stays on the route: 4.1 m to Laboratory (astar8, 1720 cells expanded) |
| 2026-12-08T18:19:25 | PICKED_UP | R3 | 1 | medical item | Laboratory | Reception | medical item collected at Laboratory |
| 2026-12-08T18:19:27 | ROUTE_PLANNED | R3 | 1 | medical item | Laboratory | Reception | initial: 6.9 m to Reception (astar8, 3715 cells expanded) |
| 2026-12-08T18:19:51 | COMPLETED | R3 | 1 | medical item | Laboratory | Reception | medical item delivered to Reception |
