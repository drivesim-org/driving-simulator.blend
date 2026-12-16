#!/usr/bin/env bash
set -euo pipefail
echo "=== PRIORITY 2 BATCH: 12 DFI GLBs + 6-HUB CLOSE-UP QA SHEET ==="
blender --background -t 2 --python-exit-code 1 --python /home/user/Documents/driving-simulator.blend/models/kassel_auestadion_karlsaue_v300/build_kassel_auestadion_karlsaue.py -- --only=kassel_auestadion_tram_hub,kassel_orangerie_karlsaue
blender --background -t 2 --python-exit-code 1 --python /home/user/Documents/driving-simulator.blend/models/kassel_niederzwehren_v300/build_kassel_niederzwehren.py -- --only=kassel_niederzwehren_center
blender --background -t 2 --python-exit-code 1 --python /home/user/Documents/driving-simulator.blend/models/kassel_wilhelmshoehe_v300/build_kassel_wilhelmshoehe.py -- --only=kassel_bahnhof_wilhelmshoehe,kassel_wilhelmshoeher_allee_west
blender --background -t 2 --python-exit-code 1 --python /home/user/Documents/driving-simulator.blend/models/kassel_vorderer_westen_v300/build_kassel_vorderer_westen.py -- --only=kassel_kongress_palais_wehlheiden
blender --background -t 2 --python-exit-code 1 --python /home/user/Documents/driving-simulator.blend/models/kassel_wave14_v300/build_kassel_wave14.py
blender --background -t 2 --python-exit-code 1 --python /home/user/Documents/driving-simulator.blend/models/kassel_wave17_v300/build_kassel_wave17.py
blender --background -t 2 --python-exit-code 1 --python /home/user/Documents/driving-simulator.blend/models/audit_and_render_dfis.py
echo "=== PRIORITY 2 + QA SHEET COMPLETE ==="
