#!/bin/bash
# Floors, observed GFA, centres, model and map data for all cities. Needs run_city.sh for every city first.
set -e
python3 s10_floor_model.py heights
CITYSET=nl python3 nl_observed_gfa.py; CITYSET=nl python3 s12_drivers.py
python3 s10_floor_model.py learn
for city in $(python3 -c "from config import SAT_SETS; print(*SAT_SETS)"); do
  echo "== $city"; python3 s10_floor_model.py predict $city; CITYSET=$city python3 s11_observed_gfa.py; CITYSET=$city python3 s12_drivers.py
done
python3 centres.py
python3 model.py
python3 web_export.py
