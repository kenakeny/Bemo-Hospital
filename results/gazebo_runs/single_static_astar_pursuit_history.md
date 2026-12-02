# BEMO Delivery History

Larger priority numbers are more urgent. This file is append-only.

| Time | Event | Task | Priority | Payload | Pickup | Destination | Detail |
|---|---|---|---:|---|---|---|---|
| 2026-12-02T11:44:21 | ACCEPTED | S1 | 2 | medical item | Pharmacy | Ward | priority 2, authorization 1 |
| 2026-12-02T11:44:21 | ACCEPTED | S2 | 1 | medical item | Laboratory | Reception | priority 1, authorization 1 |
| 2026-12-02T11:44:21 | ACCEPTED | S3 | 1 | medical item | Pharmacy | Emergency | priority 1, authorization 1 |
| 2026-12-02T11:44:21 | STARTED | S1 | 2 | medical item | Pharmacy | Ward | pickup stage; target Pharmacy |
| 2026-12-02T11:44:21 | ROUTE_PLANNED | S1 | 2 | medical item | Pharmacy | Ward | initial: 4.3 m to Pharmacy (astar, 670 cells expanded) |
| 2026-12-02T11:44:33 | PICKED_UP | S1 | 2 | medical item | Pharmacy | Ward | medical item collected at Pharmacy |
| 2026-12-02T11:44:35 | ROUTE_PLANNED | S1 | 2 | medical item | Pharmacy | Ward | initial: 6.6 m to Ward (astar, 1245 cells expanded) |
| 2026-12-02T11:44:52 | REPLANNED | S1 | 2 | medical item | Pharmacy | Ward | a moving obstacle stays on the route: 4.2 m to Ward (astar, 842 cells expanded) |
| 2026-12-02T11:44:57 | BLOCKED | S1 | 2 | medical item | Pharmacy | Ward | obstacle in front for 6 s: backing up and replanning |
| 2026-12-02T11:45:00 | REPLANNED | S1 | 2 | medical item | Pharmacy | Ward | recovered from a blocked stop: 4.4 m to Ward (astar, 992 cells expanded) |
| 2026-12-02T11:45:00 | STUCK | S1 | 2 | medical item | Pharmacy | Ward | no progress for 8 s: backing up and replanning |
| 2026-12-02T11:45:02 | REPLANNED | S1 | 2 | medical item | Pharmacy | Ward | recovered from a blocked stop: 4.6 m to Ward (astar, 1010 cells expanded) |
| 2026-12-02T11:45:15 | COMPLETED | S1 | 2 | medical item | Pharmacy | Ward | medical item delivered to Ward |
| 2026-12-02T11:45:16 | STARTED | S2 | 1 | medical item | Laboratory | Reception | pickup stage; target Laboratory |
| 2026-12-02T11:45:17 | ROUTE_PLANNED | S2 | 1 | medical item | Laboratory | Reception | initial: 10.6 m to Laboratory (astar, 1854 cells expanded) |
| 2026-12-02T11:45:56 | PICKED_UP | S2 | 1 | medical item | Laboratory | Reception | medical item collected at Laboratory |
| 2026-12-02T11:45:58 | ROUTE_PLANNED | S2 | 1 | medical item | Laboratory | Reception | initial: 7.5 m to Reception (astar, 2882 cells expanded) |
| 2026-12-02T11:46:28 | COMPLETED | S2 | 1 | medical item | Laboratory | Reception | medical item delivered to Reception |
| 2026-12-02T11:46:29 | STARTED | S3 | 1 | medical item | Pharmacy | Emergency | pickup stage; target Pharmacy |
| 2026-12-02T11:46:29 | ROUTE_PLANNED | S3 | 1 | medical item | Pharmacy | Emergency | initial: 13.4 m to Pharmacy (astar, 5820 cells expanded) |
| 2026-12-02T11:46:43 | REPLANNED | S3 | 1 | medical item | Pharmacy | Emergency | route blocked by a static obstacle: 11.0 m to Pharmacy (astar, 3096 cells expanded) |
| 2026-12-02T11:47:15 | PICKED_UP | S3 | 1 | medical item | Pharmacy | Emergency | medical item collected at Pharmacy |
| 2026-12-02T11:47:18 | ROUTE_PLANNED | S3 | 1 | medical item | Pharmacy | Emergency | initial: 13.9 m to Emergency (astar, 6422 cells expanded) |
| 2026-12-02T11:47:58 | COMPLETED | S3 | 1 | medical item | Pharmacy | Emergency | medical item delivered to Emergency |
