# BEMO Delivery History

Larger priority numbers are more urgent. This file is append-only.

| Time | Event | Task | Priority | Payload | Pickup | Destination | Detail |
|---|---|---|---:|---|---|---|---|
| 2026-12-02T15:13:05 | ACCEPTED | R1 | 1 | medical item | Pharmacy | Laboratory | priority 1, authorization 1 |
| 2026-12-02T15:13:05 | ACCEPTED | R2 | 1 | medical item | Reception | Ward | priority 1, authorization 1 |
| 2026-12-02T15:13:05 | STARTED | R1 | 1 | medical item | Pharmacy | Laboratory | pickup stage; target Pharmacy |
| 2026-12-02T15:13:05 | ROUTE_PLANNED | R1 | 1 | medical item | Pharmacy | Laboratory | initial: 4.3 m to Pharmacy (astar, 670 cells expanded) |
| 2026-12-02T15:13:10 | ACCESS_DENIED | X1 | 3 | medical item | — | Operating_Theatre | Operating_Theatre requires authorization 3; task has authorization 1 |
| 2026-12-02T15:13:18 | PICKED_UP | R1 | 1 | medical item | Pharmacy | Laboratory | medical item collected at Pharmacy |
| 2026-12-02T15:13:20 | ROUTE_PLANNED | R1 | 1 | medical item | Pharmacy | Laboratory | initial: 8.0 m to Laboratory (astar, 2672 cells expanded) |
| 2026-12-02T15:13:29 | ACCEPTED | U1 | 5 | medical item | Emergency | ICU | priority 5, authorization 2 |
| 2026-12-02T15:13:29 | PREEMPTED | R1 | 1 | medical item | Pharmacy | Laboratory | interrupted by U1 (priority 5) |
| 2026-12-02T15:13:29 | STARTED | U1 | 5 | medical item | Emergency | ICU | pickup stage; target Emergency |
| 2026-12-02T15:13:29 | ROUTE_PLANNED | U1 | 5 | medical item | Emergency | ICU | initial: 11.2 m to Emergency (astar, 3869 cells expanded) |
| 2026-12-02T15:13:59 | PICKED_UP | U1 | 5 | medical item | Emergency | ICU | medical item collected at Emergency |
| 2026-12-02T15:14:01 | ROUTE_PLANNED | U1 | 5 | medical item | Emergency | ICU | initial: 7.1 m to ICU (astar, 1702 cells expanded) |
| 2026-12-02T15:14:04 | REPLANNED | U1 | 5 | medical item | Emergency | ICU | a moving obstacle stays on the route: 7.6 m to ICU (astar, 2756 cells expanded) |
| 2026-12-02T15:14:26 | COMPLETED | U1 | 5 | medical item | Emergency | ICU | medical item delivered to ICU |
| 2026-12-02T15:14:27 | STARTED | R2 | 1 | medical item | Reception | Ward | pickup stage; target Reception |
| 2026-12-02T15:14:27 | ROUTE_PLANNED | R2 | 1 | medical item | Reception | Ward | initial: 34.0 m to Reception (astar, 35133 cells expanded) |
| 2026-12-02T15:14:50 | REPLANNED | R2 | 1 | medical item | Reception | Ward | route blocked by a static obstacle: 15.7 m to Reception (astar, 11496 cells expanded) |
| 2026-12-02T15:15:15 | REPLANNED | R2 | 1 | medical item | Reception | Ward | route blocked by a static obstacle: 18.2 m to Reception (astar, 18197 cells expanded) |
| 2026-12-02T15:15:25 | REPLANNED | R2 | 1 | medical item | Reception | Ward | a moving obstacle stays on the route: 16.5 m to Reception (astar, 13846 cells expanded) |
| 2026-12-02T15:15:54 | REPLANNED | R2 | 1 | medical item | Reception | Ward | route blocked by a static obstacle: 6.7 m to Reception (astar, 2547 cells expanded) |
| 2026-12-02T15:15:58 | REPLANNED | R2 | 1 | medical item | Reception | Ward | a moving obstacle stays on the route: 6.1 m to Reception (astar, 3711 cells expanded) |
| 2026-12-02T15:16:09 | YIELD | R2 | 1 | medical item | Reception | Ward | something came within 0.62 m: stepping away |
| 2026-12-02T15:16:24 | PICKED_UP | R2 | 1 | medical item | Reception | Ward | medical item collected at Reception |
| 2026-12-02T15:16:26 | ROUTE_PLANNED | R2 | 1 | medical item | Reception | Ward | initial: 9.2 m to Ward (astar, 3161 cells expanded) |
| 2026-12-02T15:16:35 | YIELD | R2 | 1 | medical item | Reception | Ward | something came within 0.63 m: stepping away |
| 2026-12-02T15:16:40 | YIELD | R2 | 1 | medical item | Reception | Ward | something came within 0.31 m: no room to step away, holding still |
| 2026-12-02T15:17:08 | COMPLETED | R2 | 1 | medical item | Reception | Ward | medical item delivered to Ward |
| 2026-12-02T15:17:09 | RESUMED | R1 | 1 | medical item | Pharmacy | Laboratory | delivery stage; target Laboratory |
| 2026-12-02T15:17:09 | ROUTE_PLANNED | R1 | 1 | medical item | Pharmacy | Laboratory | initial: 12.4 m to Laboratory (astar, 12803 cells expanded) |
| 2026-12-02T15:17:29 | REPLANNED | R1 | 1 | medical item | Pharmacy | Laboratory | a moving obstacle stays on the route: 8.0 m to Laboratory (astar, 3992 cells expanded) |
| 2026-12-02T15:17:33 | REPLANNED | R1 | 1 | medical item | Pharmacy | Laboratory | a moving obstacle stays on the route: 7.1 m to Laboratory (astar, 1556 cells expanded) |
| 2026-12-02T15:17:33 | YIELD | R1 | 1 | medical item | Pharmacy | Laboratory | something came within 0.62 m: stepping away |
| 2026-12-02T15:17:44 | REPLANNED | R1 | 1 | medical item | Pharmacy | Laboratory | a moving obstacle stays on the route: 6.7 m to Laboratory (astar, 2791 cells expanded) |
| 2026-12-02T15:17:48 | REPLANNED | R1 | 1 | medical item | Pharmacy | Laboratory | a moving obstacle stays on the route: 5.0 m to Laboratory (astar, 1578 cells expanded) |
| 2026-12-02T15:18:03 | COMPLETED | R1 | 1 | medical item | Pharmacy | Laboratory | medical item delivered to Laboratory |
