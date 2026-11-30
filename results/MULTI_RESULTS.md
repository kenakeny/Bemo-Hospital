# Multi-Robot BEMO Benchmark Results (1-Robot vs. 3-Robot SwarmFleet)

## Detailed Scenario Metrics

| scenario | mode | makespan_s | completed | failed | rejected | peer_contact_s | min_peer_clearance_m | static_contact_s | person_contact_s | restricted_zone_s | deadlock_breaks | yield_count | pso_initial_fitness | pso_final_fitness |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| concurrent_static | 1-robot | 654.2 | 6 | 0 | 0 | 0.0 | N/A | 0.0 | 0.0 | 0.0 | 0 | 0 | 512.52 | 512.52 |
| concurrent_static | 3-robot | 308.7 | 6 | 0 | 0 | 0.0 | 0.51 | 0.0 | 0.0 | 0.0 | 4 | 2606 | 209.58 | 202.58 |
| concurrent_dynamic | 1-robot | 699.4 | 6 | 0 | 0 | 0.0 | N/A | 0.0 | 0.0 | 0.0 | 0 | 0 | 500.25 | 500.25 |
| concurrent_dynamic | 3-robot | 322.3 | 6 | 0 | 0 | 0.0 | 0.5 | 0.0 | 3.4 | 0.0 | 7 | 1395 | 199.98 | 181.98 |
| concurrent_high_traffic | 1-robot | 779.6 | 6 | 0 | 0 | 0.0 | N/A | 0.0 | 7.85 | 0.0 | 0 | 0 | 455.78 | 455.78 |
| concurrent_high_traffic | 3-robot | 493.7 | 6 | 0 | 0 | 0.0 | 0.37 | 0.0 | 25.75 | 0.0 | 10 | 7937 | 187.85 | 168.52 |
| concurrent_emergency | 1-robot | 994.6 | 7 | 0 | 1 | 0.0 | N/A | 0.0 | 4.9 | 0.0 | 0 | 0 | 358.8 | 358.8 |
| concurrent_emergency | 3-robot | 319.8 | 7 | 0 | 1 | 0.0 | 0.7 | 0.0 | 1.2 | 0.0 | 4 | 3674 | 146.6 | 119.6 |


## Parallelism Speedup Summary (1-Robot vs. 3-Robot)

| scenario | 1_robot_makespan_s | 3_robot_makespan_s | speedup | peer_contact_s | min_peer_clearance_m |
|---|---|---|---|---|---|
| concurrent_static | 654.2 | 308.7 | 2.12x | 0.0 | 0.51 |
| concurrent_dynamic | 699.4 | 322.3 | 2.17x | 0.0 | 0.5 |
| concurrent_high_traffic | 779.6 | 493.7 | 1.58x | 0.0 | 0.37 |
| concurrent_emergency | 994.6 | 319.8 | 3.11x | 0.0 | 0.7 |


## PSO Convergence Summary (3-Robot Initial Batch)

- **concurrent_static**: initial=209.58, final=202.58 (it0=209.58, it1=202.58, it2=202.58, it4=202.58, it9=202.58, it14=202.58, it19=202.58, it24=202.58, it29=202.58, it34=202.58)
- **concurrent_dynamic**: initial=199.98, final=181.98 (it0=199.98, it1=186.32, it2=186.32, it4=181.98, it9=181.98, it14=181.98, it19=181.98, it24=181.98, it29=181.98, it34=181.98)
- **concurrent_high_traffic**: initial=187.85, final=168.52 (it0=187.85, it1=168.52, it2=168.52, it4=168.52, it9=168.52, it14=168.52, it19=168.52, it24=168.52, it29=168.52, it34=168.52)
- **concurrent_emergency**: initial=146.6, final=119.6 (it0=146.6, it1=146.6, it2=146.6, it4=119.6, it9=119.6, it14=119.6, it19=119.6, it24=119.6, it29=119.6, it34=119.6)
