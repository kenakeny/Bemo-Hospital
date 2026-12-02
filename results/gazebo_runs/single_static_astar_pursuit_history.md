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
