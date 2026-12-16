#!/usr/bin/env bash
set -euo pipefail
echo "=== PRIORITY 1 BATCH: 12 DFI GLBs (Wave 40, Wave 22, Wave 15, City Center) ==="
blender --background -t 2 --python-exit-code 1 --python /home/user/Documents/driving-simulator.blend/models/kassel_wave40_v300/build_kassel_wave40.py -- --only=kassel_bettenhausen_leipziger_tram4,kaufungen_niederkaufungen_tram4
blender --background -t 2 --python-exit-code 1 --python /home/user/Documents/driving-simulator.blend/models/kassel_wave22_v300/build_kassel_wave22.py
blender --background -t 2 --python-exit-code 1 --python /home/user/Documents/driving-simulator.blend/models/kassel_wave15_v300/build_kassel_wave15.py
blender --background -t 2 --python-exit-code 1 --python /home/user/Documents/driving-simulator.blend/models/kassel_city_center_v300/build_kassel_city_center.py -- --only=kassel_friedrichsplatz_fridericianum,kassel_koenigsplatz_hub
echo "=== PRIORITY 1 BATCH COMPLETE (12 GLBs) ==="
