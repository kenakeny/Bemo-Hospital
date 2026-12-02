# BEMO Delivery History

Larger priority numbers are more urgent. This file is append-only.

| Time | Event | Task | Priority | Payload | Pickup | Destination | Detail |
|---|---|---|---:|---|---|---|---|
| 2026-12-02T15:18:58 | ACCEPTED | R1 | 1 | medical item | Pharmacy | Laboratory | priority 1, authorization 1 |
| 2026-12-02T15:18:58 | ACCEPTED | R2 | 1 | medical item | Reception | Ward | priority 1, authorization 1 |
| 2026-12-02T15:18:58 | STARTED | R1 | 1 | medical item | Pharmacy | Laboratory | pickup stage; target Pharmacy |
| 2026-12-02T15:18:58 | ROUTE_PLANNED | R1 | 1 | medical item | Pharmacy | Laboratory | initial: 4.3 m to Pharmacy (astar, 670 cells expanded) |
| 2026-12-02T15:19:03 | ACCESS_DENIED | X1 | 3 | medical item | — | Operating_Theatre | Operating_Theatre requires authorization 3; task has authorization 1 |
| 2026-12-02T15:19:08 | PICKED_UP | R1 | 1 | medical item | Pharmacy | Laboratory | medical item collected at Pharmacy |
| 2026-12-02T15:19:10 | ROUTE_PLANNED | R1 | 1 | medical item | Pharmacy | Laboratory | initial: 8.0 m to Laboratory (astar, 2638 cells expanded) |
| 2026-12-02T15:19:23 | ACCEPTED | U1 | 5 | medical item | Emergency | ICU | priority 5, authorization 2 |
| 2026-12-02T15:19:23 | PREEMPTED | R1 | 1 | medical item | Pharmacy | Laboratory | interrupted by U1 (priority 5) |
| 2026-12-02T15:19:23 | STARTED | U1 | 5 | medical item | Emergency | ICU | pickup stage; target Emergency |
| 2026-12-02T15:19:24 | ROUTE_PLANNED | U1 | 5 | medical item | Emergency | ICU | initial: 9.9 m to Emergency (astar, 7478 cells expanded) |
| 2026-12-02T15:19:49 | PICKED_UP | U1 | 5 | medical item | Emergency | ICU | medical item collected at Emergency |
| 2026-12-02T15:19:51 | ROUTE_PLANNED | U1 | 5 | medical item | Emergency | ICU | initial: 7.0 m to ICU (astar, 1599 cells expanded) |
| 2026-12-02T15:20:09 | COMPLETED | U1 | 5 | medical item | Emergency | ICU | medical item delivered to ICU |
| 2026-12-02T15:20:10 | STARTED | R2 | 1 | medical item | Reception | Ward | pickup stage; target Reception |
| 2026-12-02T15:20:10 | ROUTE_PLANNED | R2 | 1 | medical item | Reception | Ward | initial: 22.1 m to Reception (astar, 23495 cells expanded) |
| 2026-12-02T15:20:15 | REPLANNED | R2 | 1 | medical item | Reception | Ward | a moving obstacle stays on the route: 21.7 m to Reception (astar, 24201 cells expanded) |
| 2026-12-02T15:20:33 | REPLANNED | R2 | 1 | medical item | Reception | Ward | route blocked by a static obstacle: 14.9 m to Reception (astar, 13011 cells expanded) |
| 2026-12-02T15:20:54 | REPLANNED | R2 | 1 | medical item | Reception | Ward | route blocked by a static obstacle: 18.2 m to Reception (astar, 17822 cells expanded) |
| 2026-12-02T15:21:19 | REPLANNED | R2 | 1 | medical item | Reception | Ward | a moving obstacle stays on the route: 7.9 m to Reception (astar, 4160 cells expanded) |
| 2026-12-02T15:21:27 | REPLANNED | R2 | 1 | medical item | Reception | Ward | a moving obstacle stays on the route: 6.4 m to Reception (astar, 2580 cells expanded) |
| 2026-12-02T15:21:32 | REPLANNED | R2 | 1 | medical item | Reception | Ward | a moving obstacle stays on the route: 3.4 m to Reception (astar, 496 cells expanded) |
| 2026-12-02T15:21:42 | PICKED_UP | R2 | 1 | medical item | Reception | Ward | medical item collected at Reception |
| 2026-12-02T15:21:43 | ROUTE_PLANNED | R2 | 1 | medical item | Reception | Ward | initial: 10.2 m to Ward (astar, 3738 cells expanded) |
| 2026-12-02T15:21:50 | YIELD | R2 | 1 | medical item | Reception | Ward | something came within 0.64 m: stepping away |
| 2026-12-02T15:21:56 | YIELD | R2 | 1 | medical item | Reception | Ward | something came within 0.63 m: stepping away |
| 2026-12-02T15:22:14 | REPLANNED | R2 | 1 | medical item | Reception | Ward | route blocked by a static obstacle: 6.7 m to Ward (astar, 1597 cells expanded) |
| 2026-12-02T15:22:19 | STUCK | R2 | 1 | medical item | Reception | Ward | no progress for 8 s (rear blocked or unavailable): replanning in place |
| 2026-12-02T15:22:19 | REPLANNED | R2 | 1 | medical item | Reception | Ward | no progress for 8 s with rear blocked or unavailable: 6.7 m to Ward (astar, 1920 cells expanded) |
| 2026-12-02T15:22:25 | BLOCKED | R2 | 1 | medical item | Reception | Ward | obstacle in front for 6 s: backing up and replanning |
| 2026-12-02T15:22:26 | RECOVER_STOPPED | R2 | 1 | medical item | Reception | Ward | rear blocked or rear scan unavailable during recovery |
| 2026-12-02T15:22:26 | REPLANNED | R2 | 1 | medical item | Reception | Ward | rear blocked or rear scan unavailable during recovery: 6.8 m to Ward (astar, 2161 cells expanded) |
| 2026-12-02T15:22:27 | STUCK | R2 | 1 | medical item | Reception | Ward | no progress for 8 s (rear blocked or unavailable): replanning in place |
| 2026-12-02T15:22:27 | REPLANNED | R2 | 1 | medical item | Reception | Ward | no progress for 8 s with rear blocked or unavailable: 6.9 m to Ward (astar, 2508 cells expanded) |
| 2026-12-02T15:22:31 | REPLANNED | R2 | 1 | medical item | Reception | Ward | route blocked by a static obstacle: 5.9 m to Ward (astar, 780 cells expanded) |
| 2026-12-02T15:22:47 | COMPLETED | R2 | 1 | medical item | Reception | Ward | medical item delivered to Ward |
| 2026-12-02T15:22:48 | RESUMED | R1 | 1 | medical item | Pharmacy | Laboratory | delivery stage; target Laboratory |
| 2026-12-02T15:22:48 | ROUTE_PLANNED | R1 | 1 | medical item | Pharmacy | Laboratory | initial: 10.6 m to Laboratory (astar, 2874 cells expanded) |
| 2026-12-02T15:23:17 | COMPLETED | R1 | 1 | medical item | Pharmacy | Laboratory | medical item delivered to Laboratory |
