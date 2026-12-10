# BEMO Delivery History

Larger priority numbers are more urgent. This file is append-only.

| Time | Event | Task | Priority | Payload | Pickup | Destination | Detail |
|---|---|---|---:|---|---|---|---|
| 2026-12-08T18:04:47 | ACCEPTED | R1 | 1 | medical item | Pharmacy | Laboratory | priority 1, authorization 1 |
| 2026-12-08T18:04:47 | ACCEPTED | R2 | 1 | medical item | Reception | Ward | priority 1, authorization 1 |
| 2026-12-08T18:04:47 | ACCEPTED | R3 | 1 | medical item | Laboratory | Reception | priority 1, authorization 1 |
| 2026-12-08T18:04:47 | STARTED | R1 | 1 | medical item | Pharmacy | Laboratory | pickup stage; target Pharmacy |
| 2026-12-08T18:04:47 | ROUTE_PLANNED | R1 | 1 | medical item | Pharmacy | Laboratory | initial: 3.6 m to Pharmacy (astar8, 430 cells expanded) |
| 2026-12-08T18:04:58 | PICKED_UP | R1 | 1 | medical item | Pharmacy | Laboratory | medical item collected at Pharmacy |
| 2026-12-08T18:05:00 | ROUTE_PLANNED | R1 | 1 | medical item | Pharmacy | Laboratory | initial: 6.9 m to Laboratory (astar8, 1833 cells expanded) |
| 2026-12-08T18:05:09 | ACCEPTED | U1 | 5 | medical item | Emergency | ICU | priority 5, authorization 2 |
| 2026-12-08T18:05:09 | PREEMPTED | R1 | 1 | medical item | Pharmacy | Laboratory | interrupted by U1 (priority 5) |
| 2026-12-08T18:05:09 | STARTED | U1 | 5 | medical item | Emergency | ICU | pickup stage; target Emergency |
| 2026-12-08T18:05:09 | ROUTE_PLANNED | U1 | 5 | medical item | Emergency | ICU | initial: 10.5 m to Emergency (astar8, 7729 cells expanded) |
| 2026-12-08T18:05:40 | PICKED_UP | U1 | 5 | medical item | Emergency | ICU | medical item collected at Emergency |
| 2026-12-08T18:05:42 | ROUTE_PLANNED | U1 | 5 | medical item | Emergency | ICU | initial: 6.4 m to ICU (astar8, 1619 cells expanded) |
| 2026-12-08T18:06:02 | COMPLETED | U1 | 5 | medical item | Emergency | ICU | medical item delivered to ICU |
| 2026-12-08T18:06:03 | RESUMED | R1 | 1 | medical item | Pharmacy | Laboratory | delivery stage; target Laboratory |
| 2026-12-08T18:06:03 | ROUTE_PLANNED | R1 | 1 | medical item | Pharmacy | Laboratory | initial: 13.0 m to Laboratory (astar8, 7875 cells expanded) |
| 2026-12-08T18:06:07 | REPLANNED | R1 | 1 | medical item | Pharmacy | Laboratory | a moving obstacle stays on the route: 12.7 m to Laboratory (astar8, 4522 cells expanded) |
| 2026-12-08T18:06:45 | COMPLETED | R1 | 1 | medical item | Pharmacy | Laboratory | medical item delivered to Laboratory |
| 2026-12-08T18:06:46 | STARTED | R2 | 1 | medical item | Reception | Ward | pickup stage; target Reception |
| 2026-12-08T18:06:46 | ROUTE_PLANNED | R2 | 1 | medical item | Reception | Ward | initial: 8.0 m to Reception (astar8, 6794 cells expanded) |
| 2026-12-08T18:07:10 | PICKED_UP | R2 | 1 | medical item | Reception | Ward | medical item collected at Reception |
| 2026-12-08T18:07:12 | ROUTE_PLANNED | R2 | 1 | medical item | Reception | Ward | initial: 7.9 m to Ward (astar8, 2303 cells expanded) |
| 2026-12-08T18:07:18 | REPLANNED | R2 | 1 | medical item | Reception | Ward | a moving obstacle stays on the route: 8.5 m to Ward (astar8, 5501 cells expanded) |
| 2026-12-08T18:07:22 | REPLANNED | R2 | 1 | medical item | Reception | Ward | a moving obstacle stays on the route: 7.1 m to Ward (astar8, 870 cells expanded) |
| 2026-12-08T18:07:25 | YIELD | R2 | 1 | medical item | Reception | Ward | something came within 0.63 m: stepping away |
| 2026-12-08T18:07:30 | REPLANNED | R2 | 1 | medical item | Reception | Ward | route blocked by a static obstacle: 5.7 m to Ward (astar8, 1435 cells expanded) |
| 2026-12-08T18:07:35 | STUCK | R2 | 1 | medical item | Reception | Ward | no progress for 8 s: backing up and replanning |
| 2026-12-08T18:07:38 | REPLANNED | R2 | 1 | medical item | Reception | Ward | recovered from a blocked stop: 5.7 m to Ward (astar8, 1900 cells expanded) |
| 2026-12-08T18:07:58 | COMPLETED | R2 | 1 | medical item | Reception | Ward | medical item delivered to Ward |
| 2026-12-08T18:07:59 | STARTED | R3 | 1 | medical item | Laboratory | Reception | pickup stage; target Laboratory |
| 2026-12-08T18:07:59 | ROUTE_PLANNED | R3 | 1 | medical item | Laboratory | Reception | initial: 12.7 m to Laboratory (astar8, 13555 cells expanded) |
| 2026-12-08T18:08:39 | PICKED_UP | R3 | 1 | medical item | Laboratory | Reception | medical item collected at Laboratory |
| 2026-12-08T18:08:41 | ROUTE_PLANNED | R3 | 1 | medical item | Laboratory | Reception | initial: 7.1 m to Reception (astar8, 3898 cells expanded) |
| 2026-12-08T18:08:45 | REPLANNED | R3 | 1 | medical item | Laboratory | Reception | a moving obstacle stays on the route: 6.3 m to Reception (astar8, 2974 cells expanded) |
| 2026-12-08T18:08:49 | REPLANNED | R3 | 1 | medical item | Laboratory | Reception | a moving obstacle stays on the route: 4.9 m to Reception (astar8, 1959 cells expanded) |
| 2026-12-08T18:08:54 | REPLANNED | R3 | 1 | medical item | Laboratory | Reception | a moving obstacle stays on the route: 3.7 m to Reception (astar8, 898 cells expanded) |
| 2026-12-08T18:08:58 | REPLANNED | R3 | 1 | medical item | Laboratory | Reception | a moving obstacle stays on the route: 2.8 m to Reception (astar8, 463 cells expanded) |
| 2026-12-08T18:09:06 | COMPLETED | R3 | 1 | medical item | Laboratory | Reception | medical item delivered to Reception |
