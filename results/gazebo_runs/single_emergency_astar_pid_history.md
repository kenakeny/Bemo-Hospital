# BEMO Delivery History

Larger priority numbers are more urgent. This file is append-only.

| Time | Event | Task | Priority | Payload | Pickup | Destination | Detail |
|---|---|---|---:|---|---|---|---|
| 2026-12-02T17:51:22 | ACCEPTED | R1 | 1 | medical item | Pharmacy | Laboratory | priority 1, authorization 1 |
| 2026-12-02T17:51:22 | ACCEPTED | R2 | 1 | medical item | Reception | Ward | priority 1, authorization 1 |
| 2026-12-02T17:51:22 | STARTED | R1 | 1 | medical item | Pharmacy | Laboratory | pickup stage; target Pharmacy |
| 2026-12-02T17:51:22 | ROUTE_PLANNED | R1 | 1 | medical item | Pharmacy | Laboratory | initial: 4.3 m to Pharmacy (astar, 670 cells expanded) |
| 2026-12-02T17:51:22 | ACCEPTED | R3 | 1 | medical item | Laboratory | Reception | priority 1, authorization 1 |
| 2026-12-02T17:51:33 | PICKED_UP | R1 | 1 | medical item | Pharmacy | Laboratory | medical item collected at Pharmacy |
| 2026-12-02T17:51:33 | ROUTE_PLANNED | R1 | 1 | medical item | Pharmacy | Laboratory | initial: 7.9 m to Laboratory (astar, 2603 cells expanded) |
| 2026-12-02T17:51:40 | ACCEPTED | U1 | 5 | medical item | Emergency | ICU | priority 5, authorization 2 |
| 2026-12-02T17:51:40 | PREEMPTED | R1 | 1 | medical item | Pharmacy | Laboratory | interrupted by U1 (priority 5) |
| 2026-12-02T17:51:40 | STARTED | U1 | 5 | medical item | Emergency | ICU | pickup stage; target Emergency |
| 2026-12-02T17:51:40 | ROUTE_PLANNED | U1 | 5 | medical item | Emergency | ICU | initial: 12.4 m to Emergency (astar, 5526 cells expanded) |
| 2026-12-02T17:51:48 | REPLANNED | U1 | 5 | medical item | Emergency | ICU | route blocked by a static obstacle: 8.6 m to Emergency (astar, 5916 cells expanded) |
| 2026-12-02T17:52:09 | PICKED_UP | U1 | 5 | medical item | Emergency | ICU | medical item collected at Emergency |
| 2026-12-02T17:52:11 | ROUTE_PLANNED | U1 | 5 | medical item | Emergency | ICU | initial: 7.0 m to ICU (astar, 1642 cells expanded) |
| 2026-12-02T17:52:30 | COMPLETED | U1 | 5 | medical item | Emergency | ICU | medical item delivered to ICU |
| 2026-12-02T17:52:31 | RESUMED | R1 | 1 | medical item | Pharmacy | Laboratory | delivery stage; target Laboratory |
| 2026-12-02T17:52:31 | ROUTE_PLANNED | R1 | 1 | medical item | Pharmacy | Laboratory | initial: 14.7 m to Laboratory (astar, 9230 cells expanded) |
| 2026-12-02T17:52:34 | REPLANNED | R1 | 1 | medical item | Pharmacy | Laboratory | a moving obstacle stays on the route: 13.8 m to Laboratory (astar, 5456 cells expanded) |
| 2026-12-02T17:52:38 | REPLANNED | R1 | 1 | medical item | Pharmacy | Laboratory | a moving obstacle stays on the route: 12.6 m to Laboratory (astar, 4652 cells expanded) |
| 2026-12-02T17:52:52 | REPLANNED | R1 | 1 | medical item | Pharmacy | Laboratory | route blocked by a static obstacle: 7.3 m to Laboratory (astar, 3530 cells expanded) |
| 2026-12-02T17:53:09 | COMPLETED | R1 | 1 | medical item | Pharmacy | Laboratory | medical item delivered to Laboratory |
| 2026-12-02T17:53:10 | STARTED | R2 | 1 | medical item | Reception | Ward | pickup stage; target Reception |
| 2026-12-02T17:53:11 | ROUTE_PLANNED | R2 | 1 | medical item | Reception | Ward | initial: 19.7 m to Reception (astar, 20775 cells expanded) |
| 2026-12-02T17:53:25 | REPLANNED | R2 | 1 | medical item | Reception | Ward | a moving obstacle stays on the route: 16.2 m to Reception (astar, 12888 cells expanded) |
| 2026-12-02T17:53:56 | REPLANNED | R2 | 1 | medical item | Reception | Ward | a moving obstacle stays on the route: 4.9 m to Reception (astar, 1506 cells expanded) |
| 2026-12-02T17:54:02 | BLOCKED | R2 | 1 | medical item | Reception | Ward | obstacle in front for 6 s: backing up and replanning |
| 2026-12-02T17:54:05 | REPLANNED | R2 | 1 | medical item | Reception | Ward | recovered from a blocked stop: 4.9 m to Reception (astar, 1206 cells expanded) |
| 2026-12-02T17:54:05 | STUCK | R2 | 1 | medical item | Reception | Ward | no progress for 8 s: backing up and replanning |
| 2026-12-02T17:54:06 | REPLANNED | R2 | 1 | medical item | Reception | Ward | recovered from a blocked stop: 5.0 m to Reception (astar, 1202 cells expanded) |
| 2026-12-02T17:54:10 | REPLANNED | R2 | 1 | medical item | Reception | Ward | a moving obstacle stays on the route: 4.2 m to Reception (astar, 1734 cells expanded) |
| 2026-12-02T17:54:15 | REPLANNED | R2 | 1 | medical item | Reception | Ward | a moving obstacle stays on the route: 3.1 m to Reception (astar, 510 cells expanded) |
| 2026-12-02T17:54:20 | YIELD | R2 | 1 | medical item | Reception | Ward | something came within 0.60 m: stepping away |
| 2026-12-02T17:54:26 | YIELD | R2 | 1 | medical item | Reception | Ward | something came within 0.39 m: stepping away |
| 2026-12-02T17:54:31 | PICKED_UP | R2 | 1 | medical item | Reception | Ward | medical item collected at Reception |
| 2026-12-02T17:54:33 | ROUTE_PLANNED | R2 | 1 | medical item | Reception | Ward | initial: 11.1 m to Ward (astar, 5796 cells expanded) |
| 2026-12-02T17:54:37 | REPLANNED | R2 | 1 | medical item | Reception | Ward | a moving obstacle stays on the route: 9.8 m to Ward (astar, 3250 cells expanded) |
| 2026-12-02T17:54:43 | STUCK | R2 | 1 | medical item | Reception | Ward | no progress for 8 s: backing up and replanning |
| 2026-12-02T17:54:46 | REPLANNED | R2 | 1 | medical item | Reception | Ward | recovered from a blocked stop: 11.1 m to Ward (astar, 5824 cells expanded) |
| 2026-12-02T17:55:11 | COMPLETED | R2 | 1 | medical item | Reception | Ward | medical item delivered to Ward |
| 2026-12-02T17:55:12 | STARTED | R3 | 1 | medical item | Laboratory | Reception | pickup stage; target Laboratory |
| 2026-12-02T17:55:12 | ROUTE_PLANNED | R3 | 1 | medical item | Laboratory | Reception | initial: 11.0 m to Laboratory (astar, 2968 cells expanded) |
| 2026-12-02T17:55:36 | REPLANNED | R3 | 1 | medical item | Laboratory | Reception | a moving obstacle stays on the route: 3.7 m to Laboratory (astar, 327 cells expanded) |
| 2026-12-02T17:55:37 | YIELD | R3 | 1 | medical item | Laboratory | Reception | something came within 0.61 m: stepping away |
| 2026-12-02T17:55:40 | YIELD | R3 | 1 | medical item | Laboratory | Reception | something came within 0.62 m: stepping away |
| 2026-12-02T17:55:53 | REPLANNED | R3 | 1 | medical item | Laboratory | Reception | a moving obstacle stays on the route: 4.8 m to Laboratory (astar, 445 cells expanded) |
| 2026-12-02T17:56:05 | PICKED_UP | R3 | 1 | medical item | Laboratory | Reception | medical item collected at Laboratory |
| 2026-12-02T17:56:08 | ROUTE_PLANNED | R3 | 1 | medical item | Laboratory | Reception | initial: 19.0 m to Reception (astar, 19771 cells expanded) |
| 2026-12-02T17:56:20 | REPLANNED | R3 | 1 | medical item | Laboratory | Reception | a moving obstacle stays on the route: 16.3 m to Reception (astar, 13403 cells expanded) |
| 2026-12-02T17:56:46 | REPLANNED | R3 | 1 | medical item | Laboratory | Reception | a moving obstacle stays on the route: 6.4 m to Reception (astar, 2317 cells expanded) |
| 2026-12-02T17:56:56 | YIELD | R3 | 1 | medical item | Laboratory | Reception | something came within 0.63 m: stepping away |
| 2026-12-02T17:56:57 | REPLANNED | R3 | 1 | medical item | Laboratory | Reception | a moving obstacle stays on the route: 4.2 m to Reception (astar, 670 cells expanded) |
| 2026-12-02T17:57:10 | COMPLETED | R3 | 1 | medical item | Laboratory | Reception | medical item delivered to Reception |
