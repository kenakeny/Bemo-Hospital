# BEMO Delivery History

Larger priority numbers are more urgent. This file is append-only.

| Time | Event | Task | Priority | Payload | Pickup | Destination | Detail |
|---|---|---|---:|---|---|---|---|
| 2026-12-02T20:12:42 | ACCEPTED | D1 | 2 | medical item | Pharmacy | Ward | priority 2, authorization 1 |
| 2026-12-02T20:12:42 | ACCEPTED | D2 | 1 | medical item | Laboratory | Reception | priority 1, authorization 1 |
| 2026-12-02T20:12:42 | ACCEPTED | D3 | 1 | medical item | Pharmacy | Emergency | priority 1, authorization 1 |
| 2026-12-02T20:12:42 | STARTED | D1 | 2 | medical item | Pharmacy | Ward | pickup stage; target Pharmacy |
| 2026-12-02T20:12:42 | ROUTE_PLANNED | D1 | 2 | medical item | Pharmacy | Ward | initial: 3.6 m to Pharmacy (astar8, 430 cells expanded) |
| 2026-12-02T20:12:45 | REPLANNED | D1 | 2 | medical item | Pharmacy | Ward | route blocked by a static obstacle: 3.6 m to Pharmacy (astar8, 1458 cells expanded) |
| 2026-12-02T20:12:56 | PICKED_UP | D1 | 2 | medical item | Pharmacy | Ward | medical item collected at Pharmacy |
| 2026-12-02T20:12:58 | ROUTE_PLANNED | D1 | 2 | medical item | Pharmacy | Ward | initial: 6.0 m to Ward (astar8, 330 cells expanded) |
| 2026-12-02T20:13:03 | REPLANNED | D1 | 2 | medical item | Pharmacy | Ward | a moving obstacle stays on the route: 5.6 m to Ward (astar8, 3256 cells expanded) |
| 2026-12-02T20:13:21 | COMPLETED | D1 | 2 | medical item | Pharmacy | Ward | medical item delivered to Ward |
| 2026-12-02T20:13:22 | STARTED | D2 | 1 | medical item | Laboratory | Reception | pickup stage; target Laboratory |
| 2026-12-02T20:13:22 | ROUTE_PLANNED | D2 | 1 | medical item | Laboratory | Reception | initial: 9.0 m to Laboratory (astar8, 4564 cells expanded) |
| 2026-12-02T20:13:25 | REPLANNED | D2 | 1 | medical item | Laboratory | Reception | a moving obstacle stays on the route: 9.0 m to Laboratory (astar8, 4222 cells expanded) |
| 2026-12-02T20:13:29 | REPLANNED | D2 | 1 | medical item | Laboratory | Reception | a moving obstacle stays on the route: 9.7 m to Laboratory (astar8, 9726 cells expanded) |
| 2026-12-02T20:13:35 | REPLANNED | D2 | 1 | medical item | Laboratory | Reception | a moving obstacle stays on the route: 7.3 m to Laboratory (astar8, 4743 cells expanded) |
| 2026-12-02T20:13:39 | REPLANNED | D2 | 1 | medical item | Laboratory | Reception | a moving obstacle stays on the route: 5.7 m to Laboratory (astar8, 1409 cells expanded) |
| 2026-12-02T20:13:43 | REPLANNED | D2 | 1 | medical item | Laboratory | Reception | a moving obstacle stays on the route: 4.4 m to Laboratory (astar8, 803 cells expanded) |
| 2026-12-02T20:13:47 | REPLANNED | D2 | 1 | medical item | Laboratory | Reception | a moving obstacle stays on the route: 5.4 m to Laboratory (astar8, 2416 cells expanded) |
| 2026-12-02T20:13:48 | YIELD | D2 | 1 | medical item | Laboratory | Reception | something came within 0.61 m: stepping away |
| 2026-12-02T20:14:04 | PICKED_UP | D2 | 1 | medical item | Laboratory | Reception | medical item collected at Laboratory |
| 2026-12-02T20:14:06 | ROUTE_PLANNED | D2 | 1 | medical item | Laboratory | Reception | initial: 7.5 m to Reception (astar8, 4490 cells expanded) |
| 2026-12-02T20:14:12 | STUCK | D2 | 1 | medical item | Laboratory | Reception | no progress for 8 s: backing up and replanning |
| 2026-12-02T20:14:15 | REPLANNED | D2 | 1 | medical item | Laboratory | Reception | recovered from a blocked stop: 16.3 m to Reception (astar8, 19808 cells expanded) |
| 2026-12-02T20:14:51 | REPLANNED | D2 | 1 | medical item | Laboratory | Reception | a moving obstacle stays on the route: 5.0 m to Reception (astar8, 2960 cells expanded) |
| 2026-12-02T20:14:55 | REPLANNED | D2 | 1 | medical item | Laboratory | Reception | a moving obstacle stays on the route: 3.8 m to Reception (astar8, 666 cells expanded) |
| 2026-12-02T20:15:05 | YIELD | D2 | 1 | medical item | Laboratory | Reception | something came within 0.57 m: stepping away |
| 2026-12-02T20:15:07 | COMPLETED | D2 | 1 | medical item | Laboratory | Reception | medical item delivered to Reception |
| 2026-12-02T20:15:08 | STARTED | D3 | 1 | medical item | Pharmacy | Emergency | pickup stage; target Pharmacy |
| 2026-12-02T20:15:09 | ROUTE_PLANNED | D3 | 1 | medical item | Pharmacy | Emergency | initial: 13.4 m to Pharmacy (astar8, 11279 cells expanded) |
| 2026-12-02T20:15:17 | YIELD | D3 | 1 | medical item | Pharmacy | Emergency | something came within 0.63 m: stepping away |
| 2026-12-02T20:15:19 | REPLANNED | D3 | 1 | medical item | Pharmacy | Emergency | a moving obstacle stays on the route: 10.4 m to Pharmacy (astar8, 4212 cells expanded) |
| 2026-12-02T20:15:26 | BLOCKED | D3 | 1 | medical item | Pharmacy | Emergency | obstacle in front for 6 s (rear blocked or unavailable): replanning in place |
| 2026-12-02T20:15:26 | REPLANNED | D3 | 1 | medical item | Pharmacy | Emergency | blocked ahead with rear blocked or unavailable: 17.1 m to Pharmacy (astar8, 22166 cells expanded) |
| 2026-12-02T20:15:30 | REPLANNED | D3 | 1 | medical item | Pharmacy | Emergency | a moving obstacle stays on the route: 15.6 m to Pharmacy (astar8, 20346 cells expanded) |
| 2026-12-02T20:15:34 | REPLANNED | D3 | 1 | medical item | Pharmacy | Emergency | a moving obstacle stays on the route: 11.0 m to Pharmacy (astar8, 5130 cells expanded) |
| 2026-12-02T20:15:52 | REPLANNED | D3 | 1 | medical item | Pharmacy | Emergency | a moving obstacle stays on the route: 11.1 m to Pharmacy (astar8, 12436 cells expanded) |
| 2026-12-02T20:16:15 | REPLANNED | D3 | 1 | medical item | Pharmacy | Emergency | a moving obstacle stays on the route: 2.0 m to Pharmacy (astar8, 156 cells expanded) |
| 2026-12-02T20:16:21 | BLOCKED | D3 | 1 | medical item | Pharmacy | Emergency | obstacle in front for 6 s: backing up and replanning |
| 2026-12-02T20:16:24 | REPLANNED | D3 | 1 | medical item | Pharmacy | Emergency | recovered from a blocked stop: 2.0 m to Pharmacy (astar8, 152 cells expanded) |
| 2026-12-02T20:16:24 | STUCK | D3 | 1 | medical item | Pharmacy | Emergency | no progress for 8 s: backing up and replanning |
| 2026-12-02T20:16:26 | REPLANNED | D3 | 1 | medical item | Pharmacy | Emergency | recovered from a blocked stop: 2.1 m to Pharmacy (astar8, 131 cells expanded) |
| 2026-12-02T20:16:32 | STUCK | D3 | 1 | medical item | Pharmacy | Emergency | no progress for 8 s: backing up and replanning |
| 2026-12-02T20:16:35 | REPLANNED | D3 | 1 | medical item | Pharmacy | Emergency | recovered from a blocked stop: 2.3 m to Pharmacy (astar8, 161 cells expanded) |
| 2026-12-02T20:16:40 | STUCK | D3 | 1 | medical item | Pharmacy | Emergency | no progress for 8 s: backing up and replanning |
| 2026-12-02T20:16:43 | REPLANNED | D3 | 1 | medical item | Pharmacy | Emergency | recovered from a blocked stop: 2.3 m to Pharmacy (astar8, 149 cells expanded) |
| 2026-12-02T20:16:47 | PICKED_UP | D3 | 1 | medical item | Pharmacy | Emergency | medical item collected at Pharmacy |
| 2026-12-02T20:16:50 | ROUTE_PLANNED | D3 | 1 | medical item | Pharmacy | Emergency | initial: 13.1 m to Emergency (astar8, 6870 cells expanded) |
| 2026-12-02T20:17:29 | COMPLETED | D3 | 1 | medical item | Pharmacy | Emergency | medical item delivered to Emergency |
