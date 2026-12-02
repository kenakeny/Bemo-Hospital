# BEMO Delivery History

Larger priority numbers are more urgent. This file is append-only.

| Time | Event | Task | Priority | Payload | Pickup | Destination | Detail |
|---|---|---|---:|---|---|---|---|
| 2026-12-02T18:21:47 | ACCEPTED | R1 | 1 | medical item | Pharmacy | Laboratory | priority 1, authorization 1 |
| 2026-12-02T18:21:47 | ACCEPTED | R2 | 1 | medical item | Reception | Ward | priority 1, authorization 1 |
| 2026-12-02T18:21:47 | ACCEPTED | R3 | 1 | medical item | Laboratory | Reception | priority 1, authorization 1 |
| 2026-12-02T18:21:47 | STARTED | R1 | 1 | medical item | Pharmacy | Laboratory | pickup stage; target Pharmacy |
| 2026-12-02T18:21:47 | ROUTE_PLANNED | R1 | 1 | medical item | Pharmacy | Laboratory | initial: 4.3 m to Pharmacy (astar, 670 cells expanded) |
| 2026-12-02T18:21:58 | PICKED_UP | R1 | 1 | medical item | Pharmacy | Laboratory | medical item collected at Pharmacy |
| 2026-12-02T18:22:00 | ROUTE_PLANNED | R1 | 1 | medical item | Pharmacy | Laboratory | initial: 8.0 m to Laboratory (astar, 2666 cells expanded) |
| 2026-12-02T18:22:07 | ACCEPTED | U1 | 5 | medical item | Emergency | ICU | priority 5, authorization 2 |
| 2026-12-02T18:22:07 | PREEMPTED | R1 | 1 | medical item | Pharmacy | Laboratory | interrupted by U1 (priority 5) |
| 2026-12-02T18:22:07 | STARTED | U1 | 5 | medical item | Emergency | ICU | pickup stage; target Emergency |
| 2026-12-02T18:22:08 | ROUTE_PLANNED | U1 | 5 | medical item | Emergency | ICU | initial: 12.0 m to Emergency (astar, 10263 cells expanded) |
| 2026-12-02T18:22:38 | PICKED_UP | U1 | 5 | medical item | Emergency | ICU | medical item collected at Emergency |
| 2026-12-02T18:22:40 | ROUTE_PLANNED | U1 | 5 | medical item | Emergency | ICU | initial: 8.1 m to ICU (astar, 2757 cells expanded) |
| 2026-12-02T18:22:44 | REPLANNED | U1 | 5 | medical item | Emergency | ICU | a moving obstacle stays on the route: 6.0 m to ICU (astar, 1218 cells expanded) |
| 2026-12-02T18:23:00 | COMPLETED | U1 | 5 | medical item | Emergency | ICU | medical item delivered to ICU |
| 2026-12-02T18:23:02 | RESUMED | R1 | 1 | medical item | Pharmacy | Laboratory | delivery stage; target Laboratory |
| 2026-12-02T18:23:02 | ROUTE_PLANNED | R1 | 1 | medical item | Pharmacy | Laboratory | initial: 14.8 m to Laboratory (astar, 8094 cells expanded) |
| 2026-12-02T18:23:09 | REPLANNED | R1 | 1 | medical item | Pharmacy | Laboratory | a moving obstacle stays on the route: 14.0 m to Laboratory (astar, 11808 cells expanded) |
| 2026-12-02T18:23:23 | STUCK | R1 | 1 | medical item | Pharmacy | Laboratory | no progress for 8 s: backing up and replanning |
| 2026-12-02T18:23:26 | REPLANNED | R1 | 1 | medical item | Pharmacy | Laboratory | recovered from a blocked stop: 12.3 m to Laboratory (astar, 6471 cells expanded) |
| 2026-12-02T18:23:30 | REPLANNED | R1 | 1 | medical item | Pharmacy | Laboratory | a moving obstacle stays on the route: 10.7 m to Laboratory (astar, 5331 cells expanded) |
| 2026-12-02T18:23:34 | REPLANNED | R1 | 1 | medical item | Pharmacy | Laboratory | route blocked by a static obstacle: 8.3 m to Laboratory (astar, 2609 cells expanded) |
| 2026-12-02T18:23:36 | REPLANNED | R1 | 1 | medical item | Pharmacy | Laboratory | route blocked by a static obstacle: 7.3 m to Laboratory (astar, 3988 cells expanded) |
| 2026-12-02T18:23:54 | COMPLETED | R1 | 1 | medical item | Pharmacy | Laboratory | medical item delivered to Laboratory |
| 2026-12-02T18:23:55 | STARTED | R2 | 1 | medical item | Reception | Ward | pickup stage; target Reception |
| 2026-12-02T18:23:55 | ROUTE_PLANNED | R2 | 1 | medical item | Reception | Ward | initial: 7.9 m to Reception (astar, 3346 cells expanded) |
| 2026-12-02T18:23:59 | REPLANNED | R2 | 1 | medical item | Reception | Ward | a moving obstacle stays on the route: 7.1 m to Reception (astar, 2408 cells expanded) |
| 2026-12-02T18:24:02 | REPLANNED | R2 | 1 | medical item | Reception | Ward | route blocked by a static obstacle: 17.2 m to Reception (astar, 15780 cells expanded) |
| 2026-12-02T18:24:10 | REPLANNED | R2 | 1 | medical item | Reception | Ward | a moving obstacle stays on the route: 17.3 m to Reception (astar, 12420 cells expanded) |
| 2026-12-02T18:24:15 | REPLANNED | R2 | 1 | medical item | Reception | Ward | a moving obstacle stays on the route: 15.2 m to Reception (astar, 10074 cells expanded) |
| 2026-12-02T18:24:19 | REPLANNED | R2 | 1 | medical item | Reception | Ward | a moving obstacle stays on the route: 15.6 m to Reception (astar, 11620 cells expanded) |
| 2026-12-02T18:24:38 | REPLANNED | R2 | 1 | medical item | Reception | Ward | a moving obstacle stays on the route: 10.9 m to Reception (astar, 7185 cells expanded) |
| 2026-12-02T18:24:41 | REPLANNED | R2 | 1 | medical item | Reception | Ward | route blocked by a static obstacle: 7.5 m to Reception (astar, 2419 cells expanded) |
| 2026-12-02T18:24:45 | REPLANNED | R2 | 1 | medical item | Reception | Ward | a moving obstacle stays on the route: 7.4 m to Reception (astar, 5261 cells expanded) |
| 2026-12-02T18:24:53 | YIELD | R2 | 1 | medical item | Reception | Ward | something came within 0.60 m: stepping away |
| 2026-12-02T18:24:58 | REPLANNED | R2 | 1 | medical item | Reception | Ward | a moving obstacle stays on the route: 4.1 m to Reception (astar, 1235 cells expanded) |
| 2026-12-02T18:25:08 | PICKED_UP | R2 | 1 | medical item | Reception | Ward | medical item collected at Reception |
| 2026-12-02T18:25:10 | ROUTE_PLANNED | R2 | 1 | medical item | Reception | Ward | initial: 9.6 m to Ward (astar, 2853 cells expanded) |
| 2026-12-02T18:25:12 | REPLANNED | R2 | 1 | medical item | Reception | Ward | a moving obstacle stays on the route: 10.0 m to Ward (astar, 2762 cells expanded) |
| 2026-12-02T18:25:19 | YIELD | R2 | 1 | medical item | Reception | Ward | something came within 0.61 m: stepping away |
| 2026-12-02T18:25:25 | REPLANNED | R2 | 1 | medical item | Reception | Ward | a moving obstacle stays on the route: 5.2 m to Ward (astar, 800 cells expanded) |
| 2026-12-02T18:25:39 | COMPLETED | R2 | 1 | medical item | Reception | Ward | medical item delivered to Ward |
| 2026-12-02T18:25:40 | STARTED | R3 | 1 | medical item | Laboratory | Reception | pickup stage; target Laboratory |
| 2026-12-02T18:25:40 | ROUTE_PLANNED | R3 | 1 | medical item | Laboratory | Reception | initial: 12.4 m to Laboratory (astar, 12491 cells expanded) |
| 2026-12-02T18:25:41 | REPLANNED | R3 | 1 | medical item | Laboratory | Reception | a moving obstacle stays on the route: 12.0 m to Laboratory (astar, 11641 cells expanded) |
| 2026-12-02T18:25:45 | REPLANNED | R3 | 1 | medical item | Laboratory | Reception | a moving obstacle stays on the route: 10.5 m to Laboratory (astar, 1717 cells expanded) |
| 2026-12-02T18:25:55 | REPLANNED | R3 | 1 | medical item | Laboratory | Reception | a moving obstacle stays on the route: 8.2 m to Laboratory (astar, 1599 cells expanded) |
| 2026-12-02T18:26:10 | REPLANNED | R3 | 1 | medical item | Laboratory | Reception | a moving obstacle stays on the route: 4.0 m to Laboratory (astar, 1624 cells expanded) |
| 2026-12-02T18:26:17 | PICKED_UP | R3 | 1 | medical item | Laboratory | Reception | medical item collected at Laboratory |
| 2026-12-02T18:26:20 | ROUTE_PLANNED | R3 | 1 | medical item | Laboratory | Reception | initial: 7.9 m to Reception (astar, 3527 cells expanded) |
| 2026-12-02T18:26:26 | REPLANNED | R3 | 1 | medical item | Laboratory | Reception | a moving obstacle stays on the route: 6.7 m to Reception (astar, 2113 cells expanded) |
| 2026-12-02T18:26:31 | REPLANNED | R3 | 1 | medical item | Laboratory | Reception | a moving obstacle stays on the route: 5.5 m to Reception (astar, 1411 cells expanded) |
| 2026-12-02T18:26:33 | REPLANNED | R3 | 1 | medical item | Laboratory | Reception | route blocked by a static obstacle: 16.0 m to Reception (astar, 11391 cells expanded) |
| 2026-12-02T18:26:37 | REPLANNED | R3 | 1 | medical item | Laboratory | Reception | a moving obstacle stays on the route: 16.5 m to Reception (astar, 12582 cells expanded) |
| 2026-12-02T18:27:04 | REPLANNED | R3 | 1 | medical item | Laboratory | Reception | a moving obstacle stays on the route: 6.7 m to Reception (astar, 3917 cells expanded) |
| 2026-12-02T18:27:10 | REPLANNED | R3 | 1 | medical item | Laboratory | Reception | a moving obstacle stays on the route: 4.9 m to Reception (astar, 1201 cells expanded) |
| 2026-12-02T18:27:22 | COMPLETED | R3 | 1 | medical item | Laboratory | Reception | medical item delivered to Reception |
