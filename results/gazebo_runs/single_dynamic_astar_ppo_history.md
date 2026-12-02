# BEMO Delivery History

Larger priority numbers are more urgent. This file is append-only.

| Time | Event | Task | Priority | Payload | Pickup | Destination | Detail |
|---|---|---|---:|---|---|---|---|
| 2026-12-02T18:17:33 | ACCEPTED | D1 | 2 | medical item | Pharmacy | Ward | priority 2, authorization 1 |
| 2026-12-02T18:17:33 | ACCEPTED | D2 | 1 | medical item | Laboratory | Reception | priority 1, authorization 1 |
| 2026-12-02T18:17:33 | ACCEPTED | D3 | 1 | medical item | Pharmacy | Emergency | priority 1, authorization 1 |
| 2026-12-02T18:17:33 | STARTED | D1 | 2 | medical item | Pharmacy | Ward | pickup stage; target Pharmacy |
| 2026-12-02T18:17:33 | ROUTE_PLANNED | D1 | 2 | medical item | Pharmacy | Ward | initial: 4.3 m to Pharmacy (astar, 670 cells expanded) |
| 2026-12-02T18:17:34 | REPLANNED | D1 | 2 | medical item | Pharmacy | Ward | a moving obstacle stays on the route: 3.6 m to Pharmacy (astar, 843 cells expanded) |
| 2026-12-02T18:17:46 | PICKED_UP | D1 | 2 | medical item | Pharmacy | Ward | medical item collected at Pharmacy |
| 2026-12-02T18:17:48 | ROUTE_PLANNED | D1 | 2 | medical item | Pharmacy | Ward | initial: 7.1 m to Ward (astar, 2062 cells expanded) |
| 2026-12-02T18:18:08 | COMPLETED | D1 | 2 | medical item | Pharmacy | Ward | medical item delivered to Ward |
| 2026-12-02T18:18:09 | STARTED | D2 | 1 | medical item | Laboratory | Reception | pickup stage; target Laboratory |
| 2026-12-02T18:18:09 | ROUTE_PLANNED | D2 | 1 | medical item | Laboratory | Reception | initial: 10.7 m to Laboratory (astar, 1753 cells expanded) |
| 2026-12-02T18:18:33 | REPLANNED | D2 | 1 | medical item | Laboratory | Reception | a moving obstacle stays on the route: 3.6 m to Laboratory (astar, 385 cells expanded) |
| 2026-12-02T18:18:34 | YIELD | D2 | 1 | medical item | Laboratory | Reception | something came within 0.58 m: stepping away |
| 2026-12-02T18:18:39 | YIELD | D2 | 1 | medical item | Laboratory | Reception | something came within 0.61 m: stepping away |
| 2026-12-02T18:18:43 | REPLANNED | D2 | 1 | medical item | Laboratory | Reception | route blocked by a static obstacle: 5.7 m to Laboratory (astar, 1548 cells expanded) |
| 2026-12-02T18:18:51 | YIELD | D2 | 1 | medical item | Laboratory | Reception | something came within 0.63 m: stepping away |
| 2026-12-02T18:18:56 | YIELD | D2 | 1 | medical item | Laboratory | Reception | something came within 0.43 m: no room to step away, holding still |
| 2026-12-02T18:19:02 | REPLANNED | D2 | 1 | medical item | Laboratory | Reception | a moving obstacle stays on the route: 3.2 m to Laboratory (astar, 587 cells expanded) |
| 2026-12-02T18:19:06 | STUCK | D2 | 1 | medical item | Laboratory | Reception | no progress for 8 s: backing up and replanning |
| 2026-12-02T18:19:08 | REPLANNED | D2 | 1 | medical item | Laboratory | Reception | recovered from a blocked stop: 3.2 m to Laboratory (astar, 551 cells expanded) |
| 2026-12-02T18:19:16 | PICKED_UP | D2 | 1 | medical item | Laboratory | Reception | medical item collected at Laboratory |
| 2026-12-02T18:19:18 | ROUTE_PLANNED | D2 | 1 | medical item | Laboratory | Reception | initial: 7.7 m to Reception (astar, 3018 cells expanded) |
| 2026-12-02T18:19:40 | COMPLETED | D2 | 1 | medical item | Laboratory | Reception | medical item delivered to Reception |
| 2026-12-02T18:19:41 | STARTED | D3 | 1 | medical item | Pharmacy | Emergency | pickup stage; target Pharmacy |
| 2026-12-02T18:19:41 | ROUTE_PLANNED | D3 | 1 | medical item | Pharmacy | Emergency | initial: 13.6 m to Pharmacy (astar, 5805 cells expanded) |
| 2026-12-02T18:19:57 | REPLANNED | D3 | 1 | medical item | Pharmacy | Emergency | a moving obstacle stays on the route: 9.5 m to Pharmacy (astar, 3161 cells expanded) |
| 2026-12-02T18:20:20 | PICKED_UP | D3 | 1 | medical item | Pharmacy | Emergency | medical item collected at Pharmacy |
| 2026-12-02T18:20:23 | ROUTE_PLANNED | D3 | 1 | medical item | Pharmacy | Emergency | initial: 13.7 m to Emergency (astar, 3970 cells expanded) |
| 2026-12-02T18:20:26 | REPLANNED | D3 | 1 | medical item | Pharmacy | Emergency | a moving obstacle stays on the route: 13.0 m to Emergency (astar, 3520 cells expanded) |
| 2026-12-02T18:20:58 | COMPLETED | D3 | 1 | medical item | Pharmacy | Emergency | medical item delivered to Emergency |
