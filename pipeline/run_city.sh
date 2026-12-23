#!/bin/bash
# Data for one city, up to the inputs of the floor-count model. The same steps for every city. Usage: ./run_city.sh rom
set -e
export CITYSET=$1
for step in s01_study_area s02_overture s03_stations station_network s04_network s05_main_roads s06_car_access; do echo "== $step"; python3 $step.py; done
echo "== s07_amenities"; python3 s07_amenities.py "$CITYSET"
for step in s08_buildings building_parts google_heights s09_floor_inputs height_map; do echo "== $step"; python3 $step.py; done
