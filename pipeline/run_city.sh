#!/bin/bash
# Data for one city, up to the inputs of the floor-count model. Usage: ./run_city.sh rom
set -e
export CITYSET=$1
for step in s01_study_area s02_overture s03_stations s04_network s05_main_roads s06_car_access; do echo "== $step"; python3 $step.py; done
echo "== s07_amenities"; python3 s07_amenities.py "$CITYSET"
echo "== s08_buildings"; python3 s08_buildings.py
echo "== building_parts"; python3 building_parts.py
case $CITYSET in kl|sgp|mnl|sao|nbo) echo "== google_heights"; python3 google_heights.py;; esac        # not available for the other cities
if [ "$CITYSET" = nl ]; then python3 nl_download.py; fi                                                  # official heights, read by the next step
echo "== s09_floor_inputs"; python3 s09_floor_inputs.py
echo "== height_map"; python3 height_map.py
