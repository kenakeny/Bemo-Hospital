# BEMO Delivery History

Larger priority numbers are more urgent. This file is append-only.

| Time | Event | Task | Priority | Payload | Pickup | Destination | Detail |
|---|---|---|---:|---|---|---|---|
| 2026-12-02T19:46:22 | ACCEPTED | D1 | 2 | medical item | Pharmacy | Ward | priority 2, authorization 1 |
| 2026-12-02T19:46:22 | ACCEPTED | D2 | 1 | medical item | Laboratory | Reception | priority 1, authorization 1 |
| 2026-12-02T19:46:22 | STARTED | D1 | 2 | medical item | Pharmacy | Ward | pickup stage; target Pharmacy |
| 2026-12-02T19:46:22 | ROUTE_PLANNED | D1 | 2 | medical item | Pharmacy | Ward | initial: 3.6 m to Pharmacy (astar8, 430 cells expanded) |
| 2026-12-02T19:46:22 | ACCEPTED | D3 | 1 | medical item | Pharmacy | Emergency | priority 1, authorization 1 |
| 2026-12-02T19:46:33 | PICKED_UP | D1 | 2 | medical item | Pharmacy | Ward | medical item collected at Pharmacy |
| 2026-12-02T19:46:35 | ROUTE_PLANNED | D1 | 2 | medical item | Pharmacy | Ward | initial: 5.9 m to Ward (astar8, 467 cells expanded) |
| 2026-12-02T19:46:38 | REPLANNED | D1 | 2 | medical item | Pharmacy | Ward | a moving obstacle stays on the route: 6.6 m to Ward (astar8, 5363 cells expanded) |
| 2026-12-02T19:46:46 | REPLANNED | D1 | 2 | medical item | Pharmacy | Ward | a moving obstacle stays on the route: 4.1 m to Ward (astar8, 1007 cells expanded) |
| 2026-12-02T19:46:56 | COMPLETED | D1 | 2 | medical item | Pharmacy | Ward | medical item delivered to Ward |
| 2026-12-02T19:46:57 | STARTED | D2 | 1 | medical item | Laboratory | Reception | pickup stage; target Laboratory |
| 2026-12-02T19:46:58 | ROUTE_PLANNED | D2 | 1 | medical item | Laboratory | Reception | initial: 9.3 m to Laboratory (astar8, 4191 cells expanded) |
| 2026-12-02T19:47:21 | YIELD | D2 | 1 | medical item | Laboratory | Reception | something came within 0.62 m: stepping away |
| 2026-12-02T19:47:29 | PICKED_UP | D2 | 1 | medical item | Laboratory | Reception | medical item collected at Laboratory |
| 2026-12-02T19:47:32 | ROUTE_PLANNED | D2 | 1 | medical item | Laboratory | Reception | initial: 7.1 m to Reception (astar8, 3742 cells expanded) |
| 2026-12-02T19:47:39 | REPLANNED | D2 | 1 | medical item | Laboratory | Reception | a moving obstacle stays on the route: 5.3 m to Reception (astar8, 2384 cells expanded) |
| 2026-12-02T19:47:41 | YIELD | D2 | 1 | medical item | Laboratory | Reception | something came within 0.60 m: stepping away |
| 2026-12-02T19:47:52 | COMPLETED | D2 | 1 | medical item | Laboratory | Reception | medical item delivered to Reception |
| 2026-12-02T19:47:53 | STARTED | D3 | 1 | medical item | Pharmacy | Emergency | pickup stage; target Pharmacy |
| 2026-12-02T19:47:53 | ROUTE_PLANNED | D3 | 1 | medical item | Pharmacy | Emergency | initial: 12.0 m to Pharmacy (astar8, 8564 cells expanded) |
| 2026-12-02T19:48:07 | REPLANNED | D3 | 1 | medical item | Pharmacy | Emergency | route blocked by a static obstacle: 9.2 m to Pharmacy (astar8, 4621 cells expanded) |
| 2026-12-02T19:48:24 | REPLANNED | D3 | 1 | medical item | Pharmacy | Emergency | route blocked by a static obstacle: 3.0 m to Pharmacy (astar8, 981 cells expanded) |
| 2026-12-02T19:48:33 | PICKED_UP | D3 | 1 | medical item | Pharmacy | Emergency | medical item collected at Pharmacy |
| 2026-12-02T19:48:37 | ROUTE_PLANNED | D3 | 1 | medical item | Pharmacy | Emergency | initial: 12.8 m to Emergency (astar8, 3204 cells expanded) |
| 2026-12-02T19:48:44 | SCAN_INVALID | D3 | 1 | medical item | Pharmacy | Emergency | front scan missing, invalid, or stale |
| 2026-12-02T19:48:53 | SCAN_INVALID | D3 | 1 | medical item | Pharmacy | Emergency | front scan missing, invalid, or stale |
| 2026-12-02T19:49:26 | STUCK | D3 | 1 | medical item | Pharmacy | Emergency | no progress for 8 s: backing up and replanning |
| 2026-12-02T19:49:29 | REPLANNED | D3 | 1 | medical item | Pharmacy | Emergency | recovered from a blocked stop: 12.8 m to Emergency (astar8, 3263 cells expanded) |
| 2026-12-02T19:49:45 | REPLANNED | D3 | 1 | medical item | Pharmacy | Emergency | route blocked by a static obstacle: 8.3 m to Emergency (astar8, 6312 cells expanded) |
| 2026-12-02T19:50:06 | STUCK | D3 | 1 | medical item | Pharmacy | Emergency | no progress for 8 s: backing up and replanning |
| 2026-12-02T19:50:08 | REPLANNED | D3 | 1 | medical item | Pharmacy | Emergency | recovered from a blocked stop: 4.0 m to Emergency (astar8, 377 cells expanded) |
| 2026-12-02T19:50:14 | STUCK | D3 | 1 | medical item | Pharmacy | Emergency | no progress for 8 s: backing up and replanning |
| 2026-12-02T19:50:17 | REPLANNED | D3 | 1 | medical item | Pharmacy | Emergency | recovered from a blocked stop: 4.2 m to Emergency (astar8, 378 cells expanded) |
| 2026-12-02T19:50:28 | COMPLETED | D3 | 1 | medical item | Pharmacy | Emergency | medical item delivered to Emergency |
