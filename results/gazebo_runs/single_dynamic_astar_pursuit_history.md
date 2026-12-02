# BEMO Delivery History

Larger priority numbers are more urgent. This file is append-only.

| Time | Event | Task | Priority | Payload | Pickup | Destination | Detail |
|---|---|---|---:|---|---|---|---|
| 2026-12-02T12:00:46 | ACCEPTED | D1 | 2 | medical item | Pharmacy | Ward | priority 2, authorization 1 |
| 2026-12-02T12:00:46 | ACCEPTED | D2 | 1 | medical item | Laboratory | Reception | priority 1, authorization 1 |
| 2026-12-02T12:00:46 | ACCEPTED | D3 | 1 | medical item | Pharmacy | Emergency | priority 1, authorization 1 |
| 2026-12-02T12:00:46 | STARTED | D1 | 2 | medical item | Pharmacy | Ward | pickup stage; target Pharmacy |
| 2026-12-02T12:00:46 | ROUTE_PLANNED | D1 | 2 | medical item | Pharmacy | Ward | initial: 4.3 m to Pharmacy (astar, 670 cells expanded) |
| 2026-12-02T12:00:59 | PICKED_UP | D1 | 2 | medical item | Pharmacy | Ward | medical item collected at Pharmacy |
| 2026-12-02T12:01:01 | ROUTE_PLANNED | D1 | 2 | medical item | Pharmacy | Ward | initial: 6.6 m to Ward (astar, 1290 cells expanded) |
| 2026-12-02T12:01:26 | COMPLETED | D1 | 2 | medical item | Pharmacy | Ward | medical item delivered to Ward |
| 2026-12-02T12:01:27 | STARTED | D2 | 1 | medical item | Laboratory | Reception | pickup stage; target Laboratory |
| 2026-12-02T12:01:28 | ROUTE_PLANNED | D2 | 1 | medical item | Laboratory | Reception | initial: 10.7 m to Laboratory (astar, 1964 cells expanded) |
| 2026-12-02T12:01:50 | REPLANNED | D2 | 1 | medical item | Laboratory | Reception | a moving obstacle stays on the route: 5.7 m to Laboratory (astar, 497 cells expanded) |
| 2026-12-02T12:01:54 | REPLANNED | D2 | 1 | medical item | Laboratory | Reception | a moving obstacle stays on the route: 6.9 m to Laboratory (astar, 1626 cells expanded) |
| 2026-12-02T12:01:55 | YIELD | D2 | 1 | medical item | Laboratory | Reception | something came within 0.63 m: stepping away |
| 2026-12-02T12:02:08 | REPLANNED | D2 | 1 | medical item | Laboratory | Reception | a moving obstacle stays on the route: 6.8 m to Laboratory (astar, 3586 cells expanded) |
| 2026-12-02T12:02:12 | REPLANNED | D2 | 1 | medical item | Laboratory | Reception | a moving obstacle stays on the route: 4.6 m to Laboratory (astar, 870 cells expanded) |
| 2026-12-02T12:02:25 | PICKED_UP | D2 | 1 | medical item | Laboratory | Reception | medical item collected at Laboratory |
| 2026-12-02T12:02:27 | ROUTE_PLANNED | D2 | 1 | medical item | Laboratory | Reception | initial: 7.5 m to Reception (astar, 2846 cells expanded) |
| 2026-12-02T12:02:57 | COMPLETED | D2 | 1 | medical item | Laboratory | Reception | medical item delivered to Reception |
| 2026-12-02T12:02:58 | STARTED | D3 | 1 | medical item | Pharmacy | Emergency | pickup stage; target Pharmacy |
| 2026-12-02T12:02:58 | ROUTE_PLANNED | D3 | 1 | medical item | Pharmacy | Emergency | initial: 13.5 m to Pharmacy (astar, 6067 cells expanded) |
| 2026-12-02T12:03:13 | REPLANNED | D3 | 1 | medical item | Pharmacy | Emergency | route blocked by a static obstacle: 10.9 m to Pharmacy (astar, 2192 cells expanded) |
| 2026-12-02T12:03:46 | PICKED_UP | D3 | 1 | medical item | Pharmacy | Emergency | medical item collected at Pharmacy |
| 2026-12-02T12:03:48 | ROUTE_PLANNED | D3 | 1 | medical item | Pharmacy | Emergency | initial: 14.1 m to Emergency (astar, 5192 cells expanded) |
| 2026-12-02T12:04:28 | COMPLETED | D3 | 1 | medical item | Pharmacy | Emergency | medical item delivered to Emergency |
