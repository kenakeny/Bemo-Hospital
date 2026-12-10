# BEMO Delivery History

Larger priority numbers are more urgent. This file is append-only.

| Time | Event | Task | Priority | Payload | Pickup | Destination | Detail |
|---|---|---|---:|---|---|---|---|
| 2026-12-08T18:09:55 | ACCEPTED | R1 | 1 | medical item | Pharmacy | Laboratory | priority 1, authorization 1 |
| 2026-12-08T18:09:55 | ACCEPTED | R2 | 1 | medical item | Reception | Ward | priority 1, authorization 1 |
| 2026-12-08T18:09:55 | ACCEPTED | R3 | 1 | medical item | Laboratory | Reception | priority 1, authorization 1 |
| 2026-12-08T18:09:55 | STARTED | R1 | 1 | medical item | Pharmacy | Laboratory | pickup stage; target Pharmacy |
| 2026-12-08T18:09:55 | ROUTE_PLANNED | R1 | 1 | medical item | Pharmacy | Laboratory | initial: 4.3 m to Pharmacy (dijkstra, 4789 cells expanded) |
| 2026-12-08T18:10:08 | PICKED_UP | R1 | 1 | medical item | Pharmacy | Laboratory | medical item collected at Pharmacy |
| 2026-12-08T18:10:11 | ROUTE_PLANNED | R1 | 1 | medical item | Pharmacy | Laboratory | initial: 8.0 m to Laboratory (dijkstra, 18914 cells expanded) |
| 2026-12-08T18:10:16 | ACCEPTED | U1 | 5 | medical item | Emergency | ICU | priority 5, authorization 2 |
| 2026-12-08T18:10:16 | PREEMPTED | R1 | 1 | medical item | Pharmacy | Laboratory | interrupted by U1 (priority 5) |
| 2026-12-08T18:10:16 | STARTED | U1 | 5 | medical item | Emergency | ICU | pickup stage; target Emergency |
| 2026-12-08T18:10:16 | ROUTE_PLANNED | U1 | 5 | medical item | Emergency | ICU | initial: 12.6 m to Emergency (dijkstra, 34322 cells expanded) |
| 2026-12-08T18:10:55 | PICKED_UP | U1 | 5 | medical item | Emergency | ICU | medical item collected at Emergency |
| 2026-12-08T18:10:58 | ROUTE_PLANNED | U1 | 5 | medical item | Emergency | ICU | initial: 6.9 m to ICU (dijkstra, 12638 cells expanded) |
| 2026-12-08T18:11:19 | COMPLETED | U1 | 5 | medical item | Emergency | ICU | medical item delivered to ICU |
| 2026-12-08T18:11:20 | RESUMED | R1 | 1 | medical item | Pharmacy | Laboratory | delivery stage; target Laboratory |
| 2026-12-08T18:11:20 | ROUTE_PLANNED | R1 | 1 | medical item | Pharmacy | Laboratory | initial: 14.6 m to Laboratory (dijkstra, 21657 cells expanded) |
| 2026-12-08T18:11:25 | REPLANNED | R1 | 1 | medical item | Pharmacy | Laboratory | route blocked by a static obstacle: 13.4 m to Laboratory (dijkstra, 19173 cells expanded) |
| 2026-12-08T18:12:10 | COMPLETED | R1 | 1 | medical item | Pharmacy | Laboratory | medical item delivered to Laboratory |
| 2026-12-08T18:12:11 | STARTED | R2 | 1 | medical item | Reception | Ward | pickup stage; target Reception |
| 2026-12-08T18:12:11 | ROUTE_PLANNED | R2 | 1 | medical item | Reception | Ward | initial: 7.9 m to Reception (dijkstra, 24031 cells expanded) |
| 2026-12-08T18:12:40 | PICKED_UP | R2 | 1 | medical item | Reception | Ward | medical item collected at Reception |
| 2026-12-08T18:12:42 | ROUTE_PLANNED | R2 | 1 | medical item | Reception | Ward | initial: 9.2 m to Ward (dijkstra, 16199 cells expanded) |
| 2026-12-08T18:12:45 | REPLANNED | R2 | 1 | medical item | Reception | Ward | a moving obstacle stays on the route: 9.0 m to Ward (dijkstra, 14215 cells expanded) |
| 2026-12-08T18:12:50 | REPLANNED | R2 | 1 | medical item | Reception | Ward | a moving obstacle stays on the route: 10.6 m to Ward (dijkstra, 15081 cells expanded) |
| 2026-12-08T18:12:58 | REPLANNED | R2 | 1 | medical item | Reception | Ward | a moving obstacle stays on the route: 8.5 m to Ward (dijkstra, 9057 cells expanded) |
| 2026-12-08T18:13:01 | YIELD | R2 | 1 | medical item | Reception | Ward | something came within 0.61 m: stepping away |
| 2026-12-08T18:13:29 | COMPLETED | R2 | 1 | medical item | Reception | Ward | medical item delivered to Ward |
| 2026-12-08T18:13:30 | STARTED | R3 | 1 | medical item | Laboratory | Reception | pickup stage; target Laboratory |
| 2026-12-08T18:13:31 | ROUTE_PLANNED | R3 | 1 | medical item | Laboratory | Reception | initial: 17.3 m to Laboratory (dijkstra, 28774 cells expanded) |
| 2026-12-08T18:14:31 | PICKED_UP | R3 | 1 | medical item | Laboratory | Reception | medical item collected at Laboratory |
| 2026-12-08T18:14:33 | ROUTE_PLANNED | R3 | 1 | medical item | Laboratory | Reception | initial: 8.7 m to Reception (dijkstra, 28270 cells expanded) |
| 2026-12-08T18:14:36 | REPLANNED | R3 | 1 | medical item | Laboratory | Reception | a moving obstacle stays on the route: 7.8 m to Reception (dijkstra, 24243 cells expanded) |
| 2026-12-08T18:15:03 | COMPLETED | R3 | 1 | medical item | Laboratory | Reception | medical item delivered to Reception |
