# BEMO Delivery History

Larger priority numbers are more urgent. This file is append-only.

| Time | Event | Task | Priority | Payload | Pickup | Destination | Detail |
|---|---|---|---:|---|---|---|---|
| 2026-12-02T15:08:52 | ACCEPTED | D1 | 2 | medical item | Pharmacy | Ward | priority 2, authorization 1 |
| 2026-12-02T15:08:52 | ACCEPTED | D2 | 1 | medical item | Laboratory | Reception | priority 1, authorization 1 |
| 2026-12-02T15:08:52 | ACCEPTED | D3 | 1 | medical item | Pharmacy | Emergency | priority 1, authorization 1 |
| 2026-12-02T15:08:52 | STARTED | D1 | 2 | medical item | Pharmacy | Ward | pickup stage; target Pharmacy |
| 2026-12-02T15:08:52 | ROUTE_PLANNED | D1 | 2 | medical item | Pharmacy | Ward | initial: 4.3 m to Pharmacy (astar, 670 cells expanded) |
| 2026-12-02T15:09:04 | PICKED_UP | D1 | 2 | medical item | Pharmacy | Ward | medical item collected at Pharmacy |
| 2026-12-02T15:09:06 | ROUTE_PLANNED | D1 | 2 | medical item | Pharmacy | Ward | initial: 7.3 m to Ward (astar, 4090 cells expanded) |
| 2026-12-02T15:09:27 | COMPLETED | D1 | 2 | medical item | Pharmacy | Ward | medical item delivered to Ward |
| 2026-12-02T15:09:28 | STARTED | D2 | 1 | medical item | Laboratory | Reception | pickup stage; target Laboratory |
| 2026-12-02T15:09:28 | ROUTE_PLANNED | D2 | 1 | medical item | Laboratory | Reception | initial: 13.8 m to Laboratory (astar, 13254 cells expanded) |
| 2026-12-02T15:09:49 | BLOCKED | D2 | 1 | medical item | Laboratory | Reception | obstacle in front for 6 s: backing up and replanning |
| 2026-12-02T15:09:52 | REPLANNED | D2 | 1 | medical item | Laboratory | Reception | recovered from a blocked stop: 8.6 m to Laboratory (astar, 3235 cells expanded) |
| 2026-12-02T15:09:52 | STUCK | D2 | 1 | medical item | Laboratory | Reception | no progress for 8 s: backing up and replanning |
| 2026-12-02T15:09:54 | REPLANNED | D2 | 1 | medical item | Laboratory | Reception | recovered from a blocked stop: 9.6 m to Laboratory (astar, 5094 cells expanded) |
| 2026-12-02T15:10:00 | STUCK | D2 | 1 | medical item | Laboratory | Reception | no progress for 8 s: backing up and replanning |
| 2026-12-02T15:10:03 | REPLANNED | D2 | 1 | medical item | Laboratory | Reception | recovered from a blocked stop: 9.7 m to Laboratory (astar, 4315 cells expanded) |
| 2026-12-02T15:10:06 | YIELD | D2 | 1 | medical item | Laboratory | Reception | something came within 0.64 m: stepping away |
| 2026-12-02T15:10:07 | REPLANNED | D2 | 1 | medical item | Laboratory | Reception | a moving obstacle stays on the route: 9.6 m to Laboratory (astar, 5054 cells expanded) |
| 2026-12-02T15:10:27 | PICKED_UP | D2 | 1 | medical item | Laboratory | Reception | medical item collected at Laboratory |
| 2026-12-02T15:10:29 | ROUTE_PLANNED | D2 | 1 | medical item | Laboratory | Reception | initial: 7.9 m to Reception (astar, 4866 cells expanded) |
| 2026-12-02T15:10:52 | COMPLETED | D2 | 1 | medical item | Laboratory | Reception | medical item delivered to Reception |
| 2026-12-02T15:10:53 | STARTED | D3 | 1 | medical item | Pharmacy | Emergency | pickup stage; target Pharmacy |
| 2026-12-02T15:10:53 | ROUTE_PLANNED | D3 | 1 | medical item | Pharmacy | Emergency | initial: 13.6 m to Pharmacy (astar, 5971 cells expanded) |
| 2026-12-02T15:11:08 | REPLANNED | D3 | 1 | medical item | Pharmacy | Emergency | a moving obstacle stays on the route: 10.2 m to Pharmacy (astar, 5662 cells expanded) |
| 2026-12-02T15:11:35 | PICKED_UP | D3 | 1 | medical item | Pharmacy | Emergency | medical item collected at Pharmacy |
| 2026-12-02T15:11:37 | ROUTE_PLANNED | D3 | 1 | medical item | Pharmacy | Emergency | initial: 14.8 m to Emergency (astar, 11040 cells expanded) |
| 2026-12-02T15:12:14 | COMPLETED | D3 | 1 | medical item | Pharmacy | Emergency | medical item delivered to Emergency |
