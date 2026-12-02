# BEMO Delivery History

Larger priority numbers are more urgent. This file is append-only.

| Time | Event | Task | Priority | Payload | Pickup | Destination | Detail |
|---|---|---|---:|---|---|---|---|
| 2026-12-02T20:22:25 | ACCEPTED | R1 | 1 | medical item | Pharmacy | Laboratory | priority 1, authorization 1 |
| 2026-12-02T20:22:25 | ACCEPTED | R2 | 1 | medical item | Reception | Ward | priority 1, authorization 1 |
| 2026-12-02T20:22:25 | STARTED | R1 | 1 | medical item | Pharmacy | Laboratory | pickup stage; target Pharmacy |
| 2026-12-02T20:22:25 | ROUTE_PLANNED | R1 | 1 | medical item | Pharmacy | Laboratory | initial: 3.6 m to Pharmacy (astar8, 430 cells expanded) |
| 2026-12-02T20:22:26 | ACCEPTED | R3 | 1 | medical item | Laboratory | Reception | priority 1, authorization 1 |
| 2026-12-02T20:22:31 | REPLANNED | R1 | 1 | medical item | Pharmacy | Laboratory | a moving obstacle stays on the route: 2.9 m to Pharmacy (astar8, 1256 cells expanded) |
| 2026-12-02T20:22:40 | PICKED_UP | R1 | 1 | medical item | Pharmacy | Laboratory | medical item collected at Pharmacy |
| 2026-12-02T20:22:42 | ROUTE_PLANNED | R1 | 1 | medical item | Pharmacy | Laboratory | initial: 7.0 m to Laboratory (astar8, 2129 cells expanded) |
| 2026-12-02T20:22:44 | ACCEPTED | U1 | 5 | medical item | Emergency | ICU | priority 5, authorization 2 |
| 2026-12-02T20:22:44 | PREEMPTED | R1 | 1 | medical item | Pharmacy | Laboratory | interrupted by U1 (priority 5) |
| 2026-12-02T20:22:44 | STARTED | U1 | 5 | medical item | Emergency | ICU | pickup stage; target Emergency |
| 2026-12-02T20:22:45 | ROUTE_PLANNED | U1 | 5 | medical item | Emergency | ICU | initial: 12.7 m to Emergency (astar8, 5145 cells expanded) |
| 2026-12-02T20:23:21 | PICKED_UP | U1 | 5 | medical item | Emergency | ICU | medical item collected at Emergency |
| 2026-12-02T20:23:23 | ROUTE_PLANNED | U1 | 5 | medical item | Emergency | ICU | initial: 6.3 m to ICU (astar8, 924 cells expanded) |
| 2026-12-02T20:23:27 | REPLANNED | U1 | 5 | medical item | Emergency | ICU | route blocked by a static obstacle: 5.9 m to ICU (astar8, 1022 cells expanded) |
| 2026-12-02T20:23:42 | COMPLETED | U1 | 5 | medical item | Emergency | ICU | medical item delivered to ICU |
| 2026-12-02T20:23:43 | RESUMED | R1 | 1 | medical item | Pharmacy | Laboratory | delivery stage; target Laboratory |
| 2026-12-02T20:23:44 | ROUTE_PLANNED | R1 | 1 | medical item | Pharmacy | Laboratory | initial: 12.7 m to Laboratory (astar8, 3746 cells expanded) |
| 2026-12-02T20:23:48 | REPLANNED | R1 | 1 | medical item | Pharmacy | Laboratory | a moving obstacle stays on the route: 13.0 m to Laboratory (astar8, 6564 cells expanded) |
| 2026-12-02T20:23:56 | REPLANNED | R1 | 1 | medical item | Pharmacy | Laboratory | a moving obstacle stays on the route: 10.8 m to Laboratory (astar8, 5630 cells expanded) |
| 2026-12-02T20:24:12 | REPLANNED | R1 | 1 | medical item | Pharmacy | Laboratory | a moving obstacle stays on the route: 6.2 m to Laboratory (astar8, 2749 cells expanded) |
| 2026-12-02T20:24:32 | COMPLETED | R1 | 1 | medical item | Pharmacy | Laboratory | medical item delivered to Laboratory |
| 2026-12-02T20:24:33 | STARTED | R2 | 1 | medical item | Reception | Ward | pickup stage; target Reception |
| 2026-12-02T20:24:33 | ROUTE_PLANNED | R2 | 1 | medical item | Reception | Ward | initial: 7.1 m to Reception (astar8, 4026 cells expanded) |
| 2026-12-02T20:24:35 | REPLANNED | R2 | 1 | medical item | Reception | Ward | route blocked by a static obstacle: 7.3 m to Reception (astar8, 5059 cells expanded) |
| 2026-12-02T20:24:37 | REPLANNED | R2 | 1 | medical item | Reception | Ward | route blocked by a static obstacle: 17.1 m to Reception (astar8, 12364 cells expanded) |
| 2026-12-02T20:24:42 | BLOCKED | R2 | 1 | medical item | Reception | Ward | obstacle in front for 6 s: backing up and replanning |
| 2026-12-02T20:24:45 | REPLANNED | R2 | 1 | medical item | Reception | Ward | recovered from a blocked stop: 17.1 m to Reception (astar8, 16838 cells expanded) |
| 2026-12-02T20:24:45 | STUCK | R2 | 1 | medical item | Reception | Ward | no progress for 8 s: backing up and replanning |
| 2026-12-02T20:24:48 | REPLANNED | R2 | 1 | medical item | Reception | Ward | recovered from a blocked stop: 17.3 m to Reception (astar8, 17760 cells expanded) |
| 2026-12-02T20:25:00 | REPLANNED | R2 | 1 | medical item | Reception | Ward | route blocked by a static obstacle: 14.4 m to Reception (astar8, 12155 cells expanded) |
| 2026-12-02T20:25:13 | REPLANNED | R2 | 1 | medical item | Reception | Ward | a moving obstacle stays on the route: 10.7 m to Reception (astar8, 6866 cells expanded) |
| 2026-12-02T20:25:28 | REPLANNED | R2 | 1 | medical item | Reception | Ward | a moving obstacle stays on the route: 6.9 m to Reception (astar8, 3902 cells expanded) |
| 2026-12-02T20:25:38 | REPLANNED | R2 | 1 | medical item | Reception | Ward | a moving obstacle stays on the route: 5.0 m to Reception (astar8, 1547 cells expanded) |
| 2026-12-02T20:25:40 | REPLANNED | R2 | 1 | medical item | Reception | Ward | a moving obstacle stays on the route: 2.9 m to Reception (astar8, 796 cells expanded) |
| 2026-12-02T20:25:51 | PICKED_UP | R2 | 1 | medical item | Reception | Ward | medical item collected at Reception |
| 2026-12-02T20:25:54 | ROUTE_PLANNED | R2 | 1 | medical item | Reception | Ward | initial: 8.8 m to Ward (astar8, 2707 cells expanded) |
| 2026-12-02T20:25:58 | REPLANNED | R2 | 1 | medical item | Reception | Ward | a moving obstacle stays on the route: 8.7 m to Ward (astar8, 5575 cells expanded) |
| 2026-12-02T20:25:59 | YIELD | R2 | 1 | medical item | Reception | Ward | something came within 0.60 m: stepping away |
| 2026-12-02T20:26:05 | YIELD | R2 | 1 | medical item | Reception | Ward | something came within 0.61 m: stepping away |
| 2026-12-02T20:26:07 | REPLANNED | R2 | 1 | medical item | Reception | Ward | a moving obstacle stays on the route: 6.5 m to Ward (astar8, 1313 cells expanded) |
| 2026-12-02T20:26:29 | COMPLETED | R2 | 1 | medical item | Reception | Ward | medical item delivered to Ward |
| 2026-12-02T20:26:30 | STARTED | R3 | 1 | medical item | Laboratory | Reception | pickup stage; target Laboratory |
| 2026-12-02T20:26:30 | ROUTE_PLANNED | R3 | 1 | medical item | Laboratory | Reception | initial: 11.9 m to Laboratory (astar8, 12313 cells expanded) |
| 2026-12-02T20:27:08 | PICKED_UP | R3 | 1 | medical item | Laboratory | Reception | medical item collected at Laboratory |
| 2026-12-02T20:27:10 | ROUTE_PLANNED | R3 | 1 | medical item | Laboratory | Reception | initial: 16.2 m to Reception (astar8, 20424 cells expanded) |
| 2026-12-02T20:27:41 | REPLANNED | R3 | 1 | medical item | Laboratory | Reception | a moving obstacle stays on the route: 7.3 m to Reception (astar8, 8283 cells expanded) |
| 2026-12-02T20:27:51 | REPLANNED | R3 | 1 | medical item | Laboratory | Reception | a moving obstacle stays on the route: 4.2 m to Reception (astar8, 1294 cells expanded) |
| 2026-12-02T20:28:03 | COMPLETED | R3 | 1 | medical item | Laboratory | Reception | medical item delivered to Reception |
