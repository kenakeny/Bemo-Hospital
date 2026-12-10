# BEMO scenario results (offline, user's saved map)

## Planner benchmark, 56 routes

| algorithm | routes_ok | routes | mean_length_m | mean_expanded | mean_plan_ms | max_plan_ms |
|---|---|---|---|---|---|---|
| astar | 56 | 56 | 13.43 | 6989 | 28.8 | 72.0 |
| dijkstra | 56 | 56 | 13.43 | 39333 | 203.2 | 419.1 |
| astar8 | 56 | 56 | 11.89 | 7420 | 100.0 | 326.3 |

## Scenarios

| scenario | algorithm | completed | tasks | denied | failed | sim_s | distance_m | replans | wait_s | expanded | plan_ms | static_contact_s | person_front_s | person_rear_s | near_miss_s | min_clearance_m | restricted_zone_s |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| static | astar | 3 | 3 | 0 | 0 | 257.9 | 46.5 | 0 | 0.0 | 35134 | 1317.4 | 0.0 | 0.0 | 0.0 | 0.0 | 0.54 | 0.0 |
| static | dijkstra | 3 | 3 | 0 | 0 | 257.9 | 46.5 | 0 | 0.0 | 284818 | 5567.5 | 0.0 | 0.0 | 0.0 | 0.0 | 0.54 | 0.0 |
| static | astar8 | 3 | 3 | 0 | 0 | 256.7 | 46.2 | 0 | 0.0 | 44156 | 3177.4 | 0.0 | 0.0 | 0.0 | 0.0 | 0.54 | 0.0 |
| dynamic | astar | 3 | 3 | 0 | 0 | 259.3 | 46.8 | 5 | 0.0 | 112329 | 3244.6 | 0.0 | 0.0 | 0.0 | 0.0 | 0.54 | 0.0 |
| dynamic | dijkstra | 3 | 3 | 0 | 0 | 259.3 | 46.8 | 5 | 0.0 | 544481 | 9232.5 | 0.0 | 0.0 | 0.0 | 0.0 | 0.54 | 0.0 |
| dynamic | astar8 | 3 | 3 | 0 | 0 | 324.4 | 56.2 | 9 | 9.0 | 105167 | 3626.7 | 0.0 | 0.0 | 0.0 | 0.0 | 0.53 | 0.0 |
| high_traffic | astar | 4 | 4 | 0 | 0 | 491.3 | 74.7 | 34 | 25.3 | 469417 | 3789.1 | 0.0 | 0.0 | 0.0 | 0.0 | 0.54 | 0.0 |
| high_traffic | dijkstra | 4 | 4 | 0 | 0 | 564.8 | 81.1 | 37 | 51.0 | 2124804 | 12916.0 | 0.0 | 0.0 | 2.5 | 3.8 | 0.22 | 0.0 |
| high_traffic | astar8 | 4 | 4 | 0 | 0 | 683.4 | 100.5 | 48 | 89.3 | 687519 | 8161.8 | 0.0 | 0.0 | 0.0 | 0.0 | 0.5 | 0.0 |
| emergency_reroute | astar | 2 | 2 | 0 | 0 | 104.7 | 18.0 | 1 | 0.0 | 18785 | 785.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.55 | 0.0 |
| emergency_reroute | dijkstra | 2 | 2 | 0 | 0 | 104.7 | 18.0 | 1 | 0.0 | 155350 | 3600.3 | 0.0 | 0.0 | 0.0 | 0.0 | 0.55 | 0.0 |
| emergency_reroute | astar8 | 2 | 2 | 0 | 0 | 152.4 | 23.5 | 4 | 7.6 | 39734 | 2835.9 | 0.0 | 0.0 | 0.0 | 0.0 | 0.53 | 0.0 |
| emergency | astar | 3 | 4 | 1 | 0 | 427.7 | 76.4 | 16 | 28.5 | 180246 | 4090.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.5 | 0.0 |
| emergency | dijkstra | 3 | 4 | 1 | 0 | 480.0 | 84.2 | 23 | 39.8 | 1008483 | 10472.8 | 0.0 | 0.0 | 0.0 | 0.0 | 0.43 | 0.0 |
| emergency | astar8 | 3 | 4 | 1 | 0 | 522.5 | 77.7 | 33 | 57.9 | 202335 | 7106.2 | 0.0 | 0.0 | 0.0 | 0.0 | 0.51 | 0.0 |

## Per task

| scenario | algorithm | task | priority | status | duration_s | distance_m | planned_m | replans | wait_s | preemptions |
|---|---|---|---|---|---|---|---|---|---|---|
| static | astar | S1 | 2 | COMPLETED | 47.6 | 8.621778009236936 | 8.800114949512809 | 0 | 0.0 | 0 |
| static | astar | S2 | 1 | COMPLETED | 96.4 | 14.75158847988846 | 15.246909257508023 | 0 | 0.0 | 0 |
| static | astar | S3 | 1 | COMPLETED | 110.7 | 23.099048010596906 | 23.37015356011498 | 0 | 0.0 | 0 |
| static | dijkstra | S1 | 2 | COMPLETED | 47.6 | 8.621778009236936 | 8.800114949512809 | 0 | 0.0 | 0 |
| static | dijkstra | S2 | 1 | COMPLETED | 96.4 | 14.75158847988846 | 15.246909257508023 | 0 | 0.0 | 0 |
| static | dijkstra | S3 | 1 | COMPLETED | 110.7 | 23.099048010596906 | 23.37015356011498 | 0 | 0.0 | 0 |
| static | astar8 | S1 | 2 | COMPLETED | 47.6 | 8.621778009236936 | 8.800114949512809 | 0 | 0.0 | 0 |
| static | astar8 | S2 | 1 | COMPLETED | 92.2 | 14.337958307757036 | 14.736407116197848 | 0 | 0.0 | 0 |
| static | astar8 | S3 | 1 | COMPLETED | 113.8 | 23.197716201290373 | 23.415227408484675 | 0 | 0.0 | 0 |
| dynamic | astar | D1 | 2 | COMPLETED | 50.8 | 9.032769902589875 | 14.665732361208125 | 1 | 0.0 | 0 |
| dynamic | astar | D2 | 1 | COMPLETED | 95.0 | 14.629882340905382 | 38.66717349872053 | 4 | 0.0 | 0 |
| dynamic | astar | D3 | 1 | COMPLETED | 110.4 | 23.08989523739738 | 23.354547192899396 | 0 | 0.0 | 0 |
| dynamic | dijkstra | D1 | 2 | COMPLETED | 50.8 | 9.032769902589875 | 14.665732361208125 | 1 | 0.0 | 0 |
| dynamic | dijkstra | D2 | 1 | COMPLETED | 95.0 | 14.629882340905382 | 38.66717349872053 | 4 | 0.0 | 0 |
| dynamic | dijkstra | D3 | 1 | COMPLETED | 110.4 | 23.08989523739738 | 23.354547192899396 | 0 | 0.0 | 0 |
| dynamic | astar8 | D1 | 2 | COMPLETED | 51.6 | 8.958840063412941 | 14.565266390616923 | 1 | 0.0 | 0 |
| dynamic | astar8 | D2 | 1 | COMPLETED | 142.7 | 21.324959260759314 | 38.54143469802628 | 3 | 7.7499999999999805 | 0 |
| dynamic | astar8 | D3 | 1 | COMPLETED | 127.0 | 25.866644534920393 | 58.2490948778168 | 5 | 1.2500000000000004 | 0 |
| high_traffic | astar | H1 | 2 | COMPLETED | 50.2 | 8.692228669567651 | 17.592871176607886 | 2 | 0.0 | 0 |
| high_traffic | astar | H2 | 1 | COMPLETED | 111.4 | 17.791424725042063 | 54.71083629037249 | 5 | 0.0 | 0 |
| high_traffic | astar | H3 | 1 | COMPLETED | 188.7 | 27.77104374532341 | 129.77844448276306 | 15 | 15.10000000000008 | 0 |
| high_traffic | astar | H4 | 1 | COMPLETED | 136.9 | 20.479672051556754 | 98.6528221540197 | 12 | 10.20000000000001 | 0 |
| high_traffic | dijkstra | H1 | 2 | COMPLETED | 50.2 | 8.692228669567651 | 17.592871176607886 | 2 | 0.0 | 0 |
| high_traffic | dijkstra | H2 | 1 | COMPLETED | 150.0 | 20.971146905633802 | 48.203280886383205 | 7 | 17.000000000000107 | 0 |
| high_traffic | dijkstra | H3 | 1 | COMPLETED | 198.6 | 31.571091681090632 | 149.85550371062564 | 12 | 14.650000000000073 | 0 |
| high_traffic | dijkstra | H4 | 1 | COMPLETED | 161.9 | 19.82649347195975 | 153.30296478829467 | 16 | 19.35000000000014 | 0 |
| high_traffic | astar8 | H1 | 2 | COMPLETED | 54.3 | 8.997985125387437 | 17.9305714300584 | 2 | 0.0 | 0 |
| high_traffic | astar8 | H2 | 1 | COMPLETED | 219.7 | 30.20010339450288 | 171.80101647075315 | 18 | 40.44999999999984 | 0 |
| high_traffic | astar8 | H3 | 1 | COMPLETED | 218.9 | 33.642755232122035 | 183.5253461526786 | 16 | 25.850000000000232 | 0 |
| high_traffic | astar8 | H4 | 1 | COMPLETED | 186.4 | 27.654638193737366 | 89.08482660127856 | 12 | 23.000000000000192 | 0 |
| emergency_reroute | astar | M1 | 1 | COMPLETED | 103.6 | 12.33656814675185 | 24.30140204969457 | 1 | 0.0 | 1 |
| emergency_reroute | astar | E1 | 5 | COMPLETED | 27.1 | 5.6509905064912385 | 5.6718603649948935 | 0 | 0.0 | 0 |
| emergency_reroute | dijkstra | M1 | 1 | COMPLETED | 103.6 | 12.33656814675185 | 24.30140204969457 | 1 | 0.0 | 1 |
| emergency_reroute | dijkstra | E1 | 5 | COMPLETED | 27.1 | 5.6509905064912385 | 5.6718603649948935 | 0 | 0.0 | 0 |
| emergency_reroute | astar8 | M1 | 1 | COMPLETED | 151.3 | 17.8852273037844 | 47.77650400097042 | 4 | 7.599999999999981 | 1 |
| emergency_reroute | astar8 | E1 | 5 | COMPLETED | 27.2 | 5.640062634498067 | 5.6718603649948935 | 0 | 0.0 | 0 |
| emergency | astar | R1 | 1 | COMPLETED | 426.6 | 12.521906092542777 | 24.662878975157795 | 1 | 0.0 | 1 |
| emergency | astar | R2 | 1 | COMPLETED | 272.1 | 45.82429845057825 | 121.05676508559395 | 15 | 28.45000000000027 | 0 |
| emergency | astar | X1 | 3 | ACCESS_DENIED | 422.7 | 0.0 | 0.0 | 0 | 0.0 | 0 |
| emergency | astar | U1 | 5 | COMPLETED | 73.7 | 18.087755782572355 | 18.476568015954904 | 0 | 0.0 | 0 |
| emergency | dijkstra | R1 | 1 | COMPLETED | 478.9 | 25.373451975862974 | 69.08608261612488 | 7 | 13.800000000000061 | 1 |
| emergency | dijkstra | R2 | 1 | COMPLETED | 261.7 | 40.77035750471541 | 139.03295108469047 | 16 | 25.950000000000234 | 0 |
| emergency | dijkstra | X1 | 3 | ACCESS_DENIED | 474.9 | 0.0 | 0.0 | 0 | 0.0 | 0 |
| emergency | dijkstra | U1 | 5 | COMPLETED | 73.7 | 18.087755782572355 | 18.476568015954904 | 0 | 0.0 | 0 |
| emergency | astar8 | R1 | 1 | COMPLETED | 521.4 | 12.488913365141439 | 44.385425504313254 | 5 | 4.199999999999993 | 1 |
| emergency | astar8 | R2 | 1 | COMPLETED | 353.9 | 46.9859456764315 | 195.90034136594275 | 28 | 53.74999999999908 | 0 |
| emergency | astar8 | X1 | 3 | ACCESS_DENIED | 517.4 | 0.0 | 0.0 | 0 | 0.0 | 0 |
| emergency | astar8 | U1 | 5 | COMPLETED | 81.0 | 18.243322320707428 | 18.556009509789533 | 0 | 0.0 | 0 |
