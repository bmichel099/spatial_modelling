# Checks on the current model

Run from `pipeline/`, after `model.py` (and `centres.py` for the last one).

| Script | Question |
|---|---|
| `validation.py` | Do accuracy and the choice of drivers hold up? Other area divisions, a gap between training and test areas, equal city weights, an ordinary regression as benchmark, one driver or group left out at a time, fairness for dense places |
| `levers.py` | How much does predicted GFA move when a station, streets, main roads or amenities change? |
| `centres_two_steps.py` | Would a separate model for centres predict GFA better? (No) |
| `recorded_floors.py` | Is accuracy as good where floors are recorded as where they are estimated? (Yes) |
| `floor_model.py` | How far off are estimated floors, in a known and in a new city, and against official Dutch data? |

Accuracy for a city the model has never seen is part of `model.py` ("new city"). `floor_model.py` needs only steps 8–10.
