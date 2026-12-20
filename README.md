# Chip Heat Predictor

A Python and Streamlit app that predicts the junction temperature (Tj) of a
power transistor from a 1D thermal resistance stack:

    die -> solder -> substrate -> thermal pad -> heatsink -> ambient

    Tj = T_ambient + P_loss * (sum of the thermal resistances)

## Features

- **Calculator:** enter current, on-resistance, cooling and layers. Get Tj and
  see which part of the stack is the bottleneck.
- **Self-heating (optional):** R_ds(on) rises with Tj, so the app iterates until
  it settles, and warns about thermal runaway if it never does.
- **Thickness sweep:** see how layer thickness and material change Tj.
- **Substrate comparison:** Al2O3, AlN, Si3N4 and IMS.
- **Double-sided cooling:** a second heat path through the top of the die.
- **1D vs 2D:** a simple finite-difference model with a heat map, showing when
  the 1D model can be trusted.
- **Measured data:** upload a CSV (`time_s`, `temp_c`) and compare it with the
  prediction.

## What the 2D comparison shows

Test case: a copper plate 10 mm wide and 2 mm thick, heated by a die on top.

| Die width | 1D temperature rise is too high by |
|---|---|
| 1 mm | 160 % |
| 3 mm | 37 % |
| 5 mm | 14 % |
| 10 mm (covers the plate) | about 0 % |

The 1D model ignores sideways heat spreading, so it reads hot for small dies.

## How to run

Tested with Python 3.13.

    python3 -m venv .venv
    .venv/bin/pip install -r requirements.txt
    .venv/bin/streamlit run app.py

Tests:

    .venv/bin/python test_thermal.py
    .venv/bin/python test_thermal2d.py

## Physics

Each solid layer is `R = t / (k * A)` and the air is `R = 1 / (h * A)`.
Formulas, units and worked examples are in [docs/physics.md](docs/physics.md).

## Validation

- A hand calculation of the default settings matches the app (37.9 °C).
- Wolfspeed C2M0080120D SiC MOSFET, junction-to-case: model 0.69 °C/W, datasheet
  typical 0.60 °C/W (+15 %). The solder and copper base thicknesses are assumed,
  so this is a sanity check and not proof of 15 % accuracy.
- Not yet compared with measured sensor data.

Details are in [docs/validation.md](docs/validation.md).

## Limitations

See [docs/limitations.md](docs/limitations.md).

## Files

| File | What it does |
|---|---|
| `app.py` | The screen (Streamlit) |
| `thermal.py` | 1D physics |
| `thermal2d.py` | 2D finite-difference model |
| `visuals.py` | Drawings |
