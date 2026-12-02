# BEMO Delivery History

Larger priority numbers are more urgent. This file is append-only.

| Time | Event | Task | Priority | Payload | Pickup | Destination | Detail |
|---|---|---|---:|---|---|---|---|
| 2026-12-02T18:11:32 | ACCEPTED | D1 | 2 | medical item | Pharmacy | Ward | priority 2, authorization 1 |
| 2026-12-02T18:11:32 | ACCEPTED | D2 | 1 | medical item | Laboratory | Reception | priority 1, authorization 1 |
| 2026-12-02T18:11:32 | ACCEPTED | D3 | 1 | medical item | Pharmacy | Emergency | priority 1, authorization 1 |
| 2026-12-02T18:11:32 | STARTED | D1 | 2 | medical item | Pharmacy | Ward | pickup stage; target Pharmacy |
| 2026-12-02T18:11:32 | ROUTE_PLANNED | D1 | 2 | medical item | Pharmacy | Ward | initial: 4.3 m to Pharmacy (astar, 670 cells expanded) |
| 2026-12-02T18:11:36 | REPLANNED | D1 | 2 | medical item | Pharmacy | Ward | a moving obstacle stays on the route: 3.8 m to Pharmacy (astar, 863 cells expanded) |
| 2026-12-02T18:11:44 | PICKED_UP | D1 | 2 | medical item | Pharmacy | Ward | medical item collected at Pharmacy |
| 2026-12-02T18:11:46 | ROUTE_PLANNED | D1 | 2 | medical item | Pharmacy | Ward | initial: 6.4 m to Ward (astar, 1071 cells expanded) |
| 2026-12-02T18:12:08 | COMPLETED | D1 | 2 | medical item | Pharmacy | Ward | medical item delivered to Ward |
| 2026-12-02T18:12:09 | STARTED | D2 | 1 | medical item | Laboratory | Reception | pickup stage; target Laboratory |
| 2026-12-02T18:12:09 | ROUTE_PLANNED | D2 | 1 | medical item | Laboratory | Reception | initial: 10.9 m to Laboratory (astar, 4019 cells expanded) |
| 2026-12-02T18:12:16 | REPLANNED | D2 | 1 | medical item | Laboratory | Reception | route blocked by a static obstacle: 11.5 m to Laboratory (astar, 9693 cells expanded) |
| 2026-12-02T18:12:20 | REPLANNED | D2 | 1 | medical item | Laboratory | Reception | a moving obstacle stays on the route: 10.5 m to Laboratory (astar, 2851 cells expanded) |
| 2026-12-02T18:12:34 | REPLANNED | D2 | 1 | medical item | Laboratory | Reception | a moving obstacle stays on the route: 4.8 m to Laboratory (astar, 412 cells expanded) |
| 2026-12-02T18:12:37 | YIELD | D2 | 1 | medical item | Laboratory | Reception | something came within 0.58 m: stepping away |
| 2026-12-02T18:12:42 | YIELD | D2 | 1 | medical item | Laboratory | Reception | something came within 0.49 m: stepping away |
| 2026-12-02T18:12:47 | REPLANNED | D2 | 1 | medical item | Laboratory | Reception | a moving obstacle stays on the route: 8.5 m to Laboratory (astar, 3090 cells expanded) |
| 2026-12-02T18:12:54 | REPLANNED | D2 | 1 | medical item | Laboratory | Reception | a moving obstacle stays on the route: 5.6 m to Laboratory (astar, 1242 cells expanded) |
| 2026-12-02T18:12:58 | REPLANNED | D2 | 1 | medical item | Laboratory | Reception | a moving obstacle stays on the route: 5.1 m to Laboratory (astar, 1036 cells expanded) |
| 2026-12-02T18:13:11 | PICKED_UP | D2 | 1 | medical item | Laboratory | Reception | medical item collected at Laboratory |
| 2026-12-02T18:13:13 | ROUTE_PLANNED | D2 | 1 | medical item | Laboratory | Reception | initial: 7.5 m to Reception (astar, 3668 cells expanded) |
| 2026-12-02T18:13:21 | STUCK | D2 | 1 | medical item | Laboratory | Reception | no progress for 8 s: backing up and replanning |
| 2026-12-02T18:13:24 | REPLANNED | D2 | 1 | medical item | Laboratory | Reception | recovered from a blocked stop: 19.5 m to Reception (astar, 16594 cells expanded) |
| 2026-12-02T18:13:29 | STUCK | D2 | 1 | medical item | Laboratory | Reception | no progress for 8 s: backing up and replanning |
| 2026-12-02T18:13:30 | RECOVER_STOPPED | D2 | 1 | medical item | Laboratory | Reception | rear blocked or rear scan unavailable during recovery |
| 2026-12-02T18:13:30 | REPLANNED | D2 | 1 | medical item | Laboratory | Reception | rear blocked or rear scan unavailable during recovery: 19.3 m to Reception (astar, 15539 cells expanded) |
| 2026-12-02T18:13:54 | REPLANNED | D2 | 1 | medical item | Laboratory | Reception | a moving obstacle stays on the route: 9.1 m to Reception (astar, 4171 cells expanded) |
| 2026-12-02T18:14:03 | STUCK | D2 | 1 | medical item | Laboratory | Reception | no progress for 8 s: backing up and replanning |
| 2026-12-02T18:14:05 | REPLANNED | D2 | 1 | medical item | Laboratory | Reception | recovered from a blocked stop: 11.6 m to Reception (astar, 7959 cells expanded) |
| 2026-12-02T18:14:30 | REPLANNED | D2 | 1 | medical item | Laboratory | Reception | a moving obstacle stays on the route: 5.1 m to Reception (astar, 1081 cells expanded) |
| 2026-12-02T18:14:34 | REPLANNED | D2 | 1 | medical item | Laboratory | Reception | route blocked by a static obstacle: 3.5 m to Reception (astar, 621 cells expanded) |
| 2026-12-02T18:14:38 | YIELD | D2 | 1 | medical item | Laboratory | Reception | something came within 0.63 m: stepping away |
| 2026-12-02T18:14:39 | REPLANNED | D2 | 1 | medical item | Laboratory | Reception | a moving obstacle stays on the route: 4.1 m to Reception (astar, 533 cells expanded) |
| 2026-12-02T18:14:43 | REPLANNED | D2 | 1 | medical item | Laboratory | Reception | a moving obstacle stays on the route: 3.8 m to Reception (astar, 346 cells expanded) |
| 2026-12-02T18:14:55 | COMPLETED | D2 | 1 | medical item | Laboratory | Reception | medical item delivered to Reception |
| 2026-12-02T18:14:56 | STARTED | D3 | 1 | medical item | Pharmacy | Emergency | pickup stage; target Pharmacy |
| 2026-12-02T18:14:56 | ROUTE_PLANNED | D3 | 1 | medical item | Pharmacy | Emergency | initial: 13.8 m to Pharmacy (astar, 5746 cells expanded) |
| 2026-12-02T18:15:02 | REPLANNED | D3 | 1 | medical item | Pharmacy | Emergency | a moving obstacle stays on the route: 17.5 m to Pharmacy (astar, 11634 cells expanded) |
| 2026-12-02T18:15:06 | REPLANNED | D3 | 1 | medical item | Pharmacy | Emergency | a moving obstacle stays on the route: 16.6 m to Pharmacy (astar, 10777 cells expanded) |
| 2026-12-02T18:15:17 | REPLANNED | D3 | 1 | medical item | Pharmacy | Emergency | a moving obstacle stays on the route: 19.0 m to Pharmacy (astar, 19358 cells expanded) |
| 2026-12-02T18:15:20 | YIELD | D3 | 1 | medical item | Pharmacy | Emergency | something came within 0.59 m: stepping away |
| 2026-12-02T18:15:21 | REPLANNED | D3 | 1 | medical item | Pharmacy | Emergency | a moving obstacle stays on the route: 13.0 m to Pharmacy (astar, 8552 cells expanded) |
| 2026-12-02T18:15:25 | REPLANNED | D3 | 1 | medical item | Pharmacy | Emergency | a moving obstacle stays on the route: 13.0 m to Pharmacy (astar, 3138 cells expanded) |
| 2026-12-02T18:15:55 | REPLANNED | D3 | 1 | medical item | Pharmacy | Emergency | route blocked by a static obstacle: 3.8 m to Pharmacy (astar, 2227 cells expanded) |
| 2026-12-02T18:16:01 | YIELD | D3 | 1 | medical item | Pharmacy | Emergency | something came within 0.59 m: stepping away |
| 2026-12-02T18:16:03 | PICKED_UP | D3 | 1 | medical item | Pharmacy | Emergency | medical item collected at Pharmacy |
| 2026-12-02T18:16:05 | ROUTE_PLANNED | D3 | 1 | medical item | Pharmacy | Emergency | initial: 13.6 m to Emergency (astar, 3859 cells expanded) |
| 2026-12-02T18:16:07 | REPLANNED | D3 | 1 | medical item | Pharmacy | Emergency | route blocked by a static obstacle: 14.3 m to Emergency (astar, 8161 cells expanded) |
| 2026-12-02T18:16:27 | REPLANNED | D3 | 1 | medical item | Pharmacy | Emergency | a moving obstacle stays on the route: 5.8 m to Emergency (astar, 3728 cells expanded) |
| 2026-12-02T18:16:43 | COMPLETED | D3 | 1 | medical item | Pharmacy | Emergency | medical item delivered to Emergency |
