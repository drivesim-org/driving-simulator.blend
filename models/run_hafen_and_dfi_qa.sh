#!/usr/bin/env bash
set -euo pipefail
echo "=== REBUILD kassel_wesertor_hafen (barge berth cleared) + 6-HUB DFI QA RENDER ==="
blender --background -t 2 --python-exit-code 1 --python /home/user/Documents/driving-simulator.blend/models/kassel_wave15_v300/build_kassel_wave15.py -- --only=kassel_wesertor_hafen
blender --background -t 2 --python-exit-code 1 --python /home/user/Documents/driving-simulator.blend/models/audit_and_render_dfis.py -- --render-only
echo "=== BLENDER STEP COMPLETE ==="
