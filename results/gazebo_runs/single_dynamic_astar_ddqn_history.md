# BEMO Delivery History

Larger priority numbers are more urgent. This file is append-only.

| Time | Event | Task | Priority | Payload | Pickup | Destination | Detail |
|---|---|---|---:|---|---|---|---|
| 2026-12-02T15:03:33 | ACCEPTED | D1 | 2 | medical item | Pharmacy | Ward | priority 2, authorization 1 |
| 2026-12-02T15:03:33 | ACCEPTED | D2 | 1 | medical item | Laboratory | Reception | priority 1, authorization 1 |
| 2026-12-02T15:03:33 | ACCEPTED | D3 | 1 | medical item | Pharmacy | Emergency | priority 1, authorization 1 |
| 2026-12-02T15:03:33 | STARTED | D1 | 2 | medical item | Pharmacy | Ward | pickup stage; target Pharmacy |
| 2026-12-02T15:03:34 | ROUTE_PLANNED | D1 | 2 | medical item | Pharmacy | Ward | initial: 4.3 m to Pharmacy (astar, 670 cells expanded) |
| 2026-12-02T15:03:44 | PICKED_UP | D1 | 2 | medical item | Pharmacy | Ward | medical item collected at Pharmacy |
| 2026-12-02T15:03:46 | ROUTE_PLANNED | D1 | 2 | medical item | Pharmacy | Ward | initial: 6.5 m to Ward (astar, 1158 cells expanded) |
| 2026-12-02T15:03:51 | REPLANNED | D1 | 2 | medical item | Pharmacy | Ward | route blocked by a static obstacle: 6.5 m to Ward (astar, 2922 cells expanded) |
| 2026-12-02T15:03:53 | REPLANNED | D1 | 2 | medical item | Pharmacy | Ward | route blocked by a static obstacle: 21.3 m to Ward (astar, 20014 cells expanded) |
| 2026-12-02T15:03:58 | STUCK | D1 | 2 | medical item | Pharmacy | Ward | no progress for 8 s: backing up and replanning |
| 2026-12-02T15:04:01 | NO_ROUTE | D1 | 2 | medical item | Pharmacy | Ward | no route around the obstacle yet; waiting |
| 2026-12-02T15:04:02 | ROUTE_PLANNED | D1 | 2 | medical item | Pharmacy | Ward | initial: 22.5 m to Ward (astar, 21083 cells expanded) |
| 2026-12-02T15:04:08 | BLOCKED | D1 | 2 | medical item | Pharmacy | Ward | obstacle in front for 6 s: backing up and replanning |
| 2026-12-02T15:04:11 | NO_ROUTE | D1 | 2 | medical item | Pharmacy | Ward | no route around the obstacle yet; waiting |
| 2026-12-02T15:04:12 | WAITING_FOR_ROUTE | D1 | 2 | medical item | Pharmacy | Ward | no route for 1 s: A* found no route: the goal is not connected to the start through explored free space (map 478 x 278 cells, lower-left corner (-1.5, -6.9), 248 m2 of explored floor) |
| 2026-12-02T15:04:21 | WAITING_FOR_ROUTE | D1 | 2 | medical item | Pharmacy | Ward | no route for 11 s: A* found no route: the goal is not connected to the start through explored free space (map 478 x 278 cells, lower-left corner (-1.5, -6.9), 248 m2 of explored floor) |
| 2026-12-02T15:04:31 | WAITING_FOR_ROUTE | D1 | 2 | medical item | Pharmacy | Ward | no route for 21 s: A* found no route: the goal is not connected to the start through explored free space (map 478 x 278 cells, lower-left corner (-1.5, -6.9), 248 m2 of explored floor) |
| 2026-12-02T15:04:42 | WAITING_FOR_ROUTE | D1 | 2 | medical item | Pharmacy | Ward | no route for 31 s: A* found no route: the goal is not connected to the start through explored free space (map 478 x 278 cells, lower-left corner (-1.5, -6.9), 248 m2 of explored floor) |
| 2026-12-02T15:04:51 | FAILED | D1 | 2 | medical item | Pharmacy | Ward | no route for 41 s: A* found no route: the goal is not connected to the start through explored free space (map 478 x 278 cells, lower-left corner (-1.5, -6.9), 248 m2 of explored floor) |
| 2026-12-02T15:04:51 | STARTED | D2 | 1 | medical item | Laboratory | Reception | pickup stage; target Laboratory |
| 2026-12-02T15:04:51 | ROUTE_PLANNED | D2 | 1 | medical item | Laboratory | Reception | initial: 9.8 m to Laboratory (astar, 6745 cells expanded) |
| 2026-12-02T15:05:04 | REPLANNED | D2 | 1 | medical item | Laboratory | Reception | route blocked by a static obstacle: 5.8 m to Laboratory (astar, 1155 cells expanded) |
| 2026-12-02T15:05:09 | REPLANNED | D2 | 1 | medical item | Laboratory | Reception | a moving obstacle stays on the route: 5.1 m to Laboratory (astar, 536 cells expanded) |
| 2026-12-02T15:05:15 | STUCK | D2 | 1 | medical item | Laboratory | Reception | no progress for 8 s: backing up and replanning |
| 2026-12-02T15:05:17 | REPLANNED | D2 | 1 | medical item | Laboratory | Reception | recovered from a blocked stop: 5.2 m to Laboratory (astar, 726 cells expanded) |
| 2026-12-02T15:05:31 | PICKED_UP | D2 | 1 | medical item | Laboratory | Reception | medical item collected at Laboratory |
| 2026-12-02T15:05:33 | ROUTE_PLANNED | D2 | 1 | medical item | Laboratory | Reception | initial: 7.8 m to Reception (astar, 3354 cells expanded) |
| 2026-12-02T15:05:54 | COMPLETED | D2 | 1 | medical item | Laboratory | Reception | medical item delivered to Reception |
| 2026-12-02T15:05:55 | STARTED | D3 | 1 | medical item | Pharmacy | Emergency | pickup stage; target Pharmacy |
| 2026-12-02T15:05:56 | ROUTE_PLANNED | D3 | 1 | medical item | Pharmacy | Emergency | initial: 13.4 m to Pharmacy (astar, 5502 cells expanded) |
| 2026-12-02T15:06:02 | REPLANNED | D3 | 1 | medical item | Pharmacy | Emergency | route blocked by a static obstacle: 13.2 m to Pharmacy (astar, 5722 cells expanded) |
| 2026-12-02T15:06:07 | REPLANNED | D3 | 1 | medical item | Pharmacy | Emergency | route blocked by a static obstacle: 16.7 m to Pharmacy (astar, 9584 cells expanded) |
| 2026-12-02T15:06:13 | STUCK | D3 | 1 | medical item | Pharmacy | Emergency | no progress for 8 s: backing up and replanning |
| 2026-12-02T15:06:16 | REPLANNED | D3 | 1 | medical item | Pharmacy | Emergency | recovered from a blocked stop: 12.0 m to Pharmacy (astar, 5393 cells expanded) |
| 2026-12-02T15:06:22 | REPLANNED | D3 | 1 | medical item | Pharmacy | Emergency | a moving obstacle stays on the route: 10.3 m to Pharmacy (astar, 3241 cells expanded) |
| 2026-12-02T15:06:25 | REPLANNED | D3 | 1 | medical item | Pharmacy | Emergency | a moving obstacle stays on the route: 10.6 m to Pharmacy (astar, 3454 cells expanded) |
| 2026-12-02T15:06:29 | YIELD | D3 | 1 | medical item | Pharmacy | Emergency | something came within 0.58 m: stepping away |
| 2026-12-02T15:06:40 | REPLANNED | D3 | 1 | medical item | Pharmacy | Emergency | a moving obstacle stays on the route: 6.8 m to Pharmacy (astar, 2097 cells expanded) |
| 2026-12-02T15:06:53 | REPLANNED | D3 | 1 | medical item | Pharmacy | Emergency | a moving obstacle stays on the route: 3.4 m to Pharmacy (astar, 1023 cells expanded) |
| 2026-12-02T15:07:01 | PICKED_UP | D3 | 1 | medical item | Pharmacy | Emergency | medical item collected at Pharmacy |
| 2026-12-02T15:07:03 | ROUTE_PLANNED | D3 | 1 | medical item | Pharmacy | Emergency | initial: 14.6 m to Emergency (astar, 9856 cells expanded) |
| 2026-12-02T15:07:06 | REPLANNED | D3 | 1 | medical item | Pharmacy | Emergency | a moving obstacle stays on the route: 13.8 m to Emergency (astar, 4040 cells expanded) |
| 2026-12-02T15:07:41 | REPLANNED | D3 | 1 | medical item | Pharmacy | Emergency | route blocked by a static obstacle: 3.0 m to Emergency (astar, 605 cells expanded) |
| 2026-12-02T15:07:47 | STUCK | D3 | 1 | medical item | Pharmacy | Emergency | no progress for 8 s: backing up and replanning |
| 2026-12-02T15:07:50 | REPLANNED | D3 | 1 | medical item | Pharmacy | Emergency | recovered from a blocked stop: 3.1 m to Emergency (astar, 642 cells expanded) |
| 2026-12-02T15:07:59 | COMPLETED | D3 | 1 | medical item | Pharmacy | Emergency | medical item delivered to Emergency |
