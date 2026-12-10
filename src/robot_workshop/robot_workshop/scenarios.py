"""The task lists of the four test scenarios (no ROS).  Time = seconds after the scenario starts.
  Used by scenario_runner.py; tools/run_scenarios.py has the same lists.
Scenario "emergency" uses dynamic people + mid-run urgent ICU preemption (optional corridor_blocker:=true in delivery_scenario.launch.py).
"""

OBSTACLE_SCENARIO = {"static": "static", "dynamic": "dynamic",
                     "high_traffic": "high_traffic", "emergency": "dynamic",
                     "emergency_reroute": "dynamic"}

SCENARIO_TASKS = {
    "static": [
        (0, dict(id="S1", pickup="Pharmacy", destination="Ward", priority=2)),
        (0, dict(id="S2", pickup="Laboratory", destination="Reception", priority=1)),
        (0, dict(id="S3", pickup="Pharmacy", destination="Emergency", priority=1))],
    "dynamic": [
        (0, dict(id="D1", pickup="Pharmacy", destination="Ward", priority=2)),
        (0, dict(id="D2", pickup="Laboratory", destination="Reception", priority=1)),
        (0, dict(id="D3", pickup="Pharmacy", destination="Emergency", priority=1))],
    "high_traffic": [
        (0, dict(id="H1", pickup="Pharmacy", destination="Ward", priority=2)),
        (0, dict(id="H2", pickup="Laboratory", destination="Reception", priority=1)),
        (0, dict(id="H3", pickup="Pharmacy", destination="Emergency", priority=1)),
        (0, dict(id="H4", pickup="Reception", destination="Laboratory", priority=1))],
    # a -> b -> c: BEMO fetches at Pharmacy (a) and drives to the Laboratory (b).  While it is on
    # the way an emergency appears at c; BEMO reroutes to c at once, then goes back to b.
    # The emergency itself is NOT in this list: it is pressed on the control panel (or injected by
    # tools/run_scenarios.py --emergency-at, or by scenario_runner -p emergency_at_s:=30).
    "emergency_reroute": [
        (0, dict(id="M1", pickup="Pharmacy", destination="Laboratory", priority=1))],
    # three routine tasks; at 20 s an urgent ICU order (ICU needs level 2) arrives while R1 is
    # under way: BEMO reroutes to it, then resumes R1 (dynamic people, no corridor roadblock by default).
    "emergency": [
        (0, dict(id="R1", pickup="Pharmacy", destination="Laboratory", priority=1)),
        (0, dict(id="R2", pickup="Reception", destination="Ward", priority=1)),
        (0, dict(id="R3", pickup="Laboratory", destination="Reception", priority=1)),
        (20, dict(id="U1", pickup="Emergency", destination="ICU", priority=5, authorization=2))],
}

# optional red corridor roadblock (world metres): centre x, centre y, size x, size y
BLOCKER_WORLD = (10.6, 7.0, 0.6, 2.8)

# The default emergency of the "emergency_reroute" scenario: priority 5 beats the routine task (1),
# so BEMO interrupts M1, drives to c = Ward, and then RESUMES M1 towards b = Laboratory.
EMERGENCY_DEFAULT = dict(id="E1", destination="Ward", priority=5, authorization=1,
                         payload="emergency supplies")
