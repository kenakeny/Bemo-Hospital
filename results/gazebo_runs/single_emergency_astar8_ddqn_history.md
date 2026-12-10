# BEMO Delivery History

Larger priority numbers are more urgent. This file is append-only.

| Time | Event | Task | Priority | Payload | Pickup | Destination | Detail |
|---|---|---|---:|---|---|---|---|
| 2026-12-08T18:20:40 | ACCEPTED | R1 | 1 | medical item | Pharmacy | Laboratory | priority 1, authorization 1 |
| 2026-12-08T18:20:40 | ACCEPTED | R2 | 1 | medical item | Reception | Ward | priority 1, authorization 1 |
| 2026-12-08T18:20:40 | ACCEPTED | R3 | 1 | medical item | Laboratory | Reception | priority 1, authorization 1 |
| 2026-12-08T18:20:40 | STARTED | R1 | 1 | medical item | Pharmacy | Laboratory | pickup stage; target Pharmacy |
| 2026-12-08T18:20:41 | ROUTE_PLANNED | R1 | 1 | medical item | Pharmacy | Laboratory | initial: 3.6 m to Pharmacy (astar8, 430 cells expanded) |
| 2026-12-08T18:20:52 | PICKED_UP | R1 | 1 | medical item | Pharmacy | Laboratory | medical item collected at Pharmacy |
| 2026-12-08T18:20:54 | ROUTE_PLANNED | R1 | 1 | medical item | Pharmacy | Laboratory | initial: 6.9 m to Laboratory (astar8, 1866 cells expanded) |
| 2026-12-08T18:21:02 | ACCEPTED | U1 | 5 | medical item | Emergency | ICU | priority 5, authorization 2 |
| 2026-12-08T18:21:02 | PREEMPTED | R1 | 1 | medical item | Pharmacy | Laboratory | interrupted by U1 (priority 5) |
| 2026-12-08T18:21:02 | STARTED | U1 | 5 | medical item | Emergency | ICU | pickup stage; target Emergency |
| 2026-12-08T18:21:02 | ROUTE_PLANNED | U1 | 5 | medical item | Emergency | ICU | initial: 10.9 m to Emergency (astar8, 2806 cells expanded) |
| 2026-12-08T18:21:22 | REPLANNED | U1 | 5 | medical item | Emergency | ICU | a moving obstacle stays on the route: 4.7 m to Emergency (astar8, 748 cells expanded) |
| 2026-12-08T18:21:35 | PICKED_UP | U1 | 5 | medical item | Emergency | ICU | medical item collected at Emergency |
| 2026-12-08T18:21:38 | ROUTE_PLANNED | U1 | 5 | medical item | Emergency | ICU | initial: 6.4 m to ICU (astar8, 1489 cells expanded) |
| 2026-12-08T18:21:58 | COMPLETED | U1 | 5 | medical item | Emergency | ICU | medical item delivered to ICU |
| 2026-12-08T18:22:00 | RESUMED | R1 | 1 | medical item | Pharmacy | Laboratory | delivery stage; target Laboratory |
| 2026-12-08T18:22:00 | ROUTE_PLANNED | R1 | 1 | medical item | Pharmacy | Laboratory | initial: 12.8 m to Laboratory (astar8, 4577 cells expanded) |
| 2026-12-08T18:22:02 | REPLANNED | R1 | 1 | medical item | Pharmacy | Laboratory | a moving obstacle stays on the route: 13.5 m to Laboratory (astar8, 15111 cells expanded) |
| 2026-12-08T18:22:07 | REPLANNED | R1 | 1 | medical item | Pharmacy | Laboratory | a moving obstacle stays on the route: 11.5 m to Laboratory (astar8, 3753 cells expanded) |
| 2026-12-08T18:22:09 | REPLANNED | R1 | 1 | medical item | Pharmacy | Laboratory | route blocked by a static obstacle: 20.1 m to Laboratory (astar8, 10864 cells expanded) |
| 2026-12-08T18:22:22 | REPLANNED | R1 | 1 | medical item | Pharmacy | Laboratory | route blocked by a static obstacle: 14.3 m to Laboratory (astar8, 17718 cells expanded) (squeezing between obstacles) |
| 2026-12-08T18:22:45 | REPLANNED | R1 | 1 | medical item | Pharmacy | Laboratory | route blocked by a static obstacle: 6.2 m to Laboratory (astar8, 1786 cells expanded) |
| 2026-12-08T18:23:04 | COMPLETED | R1 | 1 | medical item | Pharmacy | Laboratory | medical item delivered to Laboratory |
| 2026-12-08T18:23:05 | STARTED | R2 | 1 | medical item | Reception | Ward | pickup stage; target Reception |
| 2026-12-08T18:23:05 | ROUTE_PLANNED | R2 | 1 | medical item | Reception | Ward | initial: 8.2 m to Reception (astar8, 7447 cells expanded) |
| 2026-12-08T18:23:17 | REPLANNED | R2 | 1 | medical item | Reception | Ward | a moving obstacle stays on the route: 3.6 m to Reception (astar8, 861 cells expanded) |
| 2026-12-08T18:23:28 | PICKED_UP | R2 | 1 | medical item | Reception | Ward | medical item collected at Reception |
| 2026-12-08T18:23:31 | ROUTE_PLANNED | R2 | 1 | medical item | Reception | Ward | initial: 7.8 m to Ward (astar8, 2455 cells expanded) |
| 2026-12-08T18:23:37 | YIELD | R2 | 1 | medical item | Reception | Ward | something came within 0.60 m: stepping away |
| 2026-12-08T18:23:39 | REPLANNED | R2 | 1 | medical item | Reception | Ward | route blocked by a static obstacle: 12.3 m to Ward (astar8, 9230 cells expanded) |
| 2026-12-08T18:23:42 | REPLANNED | R2 | 1 | medical item | Reception | Ward | route blocked by a static obstacle: 8.0 m to Ward (astar8, 6056 cells expanded) |
| 2026-12-08T18:23:44 | REPLANNED | R2 | 1 | medical item | Reception | Ward | route blocked by a static obstacle: 7.5 m to Ward (astar8, 5052 cells expanded) (squeezing between obstacles) |
| 2026-12-08T18:23:48 | REPLANNED | R2 | 1 | medical item | Reception | Ward | a moving obstacle stays on the route: 7.3 m to Ward (astar8, 4510 cells expanded) (squeezing between obstacles) |
| 2026-12-08T18:23:53 | REPLANNED | R2 | 1 | medical item | Reception | Ward | a moving obstacle stays on the route: 5.9 m to Ward (astar8, 661 cells expanded) |
| 2026-12-08T18:23:55 | REPLANNED | R2 | 1 | medical item | Reception | Ward | route blocked by a static obstacle: 5.4 m to Ward (astar8, 3113 cells expanded) |
| 2026-12-08T18:24:01 | REPLANNED | R2 | 1 | medical item | Reception | Ward | a moving obstacle stays on the route: 4.9 m to Ward (astar8, 2565 cells expanded) |
| 2026-12-08T18:24:03 | REPLANNED | R2 | 1 | medical item | Reception | Ward | route blocked by a static obstacle: 13.8 m to Ward (astar8, 9463 cells expanded) |
| 2026-12-08T18:24:08 | REPLANNED | R2 | 1 | medical item | Reception | Ward | a moving obstacle stays on the route: 5.3 m to Ward (astar8, 573 cells expanded) |
| 2026-12-08T18:24:11 | REPLANNED | R2 | 1 | medical item | Reception | Ward | a moving obstacle stays on the route: 4.9 m to Ward (astar8, 423 cells expanded) |
| 2026-12-08T18:24:20 | STUCK | R2 | 1 | medical item | Reception | Ward | no progress for 8 s: backing up and replanning |
| 2026-12-08T18:24:22 | RECOVER_STOPPED | R2 | 1 | medical item | Reception | Ward | rear blocked or rear scan unavailable during recovery |
| 2026-12-08T18:24:22 | REPLANNED | R2 | 1 | medical item | Reception | Ward | rear blocked or rear scan unavailable during recovery: 4.7 m to Ward (astar8, 379 cells expanded) |
| 2026-12-08T18:24:38 | COMPLETED | R2 | 1 | medical item | Reception | Ward | medical item delivered to Ward |
| 2026-12-08T18:24:39 | STARTED | R3 | 1 | medical item | Laboratory | Reception | pickup stage; target Laboratory |
| 2026-12-08T18:24:39 | ROUTE_PLANNED | R3 | 1 | medical item | Laboratory | Reception | initial: 13.7 m to Laboratory (astar8, 10956 cells expanded) |
| 2026-12-08T18:24:46 | REPLANNED | R3 | 1 | medical item | Laboratory | Reception | a moving obstacle stays on the route: 9.5 m to Laboratory (astar8, 4716 cells expanded) |
| 2026-12-08T18:24:53 | STUCK | R3 | 1 | medical item | Laboratory | Reception | no progress for 8 s: backing up and replanning |
| 2026-12-08T18:24:55 | REPLANNED | R3 | 1 | medical item | Laboratory | Reception | recovered from a blocked stop: 9.7 m to Laboratory (astar8, 5071 cells expanded) |
| 2026-12-08T18:25:28 | PICKED_UP | R3 | 1 | medical item | Laboratory | Reception | medical item collected at Laboratory |
| 2026-12-08T18:25:30 | ROUTE_PLANNED | R3 | 1 | medical item | Laboratory | Reception | initial: 7.1 m to Reception (astar8, 3520 cells expanded) |
| 2026-12-08T18:25:35 | REPLANNED | R3 | 1 | medical item | Laboratory | Reception | route blocked by a static obstacle: 16.4 m to Reception (astar8, 15176 cells expanded) |
| 2026-12-08T18:25:43 | YIELD | R3 | 1 | medical item | Laboratory | Reception | something came within 0.57 m: stepping away |
| 2026-12-08T18:25:50 | REPLANNED | R3 | 1 | medical item | Laboratory | Reception | route blocked by a static obstacle: 6.0 m to Reception (astar8, 3817 cells expanded) |
| 2026-12-08T18:26:01 | REPLANNED | R3 | 1 | medical item | Laboratory | Reception | a moving obstacle stays on the route: 2.2 m to Reception (astar8, 140 cells expanded) |
| 2026-12-08T18:26:07 | COMPLETED | R3 | 1 | medical item | Laboratory | Reception | medical item delivered to Reception |
