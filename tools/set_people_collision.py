#!/usr/bin/env python3
"""Turn the physical collision shapes of the walking people on or off.

AI-ASSISTED (Claude).
    python3 tools/set_people_collision.py on     # a <collision> for every body part, same pose/shape as the visual
    python3 tools/set_people_collision.py off    # visual-only again (the robot can drive "through" them)
Then rebuild:  colcon build --symlink-install   and restart Gazebo.
The people are kinematic and are teleported along their route, so they are never pushed by the robot.
"""
import glob
import os
import re
import sys

MODELS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src", "hospital_obstacles", "models")
VIS = re.compile(r'(      <visual name="(\w+)">\n)(        <pose>.*?</pose>\n)(        <geometry>.*?</geometry>\n)(.*?)(      </visual>\n)', re.S)
COL = re.compile(r'      <collision name="\w+_col">.*?      </collision>\n', re.S)


def main(mode):
    for path in sorted(glob.glob(os.path.join(MODELS, "person_*.sdf"))):
        s = COL.sub("", open(path).read())
        if mode == "on":
            s = VIS.sub(lambda m: m.group(0) + '      <collision name="%s_col">\n%s%s      </collision>\n'
                        % (m.group(2), m.group(3), m.group(4)), s)
        open(path, "w").write(s)
        print(path, "collision", mode, "(%d shapes)" % s.count("<collision "))


if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1] not in ("on", "off"):
        sys.exit(__doc__)
    main(sys.argv[1])
