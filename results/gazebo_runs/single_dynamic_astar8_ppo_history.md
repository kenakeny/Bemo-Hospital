# BEMO Delivery History

Larger priority numbers are more urgent. This file is append-only.

| Time | Event | Task | Priority | Payload | Pickup | Destination | Detail |
|---|---|---|---:|---|---|---|---|
| 2026-12-02T20:18:22 | ACCEPTED | D1 | 2 | medical item | Pharmacy | Ward | priority 2, authorization 1 |
| 2026-12-02T20:18:22 | ACCEPTED | D2 | 1 | medical item | Laboratory | Reception | priority 1, authorization 1 |
| 2026-12-02T20:18:22 | ACCEPTED | D3 | 1 | medical item | Pharmacy | Emergency | priority 1, authorization 1 |
| 2026-12-02T20:18:22 | STARTED | D1 | 2 | medical item | Pharmacy | Ward | pickup stage; target Pharmacy |
| 2026-12-02T20:18:22 | ROUTE_PLANNED | D1 | 2 | medical item | Pharmacy | Ward | initial: 3.6 m to Pharmacy (astar8, 430 cells expanded) |
| 2026-12-02T20:18:32 | PICKED_UP | D1 | 2 | medical item | Pharmacy | Ward | medical item collected at Pharmacy |
| 2026-12-02T20:18:34 | ROUTE_PLANNED | D1 | 2 | medical item | Pharmacy | Ward | initial: 5.9 m to Ward (astar8, 1408 cells expanded) |
| 2026-12-02T20:18:54 | COMPLETED | D1 | 2 | medical item | Pharmacy | Ward | medical item delivered to Ward |
| 2026-12-02T20:18:55 | STARTED | D2 | 1 | medical item | Laboratory | Reception | pickup stage; target Laboratory |
| 2026-12-02T20:18:56 | ROUTE_PLANNED | D2 | 1 | medical item | Laboratory | Reception | initial: 9.3 m to Laboratory (astar8, 4734 cells expanded) |
| 2026-12-02T20:18:58 | REPLANNED | D2 | 1 | medical item | Laboratory | Reception | a moving obstacle stays on the route: 9.6 m to Laboratory (astar8, 4907 cells expanded) |
| 2026-12-02T20:19:24 | PICKED_UP | D2 | 1 | medical item | Laboratory | Reception | medical item collected at Laboratory |
| 2026-12-02T20:19:27 | ROUTE_PLANNED | D2 | 1 | medical item | Laboratory | Reception | initial: 6.7 m to Reception (astar8, 5197 cells expanded) |
| 2026-12-02T20:19:29 | REPLANNED | D2 | 1 | medical item | Laboratory | Reception | a moving obstacle stays on the route: 6.9 m to Reception (astar8, 3672 cells expanded) |
| 2026-12-02T20:19:33 | REPLANNED | D2 | 1 | medical item | Laboratory | Reception | a moving obstacle stays on the route: 5.6 m to Reception (astar8, 2514 cells expanded) |
| 2026-12-02T20:19:37 | REPLANNED | D2 | 1 | medical item | Laboratory | Reception | a moving obstacle stays on the route: 4.2 m to Reception (astar8, 2202 cells expanded) |
| 2026-12-02T20:19:48 | STUCK | D2 | 1 | medical item | Laboratory | Reception | no progress for 8 s: backing up and replanning |
| 2026-12-02T20:19:51 | REPLANNED | D2 | 1 | medical item | Laboratory | Reception | recovered from a blocked stop: 2.7 m to Reception (astar8, 305 cells expanded) |
| 2026-12-02T20:19:59 | COMPLETED | D2 | 1 | medical item | Laboratory | Reception | medical item delivered to Reception |
| 2026-12-02T20:20:00 | STARTED | D3 | 1 | medical item | Pharmacy | Emergency | pickup stage; target Pharmacy |
| 2026-12-02T20:20:00 | ROUTE_PLANNED | D3 | 1 | medical item | Pharmacy | Emergency | initial: 13.3 m to Pharmacy (astar8, 8587 cells expanded) |
| 2026-12-02T20:20:42 | PICKED_UP | D3 | 1 | medical item | Pharmacy | Emergency | medical item collected at Pharmacy |
| 2026-12-02T20:20:45 | ROUTE_PLANNED | D3 | 1 | medical item | Pharmacy | Emergency | initial: 13.0 m to Emergency (astar8, 4805 cells expanded) |
| 2026-12-02T20:21:33 | COMPLETED | D3 | 1 | medical item | Pharmacy | Emergency | medical item delivered to Emergency |
