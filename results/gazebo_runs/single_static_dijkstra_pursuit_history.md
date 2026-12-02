# BEMO Delivery History

Larger priority numbers are more urgent. This file is append-only.

| Time | Event | Task | Priority | Payload | Pickup | Destination | Detail |
|---|---|---|---:|---|---|---|---|
| 2026-12-02T16:07:35 | ACCEPTED | S1 | 2 | medical item | Pharmacy | Ward | priority 2, authorization 1 |
| 2026-12-02T16:07:35 | ACCEPTED | S2 | 1 | medical item | Laboratory | Reception | priority 1, authorization 1 |
| 2026-12-02T16:07:35 | ACCEPTED | S3 | 1 | medical item | Pharmacy | Emergency | priority 1, authorization 1 |
| 2026-12-02T16:07:35 | STARTED | S1 | 2 | medical item | Pharmacy | Ward | pickup stage; target Pharmacy |
| 2026-12-02T16:07:35 | ROUTE_PLANNED | S1 | 2 | medical item | Pharmacy | Ward | initial: 4.3 m to Pharmacy (dijkstra, 4789 cells expanded) |
| 2026-12-02T16:07:46 | PICKED_UP | S1 | 2 | medical item | Pharmacy | Ward | medical item collected at Pharmacy |
| 2026-12-02T16:08:03 | ROUTE_PLANNED | S1 | 2 | medical item | Pharmacy | Ward | initial: 6.5 m to Ward (dijkstra, 13825 cells expanded) |
| 2026-12-02T16:08:18 | REPLANNED | S1 | 2 | medical item | Pharmacy | Ward | route blocked by a static obstacle: 4.4 m to Ward (dijkstra, 7121 cells expanded) |
| 2026-12-02T16:08:25 | BLOCKED | S1 | 2 | medical item | Pharmacy | Ward | obstacle in front for 6 s: backing up and replanning |
| 2026-12-02T16:08:27 | REPLANNED | S1 | 2 | medical item | Pharmacy | Ward | recovered from a blocked stop: 4.6 m to Ward (dijkstra, 7205 cells expanded) |
| 2026-12-02T16:08:28 | STUCK | S1 | 2 | medical item | Pharmacy | Ward | no progress for 8 s: backing up and replanning |
| 2026-12-02T16:08:31 | REPLANNED | S1 | 2 | medical item | Pharmacy | Ward | recovered from a blocked stop: 4.7 m to Ward (dijkstra, 7573 cells expanded) |
| 2026-12-02T16:08:45 | COMPLETED | S1 | 2 | medical item | Pharmacy | Ward | medical item delivered to Ward |
| 2026-12-02T16:08:46 | STARTED | S2 | 1 | medical item | Laboratory | Reception | pickup stage; target Laboratory |
| 2026-12-02T16:08:47 | ROUTE_PLANNED | S2 | 1 | medical item | Laboratory | Reception | initial: 10.7 m to Laboratory (dijkstra, 25817 cells expanded) |
| 2026-12-02T16:09:25 | PICKED_UP | S2 | 1 | medical item | Laboratory | Reception | medical item collected at Laboratory |
| 2026-12-02T16:09:27 | ROUTE_PLANNED | S2 | 1 | medical item | Laboratory | Reception | initial: 7.6 m to Reception (dijkstra, 22128 cells expanded) |
| 2026-12-02T16:09:57 | COMPLETED | S2 | 1 | medical item | Laboratory | Reception | medical item delivered to Reception |
| 2026-12-02T16:09:58 | STARTED | S3 | 1 | medical item | Pharmacy | Emergency | pickup stage; target Pharmacy |
| 2026-12-02T16:09:58 | ROUTE_PLANNED | S3 | 1 | medical item | Pharmacy | Emergency | initial: 13.5 m to Pharmacy (dijkstra, 35743 cells expanded) |
| 2026-12-02T16:10:12 | REPLANNED | S3 | 1 | medical item | Pharmacy | Emergency | route blocked by a static obstacle: 11.1 m to Pharmacy (dijkstra, 28264 cells expanded) |
| 2026-12-02T16:10:45 | PICKED_UP | S3 | 1 | medical item | Pharmacy | Emergency | medical item collected at Pharmacy |
| 2026-12-02T16:10:47 | ROUTE_PLANNED | S3 | 1 | medical item | Pharmacy | Emergency | initial: 14.0 m to Emergency (dijkstra, 36239 cells expanded) |
| 2026-12-02T16:11:26 | COMPLETED | S3 | 1 | medical item | Pharmacy | Emergency | medical item delivered to Emergency |
