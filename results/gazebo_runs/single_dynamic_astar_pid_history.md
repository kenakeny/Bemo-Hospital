# BEMO Delivery History

Larger priority numbers are more urgent. This file is append-only.

| Time | Event | Task | Priority | Payload | Pickup | Destination | Detail |
|---|---|---|---:|---|---|---|---|
| 2026-12-02T12:05:18 | ACCEPTED | D1 | 2 | medical item | Pharmacy | Ward | priority 2, authorization 1 |
| 2026-12-02T12:05:18 | ACCEPTED | D2 | 1 | medical item | Laboratory | Reception | priority 1, authorization 1 |
| 2026-12-02T12:05:18 | ACCEPTED | D3 | 1 | medical item | Pharmacy | Emergency | priority 1, authorization 1 |
| 2026-12-02T12:05:18 | STARTED | D1 | 2 | medical item | Pharmacy | Ward | pickup stage; target Pharmacy |
| 2026-12-02T12:05:18 | ROUTE_PLANNED | D1 | 2 | medical item | Pharmacy | Ward | initial: 4.3 m to Pharmacy (astar, 670 cells expanded) |
| 2026-12-02T12:05:22 | REPLANNED | D1 | 2 | medical item | Pharmacy | Ward | a moving obstacle stays on the route: 3.5 m to Pharmacy (astar, 797 cells expanded) |
| 2026-12-02T12:05:23 | YIELD | D1 | 2 | medical item | Pharmacy | Ward | something came within 0.61 m: stepping away |
| 2026-12-02T12:05:30 | PICKED_UP | D1 | 2 | medical item | Pharmacy | Ward | medical item collected at Pharmacy |
| 2026-12-02T12:05:32 | ROUTE_PLANNED | D1 | 2 | medical item | Pharmacy | Ward | initial: 6.4 m to Ward (astar, 1092 cells expanded) |
| 2026-12-02T12:05:46 | REPLANNED | D1 | 2 | medical item | Pharmacy | Ward | a moving obstacle stays on the route: 4.1 m to Ward (astar, 737 cells expanded) |
| 2026-12-02T12:05:56 | COMPLETED | D1 | 2 | medical item | Pharmacy | Ward | medical item delivered to Ward |
| 2026-12-02T12:05:57 | STARTED | D2 | 1 | medical item | Laboratory | Reception | pickup stage; target Laboratory |
| 2026-12-02T12:05:57 | ROUTE_PLANNED | D2 | 1 | medical item | Laboratory | Reception | initial: 10.6 m to Laboratory (astar, 2035 cells expanded) |
| 2026-12-02T12:06:01 | REPLANNED | D2 | 1 | medical item | Laboratory | Reception | route blocked by a static obstacle: 11.2 m to Laboratory (astar, 2375 cells expanded) |
| 2026-12-02T12:06:22 | REPLANNED | D2 | 1 | medical item | Laboratory | Reception | a moving obstacle stays on the route: 4.0 m to Laboratory (astar, 363 cells expanded) |
| 2026-12-02T12:06:24 | YIELD | D2 | 1 | medical item | Laboratory | Reception | something came within 0.64 m: stepping away |
| 2026-12-02T12:06:29 | YIELD | D2 | 1 | medical item | Laboratory | Reception | something came within 0.58 m: stepping away |
| 2026-12-02T12:06:34 | REPLANNED | D2 | 1 | medical item | Laboratory | Reception | a moving obstacle stays on the route: 8.0 m to Laboratory (astar, 2189 cells expanded) |
| 2026-12-02T12:06:41 | REPLANNED | D2 | 1 | medical item | Laboratory | Reception | a moving obstacle stays on the route: 4.7 m to Laboratory (astar, 1929 cells expanded) |
| 2026-12-02T12:06:53 | PICKED_UP | D2 | 1 | medical item | Laboratory | Reception | medical item collected at Laboratory |
| 2026-12-02T12:06:55 | ROUTE_PLANNED | D2 | 1 | medical item | Laboratory | Reception | initial: 7.5 m to Reception (astar, 3752 cells expanded) |
| 2026-12-02T12:07:18 | COMPLETED | D2 | 1 | medical item | Laboratory | Reception | medical item delivered to Reception |
| 2026-12-02T12:07:19 | STARTED | D3 | 1 | medical item | Pharmacy | Emergency | pickup stage; target Pharmacy |
| 2026-12-02T12:07:19 | ROUTE_PLANNED | D3 | 1 | medical item | Pharmacy | Emergency | initial: 13.4 m to Pharmacy (astar, 5499 cells expanded) |
| 2026-12-02T12:07:33 | REPLANNED | D3 | 1 | medical item | Pharmacy | Emergency | a moving obstacle stays on the route: 9.4 m to Pharmacy (astar, 2603 cells expanded) |
| 2026-12-02T12:08:00 | PICKED_UP | D3 | 1 | medical item | Pharmacy | Emergency | medical item collected at Pharmacy |
| 2026-12-02T12:08:02 | ROUTE_PLANNED | D3 | 1 | medical item | Pharmacy | Emergency | initial: 14.1 m to Emergency (astar, 4254 cells expanded) |
| 2026-12-02T12:08:17 | REPLANNED | D3 | 1 | medical item | Pharmacy | Emergency | route blocked by a static obstacle: 8.5 m to Emergency (astar, 5061 cells expanded) |
| 2026-12-02T12:08:40 | COMPLETED | D3 | 1 | medical item | Pharmacy | Emergency | medical item delivered to Emergency |
