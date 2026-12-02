# BEMO Delivery History

Larger priority numbers are more urgent. This file is append-only.

| Time | Event | Task | Priority | Payload | Pickup | Destination | Detail |
|---|---|---|---:|---|---|---|---|
| 2026-12-02T17:43:57 | ACCEPTED | R1 | 1 | medical item | Pharmacy | Laboratory | priority 1, authorization 1 |
| 2026-12-02T17:43:57 | ACCEPTED | R2 | 1 | medical item | Reception | Ward | priority 1, authorization 1 |
| 2026-12-02T17:43:57 | ACCEPTED | R3 | 1 | medical item | Laboratory | Reception | priority 1, authorization 1 |
| 2026-12-02T17:43:57 | STARTED | R1 | 1 | medical item | Pharmacy | Laboratory | pickup stage; target Pharmacy |
| 2026-12-02T17:43:57 | ROUTE_PLANNED | R1 | 1 | medical item | Pharmacy | Laboratory | initial: 4.3 m to Pharmacy (astar, 670 cells expanded) |
| 2026-12-02T17:44:10 | PICKED_UP | R1 | 1 | medical item | Pharmacy | Laboratory | medical item collected at Pharmacy |
| 2026-12-02T17:44:12 | ROUTE_PLANNED | R1 | 1 | medical item | Pharmacy | Laboratory | initial: 8.0 m to Laboratory (astar, 2672 cells expanded) |
| 2026-12-02T17:44:17 | ACCEPTED | U1 | 5 | medical item | Emergency | ICU | priority 5, authorization 2 |
| 2026-12-02T17:44:17 | PREEMPTED | R1 | 1 | medical item | Pharmacy | Laboratory | interrupted by U1 (priority 5) |
| 2026-12-02T17:44:17 | STARTED | U1 | 5 | medical item | Emergency | ICU | pickup stage; target Emergency |
| 2026-12-02T17:44:17 | ROUTE_PLANNED | U1 | 5 | medical item | Emergency | ICU | initial: 12.8 m to Emergency (astar, 10711 cells expanded) |
| 2026-12-02T17:44:52 | PICKED_UP | U1 | 5 | medical item | Emergency | ICU | medical item collected at Emergency |
| 2026-12-02T17:44:54 | ROUTE_PLANNED | U1 | 5 | medical item | Emergency | ICU | initial: 7.1 m to ICU (astar, 1662 cells expanded) |
| 2026-12-02T17:45:12 | COMPLETED | U1 | 5 | medical item | Emergency | ICU | medical item delivered to ICU |
| 2026-12-02T17:45:13 | RESUMED | R1 | 1 | medical item | Pharmacy | Laboratory | delivery stage; target Laboratory |
| 2026-12-02T17:45:13 | ROUTE_PLANNED | R1 | 1 | medical item | Pharmacy | Laboratory | initial: 14.5 m to Laboratory (astar, 8940 cells expanded) |
| 2026-12-02T17:45:16 | REPLANNED | R1 | 1 | medical item | Pharmacy | Laboratory | route blocked by a static obstacle: 14.5 m to Laboratory (astar, 8513 cells expanded) |
| 2026-12-02T17:45:35 | REPLANNED | R1 | 1 | medical item | Pharmacy | Laboratory | a moving obstacle stays on the route: 8.8 m to Laboratory (astar, 3999 cells expanded) |
| 2026-12-02T17:45:39 | REPLANNED | R1 | 1 | medical item | Pharmacy | Laboratory | a moving obstacle stays on the route: 7.5 m to Laboratory (astar, 4303 cells expanded) |
| 2026-12-02T17:45:57 | COMPLETED | R1 | 1 | medical item | Pharmacy | Laboratory | medical item delivered to Laboratory |
| 2026-12-02T17:45:58 | STARTED | R2 | 1 | medical item | Reception | Ward | pickup stage; target Reception |
| 2026-12-02T17:45:58 | ROUTE_PLANNED | R2 | 1 | medical item | Reception | Ward | initial: 8.3 m to Reception (astar, 4662 cells expanded) |
| 2026-12-02T17:46:04 | REPLANNED | R2 | 1 | medical item | Reception | Ward | route blocked by a static obstacle: 18.0 m to Reception (astar, 16228 cells expanded) |
| 2026-12-02T17:46:15 | REPLANNED | R2 | 1 | medical item | Reception | Ward | a moving obstacle stays on the route: 16.6 m to Reception (astar, 13456 cells expanded) |
| 2026-12-02T17:46:46 | REPLANNED | R2 | 1 | medical item | Reception | Ward | route blocked by a static obstacle: 6.7 m to Reception (astar, 4163 cells expanded) |
| 2026-12-02T17:46:57 | REPLANNED | R2 | 1 | medical item | Reception | Ward | a moving obstacle stays on the route: 4.7 m to Reception (astar, 809 cells expanded) |
| 2026-12-02T17:47:02 | YIELD | R2 | 1 | medical item | Reception | Ward | something came within 0.64 m: stepping away |
| 2026-12-02T17:47:07 | YIELD | R2 | 1 | medical item | Reception | Ward | something came within 0.60 m: stepping away |
| 2026-12-02T17:47:10 | REPLANNED | R2 | 1 | medical item | Reception | Ward | a moving obstacle stays on the route: 4.5 m to Reception (astar, 457 cells expanded) |
| 2026-12-02T17:47:20 | YIELD | R2 | 1 | medical item | Reception | Ward | something came within 0.63 m: stepping away |
| 2026-12-02T17:47:28 | BLOCKED | R2 | 1 | medical item | Reception | Ward | obstacle in front for 6 s (rear blocked or unavailable): replanning in place |
| 2026-12-02T17:47:28 | REPLANNED | R2 | 1 | medical item | Reception | Ward | blocked ahead with rear blocked or unavailable: 1.7 m to Reception (astar, 149 cells expanded) |
| 2026-12-02T17:47:33 | BLOCKED | R2 | 1 | medical item | Reception | Ward | obstacle in front for 6 s: backing up and replanning |
| 2026-12-02T17:47:35 | REPLANNED | R2 | 1 | medical item | Reception | Ward | recovered from a blocked stop: 1.6 m to Reception (astar, 93 cells expanded) |
| 2026-12-02T17:47:35 | STUCK | R2 | 1 | medical item | Reception | Ward | no progress for 8 s: backing up and replanning |
| 2026-12-02T17:47:38 | REPLANNED | R2 | 1 | medical item | Reception | Ward | recovered from a blocked stop: 1.7 m to Reception (astar, 66 cells expanded) |
| 2026-12-02T17:47:45 | PICKED_UP | R2 | 1 | medical item | Reception | Ward | medical item collected at Reception |
| 2026-12-02T17:47:47 | ROUTE_PLANNED | R2 | 1 | medical item | Reception | Ward | initial: 10.4 m to Ward (astar, 3710 cells expanded) |
| 2026-12-02T17:47:55 | YIELD | R2 | 1 | medical item | Reception | Ward | something came within 0.56 m: stepping away |
| 2026-12-02T17:47:58 | YIELD | R2 | 1 | medical item | Reception | Ward | something came within 0.52 m: stepping away |
| 2026-12-02T17:47:59 | REPLANNED | R2 | 1 | medical item | Reception | Ward | route blocked by a static obstacle: 8.6 m to Ward (astar, 4218 cells expanded) |
| 2026-12-02T17:48:09 | YIELD | R2 | 1 | medical item | Reception | Ward | something came within 0.59 m: stepping away |
| 2026-12-02T17:48:15 | BLOCKED | R2 | 1 | medical item | Reception | Ward | obstacle in front for 6 s: backing up and replanning |
| 2026-12-02T17:48:18 | REPLANNED | R2 | 1 | medical item | Reception | Ward | recovered from a blocked stop: 5.1 m to Ward (astar, 813 cells expanded) |
| 2026-12-02T17:48:18 | STUCK | R2 | 1 | medical item | Reception | Ward | no progress for 8 s: backing up and replanning |
| 2026-12-02T17:48:20 | REPLANNED | R2 | 1 | medical item | Reception | Ward | recovered from a blocked stop: 5.3 m to Ward (astar, 1378 cells expanded) |
| 2026-12-02T17:48:24 | YIELD | R2 | 1 | medical item | Reception | Ward | something came within 0.63 m: stepping away |
| 2026-12-02T17:48:43 | COMPLETED | R2 | 1 | medical item | Reception | Ward | medical item delivered to Ward |
| 2026-12-02T17:48:44 | STARTED | R3 | 1 | medical item | Laboratory | Reception | pickup stage; target Laboratory |
| 2026-12-02T17:48:44 | ROUTE_PLANNED | R3 | 1 | medical item | Laboratory | Reception | initial: 10.9 m to Laboratory (astar, 2888 cells expanded) |
| 2026-12-02T17:49:20 | PICKED_UP | R3 | 1 | medical item | Laboratory | Reception | medical item collected at Laboratory |
| 2026-12-02T17:49:23 | ROUTE_PLANNED | R3 | 1 | medical item | Laboratory | Reception | initial: 19.0 m to Reception (astar, 21349 cells expanded) |
| 2026-12-02T17:49:27 | REPLANNED | R3 | 1 | medical item | Laboratory | Reception | a moving obstacle stays on the route: 7.7 m to Reception (astar, 2981 cells expanded) |
| 2026-12-02T17:49:30 | REPLANNED | R3 | 1 | medical item | Laboratory | Reception | route blocked by a static obstacle: 7.1 m to Reception (astar, 3287 cells expanded) |
| 2026-12-02T17:49:31 | REPLANNED | R3 | 1 | medical item | Laboratory | Reception | route blocked by a static obstacle: 17.3 m to Reception (astar, 15058 cells expanded) |
| 2026-12-02T17:49:35 | REPLANNED | R3 | 1 | medical item | Laboratory | Reception | a moving obstacle stays on the route: 16.4 m to Reception (astar, 14768 cells expanded) |
| 2026-12-02T17:49:39 | REPLANNED | R3 | 1 | medical item | Laboratory | Reception | a moving obstacle stays on the route: 15.5 m to Reception (astar, 12483 cells expanded) |
| 2026-12-02T17:50:04 | REPLANNED | R3 | 1 | medical item | Laboratory | Reception | route blocked by a static obstacle: 6.5 m to Reception (astar, 3928 cells expanded) |
| 2026-12-02T17:50:08 | REPLANNED | R3 | 1 | medical item | Laboratory | Reception | a moving obstacle stays on the route: 5.5 m to Reception (astar, 1290 cells expanded) |
| 2026-12-02T17:50:17 | YIELD | R3 | 1 | medical item | Laboratory | Reception | something came within 0.62 m: stepping away |
| 2026-12-02T17:50:22 | YIELD | R3 | 1 | medical item | Laboratory | Reception | something came within 0.63 m: stepping away |
| 2026-12-02T17:50:24 | REPLANNED | R3 | 1 | medical item | Laboratory | Reception | a moving obstacle stays on the route: 2.1 m to Reception (astar, 205 cells expanded) |
| 2026-12-02T17:50:32 | COMPLETED | R3 | 1 | medical item | Laboratory | Reception | medical item delivered to Reception |
