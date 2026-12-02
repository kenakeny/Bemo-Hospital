# BEMO Delivery History

Larger priority numbers are more urgent. This file is append-only.

| Time | Event | Task | Priority | Payload | Pickup | Destination | Detail |
|---|---|---|---:|---|---|---|---|
| 2026-12-02T18:28:12 | ACCEPTED | R1 | 1 | medical item | Pharmacy | Laboratory | priority 1, authorization 1 |
| 2026-12-02T18:28:12 | ACCEPTED | R2 | 1 | medical item | Reception | Ward | priority 1, authorization 1 |
| 2026-12-02T18:28:12 | ACCEPTED | R3 | 1 | medical item | Laboratory | Reception | priority 1, authorization 1 |
| 2026-12-02T18:28:12 | STARTED | R1 | 1 | medical item | Pharmacy | Laboratory | pickup stage; target Pharmacy |
| 2026-12-02T18:28:12 | ROUTE_PLANNED | R1 | 1 | medical item | Pharmacy | Laboratory | initial: 4.3 m to Pharmacy (astar, 670 cells expanded) |
| 2026-12-02T18:28:21 | PICKED_UP | R1 | 1 | medical item | Pharmacy | Laboratory | medical item collected at Pharmacy |
| 2026-12-02T18:28:23 | ROUTE_PLANNED | R1 | 1 | medical item | Pharmacy | Laboratory | initial: 7.6 m to Laboratory (astar, 2573 cells expanded) |
| 2026-12-02T18:28:30 | ACCEPTED | U1 | 5 | medical item | Emergency | ICU | priority 5, authorization 2 |
| 2026-12-02T18:28:30 | PREEMPTED | R1 | 1 | medical item | Pharmacy | Laboratory | interrupted by U1 (priority 5) |
| 2026-12-02T18:28:30 | STARTED | U1 | 5 | medical item | Emergency | ICU | pickup stage; target Emergency |
| 2026-12-02T18:28:30 | ROUTE_PLANNED | U1 | 5 | medical item | Emergency | ICU | initial: 11.4 m to Emergency (astar, 8474 cells expanded) |
| 2026-12-02T18:28:58 | PICKED_UP | U1 | 5 | medical item | Emergency | ICU | medical item collected at Emergency |
| 2026-12-02T18:29:01 | ROUTE_PLANNED | U1 | 5 | medical item | Emergency | ICU | initial: 7.1 m to ICU (astar, 1725 cells expanded) |
| 2026-12-02T18:29:17 | COMPLETED | U1 | 5 | medical item | Emergency | ICU | medical item delivered to ICU |
| 2026-12-02T18:29:18 | RESUMED | R1 | 1 | medical item | Pharmacy | Laboratory | delivery stage; target Laboratory |
| 2026-12-02T18:29:18 | ROUTE_PLANNED | R1 | 1 | medical item | Pharmacy | Laboratory | initial: 13.9 m to Laboratory (astar, 5535 cells expanded) |
| 2026-12-02T18:29:38 | REPLANNED | R1 | 1 | medical item | Pharmacy | Laboratory | route blocked by a static obstacle: 7.3 m to Laboratory (astar, 2939 cells expanded) |
| 2026-12-02T18:29:57 | COMPLETED | R1 | 1 | medical item | Pharmacy | Laboratory | medical item delivered to Laboratory |
| 2026-12-02T18:29:58 | STARTED | R2 | 1 | medical item | Reception | Ward | pickup stage; target Reception |
| 2026-12-02T18:29:58 | ROUTE_PLANNED | R2 | 1 | medical item | Reception | Ward | initial: 19.5 m to Reception (astar, 22090 cells expanded) |
| 2026-12-02T18:30:33 | REPLANNED | R2 | 1 | medical item | Reception | Ward | a moving obstacle stays on the route: 8.5 m to Reception (astar, 6043 cells expanded) |
| 2026-12-02T18:30:41 | REPLANNED | R2 | 1 | medical item | Reception | Ward | a moving obstacle stays on the route: 3.8 m to Reception (astar, 553 cells expanded) |
| 2026-12-02T18:30:45 | YIELD | R2 | 1 | medical item | Reception | Ward | something came within 0.56 m: stepping away |
| 2026-12-02T18:30:50 | YIELD | R2 | 1 | medical item | Reception | Ward | something came within 0.60 m: stepping away |
| 2026-12-02T18:31:04 | PICKED_UP | R2 | 1 | medical item | Reception | Ward | medical item collected at Reception |
| 2026-12-02T18:31:06 | ROUTE_PLANNED | R2 | 1 | medical item | Reception | Ward | initial: 10.1 m to Ward (astar, 4078 cells expanded) |
| 2026-12-02T18:31:11 | REPLANNED | R2 | 1 | medical item | Reception | Ward | a moving obstacle stays on the route: 9.9 m to Ward (astar, 3434 cells expanded) |
| 2026-12-02T18:31:16 | YIELD | R2 | 1 | medical item | Reception | Ward | something came within 0.61 m: stepping away |
| 2026-12-02T18:31:21 | YIELD | R2 | 1 | medical item | Reception | Ward | something came within 0.60 m: stepping away |
| 2026-12-02T18:31:26 | YIELD | R2 | 1 | medical item | Reception | Ward | something came within 0.61 m: stepping away |
| 2026-12-02T18:31:28 | REPLANNED | R2 | 1 | medical item | Reception | Ward | route blocked by a static obstacle: 8.6 m to Ward (astar, 3374 cells expanded) |
| 2026-12-02T18:31:32 | REPLANNED | R2 | 1 | medical item | Reception | Ward | a moving obstacle stays on the route: 8.5 m to Ward (astar, 1842 cells expanded) |
| 2026-12-02T18:31:53 | COMPLETED | R2 | 1 | medical item | Reception | Ward | medical item delivered to Ward |
| 2026-12-02T18:31:54 | STARTED | R3 | 1 | medical item | Laboratory | Reception | pickup stage; target Laboratory |
| 2026-12-02T18:31:54 | ROUTE_PLANNED | R3 | 1 | medical item | Laboratory | Reception | initial: 11.9 m to Laboratory (astar, 10300 cells expanded) |
| 2026-12-02T18:32:02 | YIELD | R3 | 1 | medical item | Laboratory | Reception | something came within 0.62 m: stepping away |
| 2026-12-02T18:32:19 | REPLANNED | R3 | 1 | medical item | Laboratory | Reception | a moving obstacle stays on the route: 3.3 m to Laboratory (astar, 801 cells expanded) |
| 2026-12-02T18:32:19 | YIELD | R3 | 1 | medical item | Laboratory | Reception | something came within 0.61 m: stepping away |
| 2026-12-02T18:32:32 | PICKED_UP | R3 | 1 | medical item | Laboratory | Reception | medical item collected at Laboratory |
| 2026-12-02T18:32:34 | ROUTE_PLANNED | R3 | 1 | medical item | Laboratory | Reception | initial: 19.2 m to Reception (astar, 20532 cells expanded) |
| 2026-12-02T18:32:40 | REPLANNED | R3 | 1 | medical item | Laboratory | Reception | a moving obstacle stays on the route: 8.2 m to Reception (astar, 6940 cells expanded) |
| 2026-12-02T18:32:42 | REPLANNED | R3 | 1 | medical item | Laboratory | Reception | route blocked by a static obstacle: 26.4 m to Reception (astar, 18252 cells expanded) |
| 2026-12-02T18:32:49 | REPLANNED | R3 | 1 | medical item | Laboratory | Reception | route blocked by a static obstacle: 9.2 m to Reception (astar, 6244 cells expanded) |
| 2026-12-02T18:32:55 | REPLANNED | R3 | 1 | medical item | Laboratory | Reception | route blocked by a static obstacle: 6.8 m to Reception (astar, 2840 cells expanded) |
| 2026-12-02T18:32:58 | REPLANNED | R3 | 1 | medical item | Laboratory | Reception | route blocked by a static obstacle: 16.7 m to Reception (astar, 14991 cells expanded) |
| 2026-12-02T18:33:23 | REPLANNED | R3 | 1 | medical item | Laboratory | Reception | route blocked by a static obstacle: 7.4 m to Reception (astar, 4150 cells expanded) |
| 2026-12-02T18:33:32 | REPLANNED | R3 | 1 | medical item | Laboratory | Reception | a moving obstacle stays on the route: 5.8 m to Reception (astar, 1398 cells expanded) |
| 2026-12-02T18:33:41 | YIELD | R3 | 1 | medical item | Laboratory | Reception | something came within 0.62 m: stepping away |
| 2026-12-02T18:33:46 | YIELD | R3 | 1 | medical item | Laboratory | Reception | something came within 0.60 m: stepping away |
| 2026-12-02T18:33:52 | COMPLETED | R3 | 1 | medical item | Laboratory | Reception | medical item delivered to Reception |
