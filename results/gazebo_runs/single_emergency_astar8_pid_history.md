# BEMO Delivery History

Larger priority numbers are more urgent. This file is append-only.

| Time | Event | Task | Priority | Payload | Pickup | Destination | Detail |
|---|---|---|---:|---|---|---|---|
| 2026-12-02T19:58:53 | ACCEPTED | R1 | 1 | medical item | Pharmacy | Laboratory | priority 1, authorization 1 |
| 2026-12-02T19:58:53 | ACCEPTED | R2 | 1 | medical item | Reception | Ward | priority 1, authorization 1 |
| 2026-12-02T19:58:53 | ACCEPTED | R3 | 1 | medical item | Laboratory | Reception | priority 1, authorization 1 |
| 2026-12-02T19:58:53 | STARTED | R1 | 1 | medical item | Pharmacy | Laboratory | pickup stage; target Pharmacy |
| 2026-12-02T19:58:53 | ROUTE_PLANNED | R1 | 1 | medical item | Pharmacy | Laboratory | initial: 3.6 m to Pharmacy (astar8, 430 cells expanded) |
| 2026-12-02T19:59:03 | PICKED_UP | R1 | 1 | medical item | Pharmacy | Laboratory | medical item collected at Pharmacy |
| 2026-12-02T19:59:05 | ROUTE_PLANNED | R1 | 1 | medical item | Pharmacy | Laboratory | initial: 6.8 m to Laboratory (astar8, 2331 cells expanded) |
| 2026-12-02T19:59:12 | ACCEPTED | U1 | 5 | medical item | Emergency | ICU | priority 5, authorization 2 |
| 2026-12-02T19:59:12 | PREEMPTED | R1 | 1 | medical item | Pharmacy | Laboratory | interrupted by U1 (priority 5) |
| 2026-12-02T19:59:12 | STARTED | U1 | 5 | medical item | Emergency | ICU | pickup stage; target Emergency |
| 2026-12-02T19:59:12 | ROUTE_PLANNED | U1 | 5 | medical item | Emergency | ICU | initial: 11.2 m to Emergency (astar8, 6114 cells expanded) |
| 2026-12-02T19:59:21 | REPLANNED | U1 | 5 | medical item | Emergency | ICU | route blocked by a static obstacle: 8.3 m to Emergency (astar8, 4871 cells expanded) |
| 2026-12-02T19:59:44 | PICKED_UP | U1 | 5 | medical item | Emergency | ICU | medical item collected at Emergency |
| 2026-12-02T19:59:46 | ROUTE_PLANNED | U1 | 5 | medical item | Emergency | ICU | initial: 6.4 m to ICU (astar8, 1552 cells expanded) |
| 2026-12-02T20:00:03 | COMPLETED | U1 | 5 | medical item | Emergency | ICU | medical item delivered to ICU |
| 2026-12-02T20:00:04 | RESUMED | R1 | 1 | medical item | Pharmacy | Laboratory | delivery stage; target Laboratory |
| 2026-12-02T20:00:04 | ROUTE_PLANNED | R1 | 1 | medical item | Pharmacy | Laboratory | initial: 13.4 m to Laboratory (astar8, 15561 cells expanded) |
| 2026-12-02T20:00:07 | REPLANNED | R1 | 1 | medical item | Pharmacy | Laboratory | a moving obstacle stays on the route: 12.7 m to Laboratory (astar8, 4555 cells expanded) |
| 2026-12-02T20:00:43 | COMPLETED | R1 | 1 | medical item | Pharmacy | Laboratory | medical item delivered to Laboratory |
| 2026-12-02T20:00:44 | STARTED | R2 | 1 | medical item | Reception | Ward | pickup stage; target Reception |
| 2026-12-02T20:00:44 | ROUTE_PLANNED | R2 | 1 | medical item | Reception | Ward | initial: 7.0 m to Reception (astar8, 3922 cells expanded) |
| 2026-12-02T20:00:49 | REPLANNED | R2 | 1 | medical item | Reception | Ward | a moving obstacle stays on the route: 5.9 m to Reception (astar8, 2695 cells expanded) |
| 2026-12-02T20:00:51 | REPLANNED | R2 | 1 | medical item | Reception | Ward | route blocked by a static obstacle: 14.6 m to Reception (astar8, 15010 cells expanded) |
| 2026-12-02T20:01:14 | REPLANNED | R2 | 1 | medical item | Reception | Ward | a moving obstacle stays on the route: 6.0 m to Reception (astar8, 2407 cells expanded) |
| 2026-12-02T20:01:20 | REPLANNED | R2 | 1 | medical item | Reception | Ward | a moving obstacle stays on the route: 5.3 m to Reception (astar8, 2859 cells expanded) |
| 2026-12-02T20:01:35 | PICKED_UP | R2 | 1 | medical item | Reception | Ward | medical item collected at Reception |
| 2026-12-02T20:01:37 | ROUTE_PLANNED | R2 | 1 | medical item | Reception | Ward | initial: 9.3 m to Ward (astar8, 4568 cells expanded) |
| 2026-12-02T20:01:42 | REPLANNED | R2 | 1 | medical item | Reception | Ward | a moving obstacle stays on the route: 8.5 m to Ward (astar8, 2377 cells expanded) |
| 2026-12-02T20:02:11 | COMPLETED | R2 | 1 | medical item | Reception | Ward | medical item delivered to Ward |
| 2026-12-02T20:02:12 | STARTED | R3 | 1 | medical item | Laboratory | Reception | pickup stage; target Laboratory |
| 2026-12-02T20:02:12 | ROUTE_PLANNED | R3 | 1 | medical item | Laboratory | Reception | initial: 10.3 m to Laboratory (astar8, 7541 cells expanded) |
| 2026-12-02T20:02:42 | PICKED_UP | R3 | 1 | medical item | Laboratory | Reception | medical item collected at Laboratory |
| 2026-12-02T20:02:45 | ROUTE_PLANNED | R3 | 1 | medical item | Laboratory | Reception | initial: 16.2 m to Reception (astar8, 22819 cells expanded) |
| 2026-12-02T20:02:48 | REPLANNED | R3 | 1 | medical item | Laboratory | Reception | route blocked by a static obstacle: 16.8 m to Reception (astar8, 18776 cells expanded) |
| 2026-12-02T20:03:20 | REPLANNED | R3 | 1 | medical item | Laboratory | Reception | route blocked by a static obstacle: 7.7 m to Reception (astar8, 6744 cells expanded) |
| 2026-12-02T20:03:26 | REPLANNED | R3 | 1 | medical item | Laboratory | Reception | a moving obstacle stays on the route: 3.5 m to Reception (astar8, 1351 cells expanded) |
| 2026-12-02T20:03:30 | REPLANNED | R3 | 1 | medical item | Laboratory | Reception | a moving obstacle stays on the route: 2.9 m to Reception (astar8, 885 cells expanded) |
| 2026-12-02T20:03:31 | YIELD | R3 | 1 | medical item | Laboratory | Reception | something came within 0.60 m: stepping away |
| 2026-12-02T20:03:38 | YIELD | R3 | 1 | medical item | Laboratory | Reception | something came within 0.62 m: stepping away |
| 2026-12-02T20:03:50 | COMPLETED | R3 | 1 | medical item | Laboratory | Reception | medical item delivered to Reception |
