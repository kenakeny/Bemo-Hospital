# Demo scenarios: Dijkstra + Pure Pursuit vs A* + PID (offline, saved map)

| scenario | algorithm | controller | completed | tasks | sim_s | distance_m | replans | wait_s | expanded | plan_ms | static_contact_s | person_front_s | near_miss_s | min_clearance_m | restricted_zone_s |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| static | dijkstra | pursuit | 3 | 3 | 308.6 | 48.1 | 0 | 0.0 | 276654 | 3250.1 | 0.0 | 0.0 | 3.6 | 0.32 | 0.0 |
| dynamic | dijkstra | pursuit | 3 | 3 | 403.4 | 51.9 | 13 | 9.8 | 957771 | 5652.4 | 0.0 | 6.4 | 20.7 | -0.13 | 0.0 |
| emergency_reroute | dijkstra | pursuit | 2 | 2 | 192.3 | 20.7 | 10 | 2.7 | 467631 | 4141.5 | 0.0 | 2.1 | 6.4 | -0.22 | 0.0 |
| static | astar | pid | 3 | 3 | 196.2 | 47.1 | 1 | 0.0 | 47313 | 544.9 | 1.2 | 0.0 | 9.0 | 0.25 | 0.0 |
| dynamic | astar | pid | 3 | 3 | 221.7 | 49.7 | 10 | 8.8 | 128953 | 950.1 | 0.9 | 1.7 | 11.4 | 0.0 | 0.0 |
| emergency_reroute | astar | pid | 2 | 2 | 86.5 | 20.1 | 3 | 2.0 | 31585 | 280.4 | 0.0 | 2.7 | 3.8 | -0.09 | 0.0 |
