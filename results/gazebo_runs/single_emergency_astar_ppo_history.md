# BEMO Delivery History

Larger priority numbers are more urgent. This file is append-only.

| Time | Event | Task | Priority | Payload | Pickup | Destination | Detail |
|---|---|---|---:|---|---|---|---|
| 2026-12-02T15:30:15 | ACCEPTED | R1 | 1 | medical item | Pharmacy | Laboratory | priority 1, authorization 1 |
| 2026-12-02T15:30:15 | ACCEPTED | R2 | 1 | medical item | Reception | Ward | priority 1, authorization 1 |
| 2026-12-02T15:30:15 | STARTED | R1 | 1 | medical item | Pharmacy | Laboratory | pickup stage; target Pharmacy |
| 2026-12-02T15:30:15 | ROUTE_PLANNED | R1 | 1 | medical item | Pharmacy | Laboratory | initial: 4.3 m to Pharmacy (astar, 670 cells expanded) |
| 2026-12-02T15:30:20 | ACCESS_DENIED | X1 | 3 | medical item | — | Operating_Theatre | Operating_Theatre requires authorization 3; task has authorization 1 |
| 2026-12-02T15:30:28 | PICKED_UP | R1 | 1 | medical item | Pharmacy | Laboratory | medical item collected at Pharmacy |
| 2026-12-02T15:30:30 | ROUTE_PLANNED | R1 | 1 | medical item | Pharmacy | Laboratory | initial: 9.1 m to Laboratory (astar, 4668 cells expanded) |
| 2026-12-02T15:30:38 | REPLANNED | R1 | 1 | medical item | Pharmacy | Laboratory | a moving obstacle stays on the route: 5.2 m to Laboratory (astar, 1161 cells expanded) |
| 2026-12-02T15:30:39 | ACCEPTED | U1 | 5 | medical item | Emergency | ICU | priority 5, authorization 2 |
| 2026-12-02T15:30:39 | PREEMPTED | R1 | 1 | medical item | Pharmacy | Laboratory | interrupted by U1 (priority 5) |
| 2026-12-02T15:30:39 | STARTED | U1 | 5 | medical item | Emergency | ICU | pickup stage; target Emergency |
| 2026-12-02T15:30:39 | ROUTE_PLANNED | U1 | 5 | medical item | Emergency | ICU | initial: 10.3 m to Emergency (astar, 2591 cells expanded) |
