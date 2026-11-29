# BEMO scenario results (offline, user's saved map)

## Planner benchmark, 56 routes

| algorithm | routes_ok | routes | mean_length_m | mean_expanded | mean_plan_ms | max_plan_ms |
|---|---|---|---|---|---|---|
| astar | 56 | 56 | 12.9 | 6448 | 15.5 | 52.1 |
| dijkstra | 56 | 56 | 12.9 | 39371 | 97.8 | 267.5 |
| astar8 | 56 | 56 | 11.89 | 7420 | 61.6 | 286.8 |

## Scenarios

| scenario | algorithm | completed | tasks | denied | failed | sim_s | distance_m | replans | wait_s | expanded | plan_ms | static_contact_s | person_front_s | person_rear_s | near_miss_s | min_clearance_m |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| static | astar | 3 | 3 | 0 | 0 | 196.2 | 47.1 | 1 | 0.0 | 47313 | 132.1 | 1.2 | 0.0 | 0.0 | 9.0 | 0.25 |
| dynamic | astar | 3 | 3 | 0 | 0 | 221.7 | 49.7 | 10 | 8.8 | 128953 | 288.0 | 0.9 | 1.7 | 0.2 | 11.4 | 0.0 |
| high_traffic | astar | 4 | 4 | 0 | 0 | 333.5 | 64.6 | 32 | 31.7 | 537126 | 1274.5 | 1.4 | 6.5 | 3.4 | 22.9 | -0.19 |
| emergency | astar | 3 | 4 | 1 | 0 | 280.6 | 68.7 | 9 | 1.6 | 248922 | 704.6 | 4.4 | 3.7 | 1.0 | 24.0 | -0.12 |

## Per task

| scenario | algorithm | task | priority | status | duration_s | distance_m | planned_m | replans | wait_s | preemptions |
|---|---|---|---|---|---|---|---|---|---|---|
| static | astar | S1 | 2 | COMPLETED | 35.8 | 8.682312509780667 | 9.74901470683385 | 0 | 0.0 | 0 |
| static | astar | S2 | 1 | COMPLETED | 66.9 | 15.439049060307578 | 27.25768914103935 | 1 | 0.0 | 0 |
| static | astar | S3 | 1 | COMPLETED | 90.3 | 22.959756847844307 | 25.35614440397144 | 0 | 0.0 | 0 |
| dynamic | astar | D1 | 2 | COMPLETED | 35.8 | 8.929930151902342 | 14.371530455682564 | 1 | 0.0 | 0 |
| dynamic | astar | D2 | 1 | COMPLETED | 70.1 | 15.797247945019318 | 49.93301307138584 | 4 | 2.3999999999999995 | 0 |
| dynamic | astar | D3 | 1 | COMPLETED | 112.7 | 24.930393791259306 | 83.40955134079196 | 5 | 6.399999999999985 | 0 |
| high_traffic | astar | H1 | 2 | COMPLETED | 36.4 | 8.698108184259556 | 19.386311962731916 | 3 | 0.0 | 0 |
| high_traffic | astar | H2 | 1 | COMPLETED | 63.3 | 14.59888605426382 | 30.498869458025677 | 2 | 2.2 | 0 |
| high_traffic | astar | H3 | 1 | COMPLETED | 128.2 | 23.803631836344625 | 104.97000413512514 | 8 | 25.950000000000234 | 0 |
| high_traffic | astar | H4 | 1 | COMPLETED | 101.4 | 17.464185499198628 | 192.13526830585312 | 19 | 3.4999999999999956 | 0 |
| emergency | astar | R1 | 1 | COMPLETED | 279.6 | 14.484914705480776 | 41.78569620980374 | 3 | 0.0 | 1 |
| emergency | astar | R2 | 1 | COMPLETED | 159.7 | 38.13822223488451 | 121.08723713230017 | 6 | 1.6000000000000008 | 0 |
| emergency | astar | X1 | 3 | ACCESS_DENIED | 275.6 | 0.0 | 0.0 | 0 | 0.0 | 0 |
| emergency | astar | U1 | 5 | COMPLETED | 60.2 | 16.083380754832188 | 17.600000000000005 | 0 | 0.0 | 0 |
