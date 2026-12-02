# BEMO Delivery History

Larger priority numbers are more urgent. This file is append-only.

| Time | Event | Task | Priority | Payload | Pickup | Destination | Detail |
|---|---|---|---:|---|---|---|---|
| 2026-12-02T15:24:07 | ACCEPTED | R1 | 1 | medical item | Pharmacy | Laboratory | priority 1, authorization 1 |
| 2026-12-02T15:24:07 | ACCEPTED | R2 | 1 | medical item | Reception | Ward | priority 1, authorization 1 |
| 2026-12-02T15:24:07 | STARTED | R1 | 1 | medical item | Pharmacy | Laboratory | pickup stage; target Pharmacy |
| 2026-12-02T15:24:08 | ROUTE_PLANNED | R1 | 1 | medical item | Pharmacy | Laboratory | initial: 4.3 m to Pharmacy (astar, 670 cells expanded) |
| 2026-12-02T15:24:12 | REPLANNED | R1 | 1 | medical item | Pharmacy | Laboratory | a moving obstacle stays on the route: 3.6 m to Pharmacy (astar, 910 cells expanded) |
| 2026-12-02T15:24:12 | ACCESS_DENIED | X1 | 3 | medical item | — | Operating_Theatre | Operating_Theatre requires authorization 3; task has authorization 1 |
| 2026-12-02T15:24:21 | PICKED_UP | R1 | 1 | medical item | Pharmacy | Laboratory | medical item collected at Pharmacy |
| 2026-12-02T15:24:25 | ROUTE_PLANNED | R1 | 1 | medical item | Pharmacy | Laboratory | initial: 7.9 m to Laboratory (astar, 2650 cells expanded) |
| 2026-12-02T15:24:29 | REPLANNED | R1 | 1 | medical item | Pharmacy | Laboratory | route blocked by a static obstacle: 8.2 m to Laboratory (astar, 3108 cells expanded) |
| 2026-12-02T15:24:33 | ACCEPTED | U1 | 5 | medical item | Emergency | ICU | priority 5, authorization 2 |
| 2026-12-02T15:24:33 | PREEMPTED | R1 | 1 | medical item | Pharmacy | Laboratory | interrupted by U1 (priority 5) |
| 2026-12-02T15:24:33 | STARTED | U1 | 5 | medical item | Emergency | ICU | pickup stage; target Emergency |
| 2026-12-02T15:24:33 | ROUTE_PLANNED | U1 | 5 | medical item | Emergency | ICU | initial: 12.0 m to Emergency (astar, 9015 cells expanded) |
| 2026-12-02T15:24:52 | REPLANNED | U1 | 5 | medical item | Emergency | ICU | a moving obstacle stays on the route: 6.3 m to Emergency (astar, 2263 cells expanded) |
| 2026-12-02T15:25:07 | PICKED_UP | U1 | 5 | medical item | Emergency | ICU | medical item collected at Emergency |
| 2026-12-02T15:25:09 | ROUTE_PLANNED | U1 | 5 | medical item | Emergency | ICU | initial: 7.1 m to ICU (astar, 1684 cells expanded) |
| 2026-12-02T15:25:29 | COMPLETED | U1 | 5 | medical item | Emergency | ICU | medical item delivered to ICU |
| 2026-12-02T15:25:30 | STARTED | R2 | 1 | medical item | Reception | Ward | pickup stage; target Reception |
| 2026-12-02T15:25:31 | ROUTE_PLANNED | R2 | 1 | medical item | Reception | Ward | initial: 32.9 m to Reception (astar, 36307 cells expanded) |
| 2026-12-02T15:25:36 | REPLANNED | R2 | 1 | medical item | Reception | Ward | a moving obstacle stays on the route: 34.3 m to Reception (astar, 33417 cells expanded) |
| 2026-12-02T15:25:54 | BLOCKED | R2 | 1 | medical item | Reception | Ward | obstacle in front for 6 s: backing up and replanning |
| 2026-12-02T15:25:57 | REPLANNED | R2 | 1 | medical item | Reception | Ward | recovered from a blocked stop: 18.4 m to Reception (astar, 15087 cells expanded) |
| 2026-12-02T15:25:57 | STUCK | R2 | 1 | medical item | Reception | Ward | no progress for 8 s: backing up and replanning |
| 2026-12-02T15:26:00 | REPLANNED | R2 | 1 | medical item | Reception | Ward | recovered from a blocked stop: 18.8 m to Reception (astar, 22119 cells expanded) |
| 2026-12-02T15:26:05 | REPLANNED | R2 | 1 | medical item | Reception | Ward | a moving obstacle stays on the route: 17.5 m to Reception (astar, 15159 cells expanded) |
| 2026-12-02T15:26:07 | REPLANNED | R2 | 1 | medical item | Reception | Ward | route blocked by a static obstacle: 18.8 m to Reception (astar, 16078 cells expanded) |
| 2026-12-02T15:26:11 | REPLANNED | R2 | 1 | medical item | Reception | Ward | route blocked by a static obstacle: 15.2 m to Reception (astar, 12994 cells expanded) |
| 2026-12-02T15:26:28 | REPLANNED | R2 | 1 | medical item | Reception | Ward | a moving obstacle stays on the route: 9.6 m to Reception (astar, 7893 cells expanded) |
| 2026-12-02T15:26:34 | REPLANNED | R2 | 1 | medical item | Reception | Ward | route blocked by a static obstacle: 18.4 m to Reception (astar, 17787 cells expanded) |
| 2026-12-02T15:26:43 | REPLANNED | R2 | 1 | medical item | Reception | Ward | a moving obstacle stays on the route: 18.2 m to Reception (astar, 11490 cells expanded) |
| 2026-12-02T15:26:47 | REPLANNED | R2 | 1 | medical item | Reception | Ward | a moving obstacle stays on the route: 15.6 m to Reception (astar, 9006 cells expanded) |
| 2026-12-02T15:26:50 | YIELD | R2 | 1 | medical item | Reception | Ward | something came within 0.61 m: stepping away |
| 2026-12-02T15:26:52 | REPLANNED | R2 | 1 | medical item | Reception | Ward | a moving obstacle stays on the route: 14.8 m to Reception (astar, 11388 cells expanded) |
| 2026-12-02T15:26:54 | REPLANNED | R2 | 1 | medical item | Reception | Ward | route blocked by a static obstacle: 17.8 m to Reception (astar, 12765 cells expanded) |
| 2026-12-02T15:26:58 | STUCK | R2 | 1 | medical item | Reception | Ward | no progress for 8 s: backing up and replanning |
| 2026-12-02T15:27:01 | REPLANNED | R2 | 1 | medical item | Reception | Ward | recovered from a blocked stop: 18.0 m to Reception (astar, 13682 cells expanded) |
| 2026-12-02T15:27:11 | REPLANNED | R2 | 1 | medical item | Reception | Ward | a moving obstacle stays on the route: 13.9 m to Reception (astar, 6643 cells expanded) |
| 2026-12-02T15:27:28 | REPLANNED | R2 | 1 | medical item | Reception | Ward | route blocked by a static obstacle: 9.4 m to Reception (astar, 4891 cells expanded) |
| 2026-12-02T15:27:33 | REPLANNED | R2 | 1 | medical item | Reception | Ward | a moving obstacle stays on the route: 8.2 m to Reception (astar, 7930 cells expanded) |
| 2026-12-02T15:27:38 | REPLANNED | R2 | 1 | medical item | Reception | Ward | a moving obstacle stays on the route: 6.3 m to Reception (astar, 1603 cells expanded) |
| 2026-12-02T15:27:49 | REPLANNED | R2 | 1 | medical item | Reception | Ward | a moving obstacle stays on the route: 4.0 m to Reception (astar, 371 cells expanded) |
| 2026-12-02T15:28:01 | PICKED_UP | R2 | 1 | medical item | Reception | Ward | medical item collected at Reception |
| 2026-12-02T15:28:04 | ROUTE_PLANNED | R2 | 1 | medical item | Reception | Ward | initial: 10.2 m to Ward (astar, 3751 cells expanded) |
| 2026-12-02T15:28:10 | YIELD | R2 | 1 | medical item | Reception | Ward | something came within 0.64 m: stepping away |
| 2026-12-02T15:28:15 | YIELD | R2 | 1 | medical item | Reception | Ward | something came within 0.41 m: stepping away |
| 2026-12-02T15:28:15 | REPLANNED | R2 | 1 | medical item | Reception | Ward | route blocked by a static obstacle: 7.8 m to Ward (astar, 4402 cells expanded) |
| 2026-12-02T15:28:18 | NO_ROUTE | R2 | 1 | medical item | Reception | Ward | no route around the obstacle yet; waiting |
| 2026-12-02T15:28:19 | WAITING_FOR_ROUTE | R2 | 1 | medical item | Reception | Ward | no route for 1 s: A* found no route: the goal is not connected to the start through explored free space (map 478 x 278 cells, lower-left corner (-1.5, -6.9), 248 m2 of explored floor) |
| 2026-12-02T15:28:28 | ROUTE_PLANNED | R2 | 1 | medical item | Reception | Ward | initial: 18.1 m to Ward (astar, 9639 cells expanded) (squeezing between obstacles) |
| 2026-12-02T15:28:29 | NO_ROUTE | R2 | 1 | medical item | Reception | Ward | no route around the obstacle yet; waiting |
| 2026-12-02T15:28:30 | ROUTE_PLANNED | R2 | 1 | medical item | Reception | Ward | initial: 7.0 m to Ward (astar, 2610 cells expanded) |
| 2026-12-02T15:28:50 | COMPLETED | R2 | 1 | medical item | Reception | Ward | medical item delivered to Ward |
| 2026-12-02T15:28:51 | RESUMED | R1 | 1 | medical item | Pharmacy | Laboratory | delivery stage; target Laboratory |
| 2026-12-02T15:28:52 | ROUTE_PLANNED | R1 | 1 | medical item | Pharmacy | Laboratory | initial: 11.9 m to Laboratory (astar, 2859 cells expanded) |
| 2026-12-02T15:28:56 | REPLANNED | R1 | 1 | medical item | Pharmacy | Laboratory | a moving obstacle stays on the route: 10.8 m to Laboratory (astar, 1529 cells expanded) |
| 2026-12-02T15:29:09 | REPLANNED | R1 | 1 | medical item | Pharmacy | Laboratory | a moving obstacle stays on the route: 6.5 m to Laboratory (astar, 2466 cells expanded) |
| 2026-12-02T15:29:21 | YIELD | R1 | 1 | medical item | Pharmacy | Laboratory | something came within 0.63 m: stepping away |
| 2026-12-02T15:29:26 | COMPLETED | R1 | 1 | medical item | Pharmacy | Laboratory | medical item delivered to Laboratory |
