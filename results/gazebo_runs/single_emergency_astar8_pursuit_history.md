# BEMO Delivery History

Larger priority numbers are more urgent. This file is append-only.

| Time | Event | Task | Priority | Payload | Pickup | Destination | Detail |
|---|---|---|---:|---|---|---|---|
| 2026-12-02T19:51:20 | ACCEPTED | R1 | 1 | medical item | Pharmacy | Laboratory | priority 1, authorization 1 |
| 2026-12-02T19:51:20 | ACCEPTED | R2 | 1 | medical item | Reception | Ward | priority 1, authorization 1 |
| 2026-12-02T19:51:20 | ACCEPTED | R3 | 1 | medical item | Laboratory | Reception | priority 1, authorization 1 |
| 2026-12-02T19:51:20 | STARTED | R1 | 1 | medical item | Pharmacy | Laboratory | pickup stage; target Pharmacy |
| 2026-12-02T19:51:20 | ROUTE_PLANNED | R1 | 1 | medical item | Pharmacy | Laboratory | initial: 3.6 m to Pharmacy (astar8, 430 cells expanded) |
| 2026-12-02T19:51:30 | PICKED_UP | R1 | 1 | medical item | Pharmacy | Laboratory | medical item collected at Pharmacy |
| 2026-12-02T19:51:32 | ROUTE_PLANNED | R1 | 1 | medical item | Pharmacy | Laboratory | initial: 6.8 m to Laboratory (astar8, 1809 cells expanded) |
| 2026-12-02T19:51:38 | ACCEPTED | U1 | 5 | medical item | Emergency | ICU | priority 5, authorization 2 |
| 2026-12-02T19:51:38 | PREEMPTED | R1 | 1 | medical item | Pharmacy | Laboratory | interrupted by U1 (priority 5) |
| 2026-12-02T19:51:38 | STARTED | U1 | 5 | medical item | Emergency | ICU | pickup stage; target Emergency |
| 2026-12-02T19:51:38 | ROUTE_PLANNED | U1 | 5 | medical item | Emergency | ICU | initial: 11.8 m to Emergency (astar8, 13062 cells expanded) |
| 2026-12-02T19:52:13 | PICKED_UP | U1 | 5 | medical item | Emergency | ICU | medical item collected at Emergency |
| 2026-12-02T19:52:15 | ROUTE_PLANNED | U1 | 5 | medical item | Emergency | ICU | initial: 6.5 m to ICU (astar8, 1203 cells expanded) |
| 2026-12-02T19:52:36 | COMPLETED | U1 | 5 | medical item | Emergency | ICU | medical item delivered to ICU |
| 2026-12-02T19:52:37 | RESUMED | R1 | 1 | medical item | Pharmacy | Laboratory | delivery stage; target Laboratory |
| 2026-12-02T19:52:34 | ROUTE_PLANNED | R1 | 1 | medical item | Pharmacy | Laboratory | initial: 13.3 m to Laboratory (astar8, 14204 cells expanded) |
| 2026-12-02T19:52:55 | REPLANNED | R1 | 1 | medical item | Pharmacy | Laboratory | a moving obstacle stays on the route: 7.7 m to Laboratory (astar8, 3726 cells expanded) |
| 2026-12-02T19:53:17 | COMPLETED | R1 | 1 | medical item | Pharmacy | Laboratory | medical item delivered to Laboratory |
| 2026-12-02T19:53:18 | STARTED | R2 | 1 | medical item | Reception | Ward | pickup stage; target Reception |
| 2026-12-02T19:53:18 | ROUTE_PLANNED | R2 | 1 | medical item | Reception | Ward | initial: 17.0 m to Reception (astar8, 22633 cells expanded) |
| 2026-12-02T19:53:58 | REPLANNED | R2 | 1 | medical item | Reception | Ward | route blocked by a static obstacle: 5.9 m to Reception (astar8, 1773 cells expanded) |
| 2026-12-02T19:54:06 | REPLANNED | R2 | 1 | medical item | Reception | Ward | a moving obstacle stays on the route: 4.2 m to Reception (astar8, 1823 cells expanded) |
| 2026-12-02T19:54:20 | PICKED_UP | R2 | 1 | medical item | Reception | Ward | medical item collected at Reception |
| 2026-12-02T19:54:23 | ROUTE_PLANNED | R2 | 1 | medical item | Reception | Ward | initial: 8.1 m to Ward (astar8, 2421 cells expanded) |
| 2026-12-02T19:54:28 | REPLANNED | R2 | 1 | medical item | Reception | Ward | a moving obstacle stays on the route: 8.8 m to Ward (astar8, 3291 cells expanded) |
| 2026-12-02T19:54:32 | REPLANNED | R2 | 1 | medical item | Reception | Ward | a moving obstacle stays on the route: 8.1 m to Ward (astar8, 2438 cells expanded) |
| 2026-12-02T19:55:03 | COMPLETED | R2 | 1 | medical item | Reception | Ward | medical item delivered to Ward |
| 2026-12-02T19:55:04 | STARTED | R3 | 1 | medical item | Laboratory | Reception | pickup stage; target Laboratory |
| 2026-12-02T19:55:05 | ROUTE_PLANNED | R3 | 1 | medical item | Laboratory | Reception | initial: 9.5 m to Laboratory (astar8, 6060 cells expanded) |
| 2026-12-02T19:55:08 | REPLANNED | R3 | 1 | medical item | Laboratory | Reception | route blocked by a static obstacle: 9.4 m to Laboratory (astar8, 5731 cells expanded) |
| 2026-12-02T19:55:32 | YIELD | R3 | 1 | medical item | Laboratory | Reception | something came within 0.59 m: stepping away |
| 2026-12-02T19:55:37 | YIELD | R3 | 1 | medical item | Laboratory | Reception | something came within 0.62 m: stepping away |
| 2026-12-02T19:55:40 | YIELD | R3 | 1 | medical item | Laboratory | Reception | something came within 0.59 m: stepping away |
| 2026-12-02T19:55:58 | STUCK | R3 | 1 | medical item | Laboratory | Reception | no progress for 8 s: backing up and replanning |
| 2026-12-02T19:56:00 | REPLANNED | R3 | 1 | medical item | Laboratory | Reception | recovered from a blocked stop: 5.1 m to Laboratory (astar8, 1459 cells expanded) |
| 2026-12-02T19:56:18 | BLOCKED | R3 | 1 | medical item | Laboratory | Reception | obstacle in front for 6 s: backing up and replanning |
| 2026-12-02T19:56:20 | REPLANNED | R3 | 1 | medical item | Laboratory | Reception | recovered from a blocked stop: 2.6 m to Laboratory (astar8, 143 cells expanded) |
| 2026-12-02T19:56:20 | STUCK | R3 | 1 | medical item | Laboratory | Reception | no progress for 8 s: backing up and replanning |
| 2026-12-02T19:56:23 | REPLANNED | R3 | 1 | medical item | Laboratory | Reception | recovered from a blocked stop: 2.8 m to Laboratory (astar8, 163 cells expanded) |
| 2026-12-02T19:56:32 | PICKED_UP | R3 | 1 | medical item | Laboratory | Reception | medical item collected at Laboratory |
| 2026-12-02T19:56:34 | ROUTE_PLANNED | R3 | 1 | medical item | Laboratory | Reception | initial: 16.7 m to Reception (astar8, 22191 cells expanded) |
| 2026-12-02T19:56:51 | YIELD | R3 | 1 | medical item | Laboratory | Reception | something came within 0.62 m: stepping away |
| 2026-12-02T19:56:57 | REPLANNED | R3 | 1 | medical item | Laboratory | Reception | a moving obstacle stays on the route: 14.2 m to Reception (astar8, 13331 cells expanded) |
| 2026-12-02T19:57:00 | STUCK | R3 | 1 | medical item | Laboratory | Reception | no progress for 8 s: backing up and replanning |
| 2026-12-02T19:57:02 | REPLANNED | R3 | 1 | medical item | Laboratory | Reception | recovered from a blocked stop: 13.9 m to Reception (astar8, 12223 cells expanded) |
| 2026-12-02T19:57:25 | REPLANNED | R3 | 1 | medical item | Laboratory | Reception | route blocked by a static obstacle: 7.3 m to Reception (astar8, 3988 cells expanded) |
| 2026-12-02T19:57:31 | REPLANNED | R3 | 1 | medical item | Laboratory | Reception | route blocked by a static obstacle: 6.8 m to Reception (astar8, 5907 cells expanded) |
| 2026-12-02T19:57:41 | REPLANNED | R3 | 1 | medical item | Laboratory | Reception | a moving obstacle stays on the route: 4.0 m to Reception (astar8, 645 cells expanded) |
| 2026-12-02T19:57:45 | REPLANNED | R3 | 1 | medical item | Laboratory | Reception | a moving obstacle stays on the route: 3.3 m to Reception (astar8, 881 cells expanded) |
| 2026-12-02T19:58:01 | COMPLETED | R3 | 1 | medical item | Laboratory | Reception | medical item delivered to Reception |
