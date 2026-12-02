# BEMO Delivery History

Larger priority numbers are more urgent. This file is append-only.

| Time | Event | Task | Priority | Payload | Pickup | Destination | Detail |
|---|---|---|---:|---|---|---|---|
| 2026-12-02T17:34:52 | ACCEPTED | D1 | 2 | medical item | Pharmacy | Ward | priority 2, authorization 1 |
| 2026-12-02T17:34:52 | ACCEPTED | D2 | 1 | medical item | Laboratory | Reception | priority 1, authorization 1 |
| 2026-12-02T17:34:52 | ACCEPTED | D3 | 1 | medical item | Pharmacy | Emergency | priority 1, authorization 1 |
| 2026-12-02T17:34:52 | STARTED | D1 | 2 | medical item | Pharmacy | Ward | pickup stage; target Pharmacy |
| 2026-12-02T17:34:52 | ROUTE_PLANNED | D1 | 2 | medical item | Pharmacy | Ward | initial: 4.3 m to Pharmacy (astar, 670 cells expanded) |
| 2026-12-02T17:35:05 | PICKED_UP | D1 | 2 | medical item | Pharmacy | Ward | medical item collected at Pharmacy |
| 2026-12-02T17:35:07 | ROUTE_PLANNED | D1 | 2 | medical item | Pharmacy | Ward | initial: 6.5 m to Ward (astar, 1268 cells expanded) |
| 2026-12-02T17:35:31 | COMPLETED | D1 | 2 | medical item | Pharmacy | Ward | medical item delivered to Ward |
| 2026-12-02T17:35:32 | STARTED | D2 | 1 | medical item | Laboratory | Reception | pickup stage; target Laboratory |
| 2026-12-02T17:35:32 | ROUTE_PLANNED | D2 | 1 | medical item | Laboratory | Reception | initial: 10.6 m to Laboratory (astar, 2978 cells expanded) |
| 2026-12-02T17:35:57 | REPLANNED | D2 | 1 | medical item | Laboratory | Reception | a moving obstacle stays on the route: 4.5 m to Laboratory (astar, 350 cells expanded) |
| 2026-12-02T17:36:00 | YIELD | D2 | 1 | medical item | Laboratory | Reception | something came within 0.62 m: stepping away |
| 2026-12-02T17:36:05 | YIELD | D2 | 1 | medical item | Laboratory | Reception | something came within 0.52 m: stepping away |
| 2026-12-02T17:36:13 | REPLANNED | D2 | 1 | medical item | Laboratory | Reception | a moving obstacle stays on the route: 7.4 m to Laboratory (astar, 2488 cells expanded) |
| 2026-12-02T17:36:17 | REPLANNED | D2 | 1 | medical item | Laboratory | Reception | a moving obstacle stays on the route: 4.8 m to Laboratory (astar, 1740 cells expanded) |
| 2026-12-02T17:36:31 | PICKED_UP | D2 | 1 | medical item | Laboratory | Reception | medical item collected at Laboratory |
| 2026-12-02T17:36:33 | ROUTE_PLANNED | D2 | 1 | medical item | Laboratory | Reception | initial: 7.5 m to Reception (astar, 2882 cells expanded) |
| 2026-12-02T17:37:02 | COMPLETED | D2 | 1 | medical item | Laboratory | Reception | medical item delivered to Reception |
| 2026-12-02T17:37:03 | STARTED | D3 | 1 | medical item | Pharmacy | Emergency | pickup stage; target Pharmacy |
| 2026-12-02T17:37:03 | ROUTE_PLANNED | D3 | 1 | medical item | Pharmacy | Emergency | initial: 13.4 m to Pharmacy (astar, 5199 cells expanded) |
| 2026-12-02T17:37:16 | REPLANNED | D3 | 1 | medical item | Pharmacy | Emergency | route blocked by a static obstacle: 10.7 m to Pharmacy (astar, 2123 cells expanded) |
| 2026-12-02T17:37:56 | PICKED_UP | D3 | 1 | medical item | Pharmacy | Emergency | medical item collected at Pharmacy |
| 2026-12-02T17:38:02 | SCAN_INVALID | D3 | 1 | medical item | Pharmacy | Emergency | front scan missing, invalid, or stale |
| 2026-12-02T17:38:12 | SCAN_INVALID | D3 | 1 | medical item | Pharmacy | Emergency | front scan missing, invalid, or stale |
| 2026-12-02T17:38:16 | SCAN_INVALID | D3 | 1 | medical item | Pharmacy | Emergency | front scan missing, invalid, or stale |
| 2026-12-02T17:38:17 | ROUTE_PLANNED | D3 | 1 | medical item | Pharmacy | Emergency | initial: 13.9 m to Emergency (astar, 4150 cells expanded) |
| 2026-12-02T17:38:19 | SCAN_INVALID | D3 | 1 | medical item | Pharmacy | Emergency | front scan missing, invalid, or stale |
| 2026-12-02T17:38:38 | REPLANNED | D3 | 1 | medical item | Pharmacy | Emergency | route blocked by a static obstacle: 8.7 m to Emergency (astar, 5958 cells expanded) |
| 2026-12-02T17:39:03 | COMPLETED | D3 | 1 | medical item | Pharmacy | Emergency | medical item delivered to Emergency |
