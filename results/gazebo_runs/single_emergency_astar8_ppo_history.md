# BEMO Delivery History

Larger priority numbers are more urgent. This file is append-only.

| Time | Event | Task | Priority | Payload | Pickup | Destination | Detail |
|---|---|---|---:|---|---|---|---|
| 2026-12-02T20:28:56 | ACCEPTED | R1 | 1 | medical item | Pharmacy | Laboratory | priority 1, authorization 1 |
| 2026-12-02T20:28:56 | ACCEPTED | R2 | 1 | medical item | Reception | Ward | priority 1, authorization 1 |
| 2026-12-02T20:28:56 | ACCEPTED | R3 | 1 | medical item | Laboratory | Reception | priority 1, authorization 1 |
| 2026-12-02T20:28:56 | STARTED | R1 | 1 | medical item | Pharmacy | Laboratory | pickup stage; target Pharmacy |
| 2026-12-02T20:28:56 | ROUTE_PLANNED | R1 | 1 | medical item | Pharmacy | Laboratory | initial: 3.6 m to Pharmacy (astar8, 430 cells expanded) |
| 2026-12-02T20:28:59 | REPLANNED | R1 | 1 | medical item | Pharmacy | Laboratory | route blocked by a static obstacle: 4.0 m to Pharmacy (astar8, 2638 cells expanded) |
| 2026-12-02T20:29:12 | STUCK | R1 | 1 | medical item | Pharmacy | Laboratory | no progress for 8 s: backing up and replanning |
| 2026-12-02T20:29:14 | ACCEPTED | U1 | 5 | medical item | Emergency | ICU | priority 5, authorization 2 |
| 2026-12-02T20:29:14 | PREEMPTED | R1 | 1 | medical item | Pharmacy | Laboratory | interrupted by U1 (priority 5) |
| 2026-12-02T20:29:14 | STARTED | U1 | 5 | medical item | Emergency | ICU | pickup stage; target Emergency |
| 2026-12-02T20:29:15 | ROUTE_PLANNED | U1 | 5 | medical item | Emergency | ICU | initial: 14.3 m to Emergency (astar8, 7321 cells expanded) |
| 2026-12-02T20:29:56 | PICKED_UP | U1 | 5 | medical item | Emergency | ICU | medical item collected at Emergency |
| 2026-12-02T20:29:58 | ROUTE_PLANNED | U1 | 5 | medical item | Emergency | ICU | initial: 6.5 m to ICU (astar8, 1507 cells expanded) |
| 2026-12-02T20:30:15 | COMPLETED | U1 | 5 | medical item | Emergency | ICU | medical item delivered to ICU |
| 2026-12-02T20:30:16 | RESUMED | R1 | 1 | medical item | Pharmacy | Laboratory | pickup stage; target Pharmacy |
| 2026-12-02T20:30:17 | ROUTE_PLANNED | R1 | 1 | medical item | Pharmacy | Laboratory | initial: 19.1 m to Pharmacy (astar8, 11093 cells expanded) |
| 2026-12-02T20:30:32 | REPLANNED | R1 | 1 | medical item | Pharmacy | Laboratory | a moving obstacle stays on the route: 14.1 m to Pharmacy (astar8, 6601 cells expanded) |
| 2026-12-02T20:30:38 | REPLANNED | R1 | 1 | medical item | Pharmacy | Laboratory | a moving obstacle stays on the route: 17.9 m to Pharmacy (astar8, 14696 cells expanded) |
| 2026-12-02T20:31:07 | REPLANNED | R1 | 1 | medical item | Pharmacy | Laboratory | a moving obstacle stays on the route: 7.8 m to Pharmacy (astar8, 2939 cells expanded) |
| 2026-12-02T20:31:29 | PICKED_UP | R1 | 1 | medical item | Pharmacy | Laboratory | medical item collected at Pharmacy |
| 2026-12-02T20:31:32 | ROUTE_PLANNED | R1 | 1 | medical item | Pharmacy | Laboratory | initial: 6.6 m to Laboratory (astar8, 1609 cells expanded) |
| 2026-12-02T20:31:33 | REPLANNED | R1 | 1 | medical item | Pharmacy | Laboratory | a moving obstacle stays on the route: 6.2 m to Laboratory (astar8, 1137 cells expanded) |
| 2026-12-02T20:31:50 | COMPLETED | R1 | 1 | medical item | Pharmacy | Laboratory | medical item delivered to Laboratory |
| 2026-12-02T20:31:51 | STARTED | R2 | 1 | medical item | Reception | Ward | pickup stage; target Reception |
| 2026-12-02T20:31:52 | ROUTE_PLANNED | R2 | 1 | medical item | Reception | Ward | initial: 19.2 m to Reception (astar8, 25170 cells expanded) |
| 2026-12-02T20:31:52 | SCAN_INVALID | R2 | 1 | medical item | Reception | Ward | front scan missing, invalid, or stale |
| 2026-12-02T20:31:56 | REPLANNED | R2 | 1 | medical item | Reception | Ward | a moving obstacle stays on the route: 7.8 m to Reception (astar8, 4822 cells expanded) |
| 2026-12-02T20:32:02 | REPLANNED | R2 | 1 | medical item | Reception | Ward | route blocked by a static obstacle: 7.2 m to Reception (astar8, 5453 cells expanded) |
| 2026-12-02T20:32:04 | REPLANNED | R2 | 1 | medical item | Reception | Ward | route blocked by a static obstacle: 17.1 m to Reception (astar8, 20201 cells expanded) |
| 2026-12-02T20:32:15 | REPLANNED | R2 | 1 | medical item | Reception | Ward | a moving obstacle stays on the route: 10.9 m to Reception (astar8, 7068 cells expanded) |
| 2026-12-02T20:32:31 | REPLANNED | R2 | 1 | medical item | Reception | Ward | a moving obstacle stays on the route: 7.0 m to Reception (astar8, 4765 cells expanded) |
| 2026-12-02T20:32:38 | REPLANNED | R2 | 1 | medical item | Reception | Ward | a moving obstacle stays on the route: 3.7 m to Reception (astar8, 1615 cells expanded) |
| 2026-12-02T20:32:45 | REPLANNED | R2 | 1 | medical item | Reception | Ward | a moving obstacle stays on the route: 3.8 m to Reception (astar8, 609 cells expanded) |
| 2026-12-02T20:32:56 | PICKED_UP | R2 | 1 | medical item | Reception | Ward | medical item collected at Reception |
| 2026-12-02T20:32:58 | ROUTE_PLANNED | R2 | 1 | medical item | Reception | Ward | initial: 7.9 m to Ward (astar8, 2397 cells expanded) |
| 2026-12-02T20:33:01 | REPLANNED | R2 | 1 | medical item | Reception | Ward | a moving obstacle stays on the route: 8.0 m to Ward (astar8, 3493 cells expanded) |
| 2026-12-02T20:33:08 | REPLANNED | R2 | 1 | medical item | Reception | Ward | route blocked by a static obstacle: 5.2 m to Ward (astar8, 368 cells expanded) |
| 2026-12-02T20:33:13 | STUCK | R2 | 1 | medical item | Reception | Ward | no progress for 8 s (rear blocked or unavailable): replanning in place |
| 2026-12-02T20:33:13 | REPLANNED | R2 | 1 | medical item | Reception | Ward | no progress for 8 s with rear blocked or unavailable: 5.2 m to Ward (astar8, 388 cells expanded) |
| 2026-12-02T20:33:19 | BLOCKED | R2 | 1 | medical item | Reception | Ward | obstacle in front for 6 s: backing up and replanning |
| 2026-12-02T20:33:22 | REPLANNED | R2 | 1 | medical item | Reception | Ward | recovered from a blocked stop: 5.3 m to Ward (astar8, 457 cells expanded) |
| 2026-12-02T20:33:22 | STUCK | R2 | 1 | medical item | Reception | Ward | no progress for 8 s: backing up and replanning |
| 2026-12-02T20:33:25 | REPLANNED | R2 | 1 | medical item | Reception | Ward | recovered from a blocked stop: 5.5 m to Ward (astar8, 661 cells expanded) |
| 2026-12-02T20:33:39 | COMPLETED | R2 | 1 | medical item | Reception | Ward | medical item delivered to Ward |
| 2026-12-02T20:33:40 | STARTED | R3 | 1 | medical item | Laboratory | Reception | pickup stage; target Laboratory |
| 2026-12-02T20:33:40 | ROUTE_PLANNED | R3 | 1 | medical item | Laboratory | Reception | initial: 9.5 m to Laboratory (astar8, 4711 cells expanded) |
| 2026-12-02T20:34:09 | PICKED_UP | R3 | 1 | medical item | Laboratory | Reception | medical item collected at Laboratory |
| 2026-12-02T20:34:12 | ROUTE_PLANNED | R3 | 1 | medical item | Laboratory | Reception | initial: 16.2 m to Reception (astar8, 22827 cells expanded) |
| 2026-12-02T20:34:12 | SCAN_INVALID | R3 | 1 | medical item | Laboratory | Reception | front scan missing, invalid, or stale |
| 2026-12-02T20:34:23 | REPLANNED | R3 | 1 | medical item | Laboratory | Reception | route blocked by a static obstacle: 13.3 m to Reception (astar8, 10419 cells expanded) |
| 2026-12-02T20:34:52 | REPLANNED | R3 | 1 | medical item | Laboratory | Reception | a moving obstacle stays on the route: 4.3 m to Reception (astar8, 1461 cells expanded) |
| 2026-12-02T20:35:04 | COMPLETED | R3 | 1 | medical item | Laboratory | Reception | medical item delivered to Reception |
