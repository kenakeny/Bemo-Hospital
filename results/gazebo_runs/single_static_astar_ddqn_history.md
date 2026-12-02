# BEMO Delivery History

Larger priority numbers are more urgent. This file is append-only.

| Time | Event | Task | Priority | Payload | Pickup | Destination | Detail |
|---|---|---|---:|---|---|---|---|
| 2026-12-02T18:03:09 | ACCEPTED | S1 | 2 | medical item | Pharmacy | Ward | priority 2, authorization 1 |
| 2026-12-02T18:03:09 | ACCEPTED | S2 | 1 | medical item | Laboratory | Reception | priority 1, authorization 1 |
| 2026-12-02T18:03:09 | ACCEPTED | S3 | 1 | medical item | Pharmacy | Emergency | priority 1, authorization 1 |
| 2026-12-02T18:03:09 | STARTED | S1 | 2 | medical item | Pharmacy | Ward | pickup stage; target Pharmacy |
| 2026-12-02T18:03:09 | ROUTE_PLANNED | S1 | 2 | medical item | Pharmacy | Ward | initial: 4.3 m to Pharmacy (astar, 670 cells expanded) |
| 2026-12-02T18:03:19 | PICKED_UP | S1 | 2 | medical item | Pharmacy | Ward | medical item collected at Pharmacy |
| 2026-12-02T18:03:21 | ROUTE_PLANNED | S1 | 2 | medical item | Pharmacy | Ward | initial: 7.1 m to Ward (astar, 2341 cells expanded) |
| 2026-12-02T18:03:26 | REPLANNED | S1 | 2 | medical item | Pharmacy | Ward | route blocked by a static obstacle: 7.9 m to Ward (astar, 5703 cells expanded) |
| 2026-12-02T18:03:29 | STUCK | S1 | 2 | medical item | Pharmacy | Ward | no progress for 8 s: backing up and replanning |
| 2026-12-02T18:03:31 | NO_ROUTE | S1 | 2 | medical item | Pharmacy | Ward | no route around the obstacle yet; waiting |
| 2026-12-02T18:03:33 | ROUTE_PLANNED | S1 | 2 | medical item | Pharmacy | Ward | initial: 22.3 m to Ward (astar, 26737 cells expanded) (squeezing between obstacles) |
| 2026-12-02T18:03:40 | REPLANNED | S1 | 2 | medical item | Pharmacy | Ward | route blocked by a static obstacle: 20.0 m to Ward (astar, 14123 cells expanded) |
| 2026-12-02T18:03:44 | REPLANNED | S1 | 2 | medical item | Pharmacy | Ward | a moving obstacle stays on the route: 4.4 m to Ward (astar, 2048 cells expanded) |
| 2026-12-02T18:03:57 | COMPLETED | S1 | 2 | medical item | Pharmacy | Ward | medical item delivered to Ward |
| 2026-12-02T18:03:58 | STARTED | S2 | 1 | medical item | Laboratory | Reception | pickup stage; target Laboratory |
| 2026-12-02T18:03:58 | ROUTE_PLANNED | S2 | 1 | medical item | Laboratory | Reception | initial: 10.8 m to Laboratory (astar, 2204 cells expanded) |
| 2026-12-02T18:04:04 | REPLANNED | S2 | 1 | medical item | Laboratory | Reception | a moving obstacle stays on the route: 11.2 m to Laboratory (astar, 2563 cells expanded) |
| 2026-12-02T18:04:10 | STUCK | S2 | 1 | medical item | Laboratory | Reception | no progress for 8 s: backing up and replanning |
| 2026-12-02T18:04:11 | SCAN_INVALID | S2 | 1 | medical item | Laboratory | Reception | front scan missing, invalid, or stale |
| 2026-12-02T18:04:13 | REPLANNED | S2 | 1 | medical item | Laboratory | Reception | recovered from a blocked stop: 11.2 m to Laboratory (astar, 2449 cells expanded) |
| 2026-12-02T18:04:42 | PICKED_UP | S2 | 1 | medical item | Laboratory | Reception | medical item collected at Laboratory |
| 2026-12-02T18:04:44 | ROUTE_PLANNED | S2 | 1 | medical item | Laboratory | Reception | initial: 7.8 m to Reception (astar, 2934 cells expanded) |
| 2026-12-02T18:04:50 | REPLANNED | S2 | 1 | medical item | Laboratory | Reception | route blocked by a static obstacle: 8.4 m to Reception (astar, 4931 cells expanded) |
| 2026-12-02T18:04:57 | REPLANNED | S2 | 1 | medical item | Laboratory | Reception | a moving obstacle stays on the route: 5.0 m to Reception (astar, 1160 cells expanded) |
| 2026-12-02T18:05:12 | COMPLETED | S2 | 1 | medical item | Laboratory | Reception | medical item delivered to Reception |
| 2026-12-02T18:05:13 | STARTED | S3 | 1 | medical item | Pharmacy | Emergency | pickup stage; target Pharmacy |
| 2026-12-02T18:05:13 | ROUTE_PLANNED | S3 | 1 | medical item | Pharmacy | Emergency | initial: 13.6 m to Pharmacy (astar, 6239 cells expanded) |
| 2026-12-02T18:05:18 | REPLANNED | S3 | 1 | medical item | Pharmacy | Emergency | a moving obstacle stays on the route: 15.7 m to Pharmacy (astar, 11260 cells expanded) |
| 2026-12-02T18:05:43 | REPLANNED | S3 | 1 | medical item | Pharmacy | Emergency | a moving obstacle stays on the route: 7.8 m to Pharmacy (astar, 5141 cells expanded) |
| 2026-12-02T18:05:50 | REPLANNED | S3 | 1 | medical item | Pharmacy | Emergency | a moving obstacle stays on the route: 6.8 m to Pharmacy (astar, 2849 cells expanded) |
| 2026-12-02T18:05:54 | BLOCKED | S3 | 1 | medical item | Pharmacy | Emergency | obstacle in front for 6 s: backing up and replanning |
| 2026-12-02T18:05:57 | REPLANNED | S3 | 1 | medical item | Pharmacy | Emergency | recovered from a blocked stop: 7.0 m to Pharmacy (astar, 3502 cells expanded) |
| 2026-12-02T18:05:57 | STUCK | S3 | 1 | medical item | Pharmacy | Emergency | no progress for 8 s: backing up and replanning |
| 2026-12-02T18:06:00 | REPLANNED | S3 | 1 | medical item | Pharmacy | Emergency | recovered from a blocked stop: 7.1 m to Pharmacy (astar, 3800 cells expanded) |
| 2026-12-02T18:06:09 | REPLANNED | S3 | 1 | medical item | Pharmacy | Emergency | a moving obstacle stays on the route: 3.6 m to Pharmacy (astar, 415 cells expanded) |
| 2026-12-02T18:06:11 | REPLANNED | S3 | 1 | medical item | Pharmacy | Emergency | route blocked by a static obstacle: 5.6 m to Pharmacy (astar, 3732 cells expanded) |
| 2026-12-02T18:06:27 | PICKED_UP | S3 | 1 | medical item | Pharmacy | Emergency | medical item collected at Pharmacy |
| 2026-12-02T18:06:30 | ROUTE_PLANNED | S3 | 1 | medical item | Pharmacy | Emergency | initial: 15.0 m to Emergency (astar, 15872 cells expanded) |
| 2026-12-02T18:06:37 | REPLANNED | S3 | 1 | medical item | Pharmacy | Emergency | a moving obstacle stays on the route: 11.7 m to Emergency (astar, 8538 cells expanded) |
| 2026-12-02T18:06:55 | REPLANNED | S3 | 1 | medical item | Pharmacy | Emergency | a moving obstacle stays on the route: 5.6 m to Emergency (astar, 975 cells expanded) |
| 2026-12-02T18:07:13 | COMPLETED | S3 | 1 | medical item | Pharmacy | Emergency | medical item delivered to Emergency |
