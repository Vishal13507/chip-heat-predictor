"""Streamlit web app for the 1D thermal calculator.

Run it with:  streamlit run app.py
All the physics lives in thermal.py. This file only handles the screen.
"""

import pandas as pd
import streamlit as st

from thermal import (MATERIALS, compare_substrates, conduction_loss,
                     double_sided_temp, junction_temp_from_stack,
                     parallel_rth, sweep_thickness)

st.title("Chip Heat Predictor")

# --- Inputs: MOSFET and air (left sidebar) ---
st.sidebar.header("Operating point")
current_a = st.sidebar.number_input("Current (A)", min_value=0.0, value=10.0)
rds_on_mohm = st.sidebar.number_input("R_ds(on) (mOhm)", min_value=0.0, value=7.0)
t_ambient_c = st.sidebar.number_input("Ambient temperature (°C)", value=25.0)

st.sidebar.header("Area and cooling")
area_mm2 = st.sidebar.number_input("Heat flow area (mm²)", min_value=1.0, value=25.0)
h = st.sidebar.number_input("Convection h (W/m²K)", min_value=1.0, value=10.0)
heatsink_cm2 = st.sidebar.number_input("Heatsink surface area (cm²)", min_value=1.0, value=100.0)

# --- Inputs: the layers, from the die down to the heatsink ---
st.header("Layers (die to heatsink)")

# (label, default material, default thickness in mm)
default_layers = [
    ("Die", "silicon", 0.2),
    ("Solder", "SAC305", 0.1),
    ("Substrate", "Al2O3", 0.63),
    ("Thermal pad", "thermal_pad", 0.5),
    ("Heatsink base", "aluminum", 3.0),
]

material_names = list(MATERIALS)
layers = []  # list of (material name, thickness in meters)

for label, default_material, default_mm in default_layers:
    left, right = st.columns(2)
    material = left.selectbox(f"{label} material", material_names,
                              index=material_names.index(default_material))
    thickness_mm = right.number_input(f"{label} thickness (mm)",
                                      min_value=0.0, value=default_mm)
    layers.append((material, thickness_mm / 1000))  # mm -> m

# --- Calculate (thermal.py wants SI units) ---
rds_on_ohm = rds_on_mohm / 1000       # mOhm -> ohm
area_m2 = area_mm2 / 1e6              # mm^2 -> m^2
heatsink_area_m2 = heatsink_cm2 / 1e4  # cm^2 -> m^2

tj, rth_list = junction_temp_from_stack(
    current_a, rds_on_ohm, layers, area_m2, h, heatsink_area_m2, t_ambient_c)

power_w = conduction_loss(current_a, rds_on_ohm)
total_rth = sum(rth for name, rth in rth_list)

# --- Results ---
st.header("Results")
col1, col2, col3 = st.columns(3)
col1.metric("Junction temp Tj", f"{tj:.1f} °C")
col2.metric("Power loss", f"{power_w:.2f} W")
col3.metric("Total Rth", f"{total_rth:.2f} °C/W")

# Same order as rth_list: five layers, then convection
labels = [label for label, material, mm in default_layers] + ["Convection"]

rows = []
for label, (name, rth) in zip(labels, rth_list):
    rows.append({
        "Layer": label,
        "Material": name,
        "Rth (°C/W)": round(rth, 3),
        "Temp rise (°C)": round(power_w * rth, 2),
    })
st.table(rows)

# The biggest resistance is the bottleneck
worst = max(rows, key=lambda row: row["Rth (°C/W)"])
st.info(f"Bottleneck: {worst['Layer']} ({worst['Rth (°C/W)']} °C/W)")

# --- Sweep: change one layer and watch Tj ---
st.header("Thickness and material sweep")

layer_names = [label for label, material, mm in default_layers]
sweep_label = st.selectbox("Layer to sweep", layer_names,
                           index=layer_names.index("Thermal pad"))
sweep_index = layer_names.index(sweep_label)

current_material, current_m = layers[sweep_index]
sweep_materials = st.multiselect("Materials to compare", material_names,
                                 default=[current_material])
max_mm = st.number_input("Sweep up to thickness (mm)", min_value=0.1,
                         value=max(current_m * 1000 * 2, 0.1))

# 21 evenly spaced thicknesses from 0 to max_mm
thicknesses_mm = [max_mm * i / 20 for i in range(21)]
thicknesses_m = [mm / 1000 for mm in thicknesses_mm]

if sweep_materials:
    columns = {"Thickness (mm)": thicknesses_mm}  # one Tj column per material
    for material in sweep_materials:
        columns[material] = sweep_thickness(
            layers, sweep_index, material, thicknesses_m, current_a,
            rds_on_ohm, area_m2, h, heatsink_area_m2, t_ambient_c)
    st.line_chart(pd.DataFrame(columns), x="Thickness (mm)",
                  y=sweep_materials, y_label="Tj (°C)")
    st.caption("1D model: heat does not spread sideways, so a thicker layer "
               "always reads hotter.")
else:
    st.write("Pick at least one material.")

# --- Substrate comparison ---
st.header("Substrate comparison")

substrate_rows = []
for name, rth, substrate_tj in compare_substrates(
        layers, layer_names.index("Substrate"), current_a, rds_on_ohm,
        area_m2, h, heatsink_area_m2, t_ambient_c):
    substrate_rows.append({
        "Substrate": name,
        "Substrate Rth (°C/W)": round(rth, 3),
        "Tj (°C)": round(substrate_tj, 2),
    })
st.table(substrate_rows)
st.bar_chart(pd.DataFrame(substrate_rows), x="Substrate",
             y="Substrate Rth (°C/W)")
st.caption("Typical thicknesses: Al2O3 and AlN 0.63 mm, Si3N4 0.32 mm. "
           "IMS is 35 µm copper + 0.1 mm insulator + 1.5 mm aluminum.")

# --- Double-sided cooling ---
st.header("Double-sided cooling")

top_heatsink_cm2 = st.number_input("Top heatsink surface area (cm²)",
                                   min_value=1.0, value=heatsink_cm2)

double_tj, bottom_rth, top_rth = double_sided_temp(
    current_a, rds_on_ohm, layers, area_m2, h, heatsink_area_m2,
    top_heatsink_cm2 / 1e4, t_ambient_c)

col1, col2, col3 = st.columns(3)
col1.metric("Tj, one side", f"{tj:.1f} °C")
col2.metric("Tj, two sides", f"{double_tj:.1f} °C",
            f"{double_tj - tj:.1f} °C", delta_color="inverse")
col3.metric("Total Rth, two sides",
            f"{parallel_rth(bottom_rth, top_rth):.2f} °C/W")
st.caption(f"Bottom path {bottom_rth:.2f} °C/W in parallel with top path "
           f"{top_rth:.2f} °C/W. The top path copies the layers below the "
           "die. The rest of this page is one-sided.")

# --- Compare with a measurement ---
st.header("Compare with measured data")
st.write("Upload a CSV with two columns: time_s, temp_c")

# The sensor sits somewhere in the stack, not on the die.
# It only "sees" the rise across the resistances between it and the air.
spots = [f"Below {label}" for label, material, mm in default_layers]
spot = st.selectbox("Where is the sensor?", spots, index=len(spots) - 1)

first_after = spots.index(spot) + 1  # first resistance past the sensor
rth_to_air = sum(rth for name, rth in rth_list[first_after:])
predicted_c = t_ambient_c + power_w * rth_to_air

uploaded = st.file_uploader("Measured temperatures (CSV)", type="csv")

if uploaded is not None:
    data = pd.read_csv(uploaded)
    if "time_s" not in data.columns or "temp_c" not in data.columns:
        st.error("The CSV needs the column names time_s and temp_c.")
    elif data.empty:
        st.error("The CSV has no readings.")
    else:
        # The model is steady-state, so only use the end of the run
        last = data["temp_c"].tail(10)
        measured_c = last.mean()
        error_c = predicted_c - measured_c

        col1, col2, col3 = st.columns(3)
        col1.metric("Predicted at sensor", f"{predicted_c:.1f} °C")
        col2.metric("Measured (last 10 avg)", f"{measured_c:.1f} °C")
        col3.metric("Error (pred - meas)", f"{error_c:+.1f} °C")

        if last.max() - last.min() > 0.5:
            st.warning("Temperature is still changing, so it is not steady "
                       "yet. Record for longer.")

        data["predicted_c"] = predicted_c  # flat line for comparison
        st.line_chart(data, x="time_s", y=["temp_c", "predicted_c"])
