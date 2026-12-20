# Validation

Two checks: does the code do the math right, and is the math close to a real part?

## Check 1: hand calculation

App default settings: I = 10 A, R_ds(on) = 7 mOhm, ambient 25 °C,
area 25 mm², h = 10 W/m²K, heatsink surface 100 cm².

Power: `P = I² × R = 10² × 0.007 = 0.700 W`

Each solid layer: `Rth = thickness / (k × area)`. Air: `Rth = 1 / (h × area)`.

| Layer | Thickness (mm) | k (W/mK) | Rth (°C/W) |
|---|---|---|---|
| Die (silicon) | 0.2 | 150 | 0.053 |
| Solder (SAC305) | 0.1 | 58 | 0.069 |
| Substrate (Al2O3) | 0.63 | 24 | 1.050 |
| Thermal pad | 0.5 | 3 | 6.667 |
| Heatsink base (Al) | 3.0 | 205 | 0.585 |
| Convection | - | - | 10.000 |
| **Total** | | | **18.424** |

`Tj = 25 + 0.700 × 18.424 = 37.9 °C`

The app shows 37.9 °C. **Match.**

## Check 2: real SiC datasheet, junction-to-case

Part: Wolfspeed C2M0080120D (1200 V SiC MOSFET, TO-247 package).

| Value | Number | Source |
|---|---|---|
| R_th(j-c), typical / max | 0.60 / 0.65 °C/W | [C2M0080120D datasheet](https://www.rxelectronics.si/datasheet/d6/C2M0080120D.pdf) (distributor copy) |
| Die size | 3.10 × 3.36 mm (10.42 mm²) | [CPM2-1200-0080B bare die datasheet](https://assets.wolfspeed.com/uploads/2020/12/CPM2-1200-0080B.pdf) |
| Die thickness | 0.18 mm | same bare die datasheet |

The datasheets do **not** give the solder or copper base thickness.
These two are my assumptions:

| Layer | Thickness (mm) | Rth (°C/W) |
|---|---|---|
| SiC die | 0.18 (datasheet) | 0.047 |
| Solder (SAC305) | 0.10 (assumed) | 0.166 |
| Copper base | 2.0 (assumed) | 0.480 |
| **Total** | | **0.692** |

| Model | Datasheet typical | Error |
|---|---|---|
| 0.69 °C/W | 0.60 °C/W | +15 % |

## What this does and does not show

- The 1D model lands close to a real part.
- It is **not** proof of 15 % accuracy, because two thicknesses are assumed.
  With 0.05 mm solder instead of 0.10 mm, the total is 0.61 °C/W.
- A 1D model keeps heat in a column the size of the die. Real copper lets heat
  spread sideways, which lowers the copper resistance. So the 1D copper term
  is likely too high.

## Not done yet

- Comparison with measured sensor data. `data/sample_made_up.csv` is invented
  and only tests the upload feature.
