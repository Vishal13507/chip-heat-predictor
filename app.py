"""Streamlit web app for the 1D thermal calculator.

Run it with:  streamlit run app.py
All the physics lives in thermal.py. This file only handles the screen.
Colors and fonts live in .streamlit/config.toml.
"""

import pandas as pd
import streamlit as st

from thermal import (MATERIALS, compare_substrates, conduction_loss,
                     double_sided_temp, electro_thermal_tj,
                     junction_temp_from_stack, parallel_rth,
                     sweep_thickness)
from thermal2d import die_size_error, solve_plate_2d
from visuals import flow_chart, heat_map, pretty, stack_drawing

st.set_page_config(page_title="Chip Heat Predictor",
                   page_icon="assets/logo.svg")
st.logo("assets/logo.svg", size="large")

logo_col, title_col = st.columns([1, 6], vertical_alignment="center")
logo_col.image("assets/logo.svg", width=80)  # pixels
title_col.title("Chip Heat Predictor")
title_col.caption("How hot will your transistor get? "
                  "Change any number and see.")

# Empty box near the top. It is filled after the math is done.
summary = st.container()

# R_ds(on) with a real subscript. Streamlit reads $...$ as math.
RDS = r"$R_{ds(on)}$"

# --- Inputs: MOSFET and air (left sidebar) ---
st.sidebar.header("Your transistor")
current_a = st.sidebar.number_input("Current (A)", min_value=0.0, value=10.0)
rds_on_mohm = st.sidebar.number_input(f"On-resistance {RDS} (mOhm)",
                                      min_value=0.0, value=7.0)
t_ambient_c = st.sidebar.number_input("Ambient temperature (°C)", value=25.0)

# Rds_on grows as the chip heats up, which makes more heat (a feedback loop)
self_heating = st.sidebar.toggle(f"{RDS} rises with heat", value=False,
                                 help=f"Treat {RDS} above as the 25 °C "
                                      "datasheet value.")
alpha_per_c = st.sidebar.number_input(
    "Rise per °C (alpha, 1/°C)", min_value=0.0, value=0.005, step=0.001,
    format="%.3f", disabled=not self_heating,
    help=f"0.005 means {RDS} is 1.5x larger at 125 °C than at 25 °C.")

st.sidebar.header("Cooling")
area_mm2 = st.sidebar.number_input("Heat flow area (mm²)", min_value=1.0,
                                   value=25.0)
h = st.sidebar.number_input("Airflow h (W/m²K)", min_value=1.0, value=10.0,
                            help="About 10 for still air, higher with a fan.")
heatsink_cm2 = st.sidebar.number_input("Heatsink surface area (cm²)",
                                       min_value=1.0, value=100.0)

# --- Inputs: the layers, from the die down to the heatsink ---
layer_box = st.expander("Edit the layers (die to heatsink)")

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
    left, right = layer_box.columns(2)
    material = left.selectbox(f"{label} material", material_names,
                              index=material_names.index(default_material),
                              format_func=pretty)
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

# --- Main results, shown in the box at the top ---
col1, col2, col3 = summary.columns(3)

if self_heating:
    hot_tj, hot_rds_ohm, loops = electro_thermal_tj(
        current_a, rds_on_ohm, alpha_per_c, total_rth, t_ambient_c)

    if hot_tj is None:
        col1.metric("Junction temperature", "Runaway", border=True)
        col2.metric("Heat produced", "keeps rising", border=True)
        summary.error("**Thermal runaway.** Each degree hotter adds more heat "
                      "than the cooling can remove, so Tj never settles. "
                      "Lower the current or improve the cooling.")
    else:
        # delta = how much hotter than if R_ds(on) stayed fixed
        col1.metric("Junction temperature", f"{hot_tj:.1f} °C",
                    f"{hot_tj - tj:+.1f} °C from self-heating",
                    delta_color="inverse", border=True)
        col2.metric("Heat produced",
                    f"{conduction_loss(current_a, hot_rds_ohm):.2f} W",
                    border=True)
        summary.caption(f"{RDS} rose from {rds_on_mohm:.2f} to "
                        f"{hot_rds_ohm * 1000:.2f} mOhm. Settled in {loops} "
                        f"loops. The tabs below keep {RDS} fixed.")
else:
    col1.metric("Junction temperature", f"{tj:.1f} °C", border=True)
    col2.metric("Heat produced", f"{power_w:.2f} W", border=True)

col3.metric("Thermal resistance", f"{total_rth:.2f} °C/W", border=True)

# Warn when the answer is hotter than a real part could survive
shown_tj = hot_tj if self_heating else tj  # None means runaway
if shown_tj is not None and shown_tj > 175:
    summary.warning("Above 175 °C a real chip would likely fail. Most silicon "
                    "and SiC parts are rated for 150 to 175 °C. Check the "
                    "datasheet, then lower the current or improve cooling.")

breakdown_tab, sweep_tab, cooling_tab, die_tab, measure_tab = st.tabs(
    ["Breakdown", "Thickness sweep", "Substrate & cooling", "1D vs 2D",
     "Measured data"])

# --- Breakdown: what each layer adds ---
# Same order as rth_list: five layers, then convection
layer_names = [label for label, material, mm in default_layers]
labels = layer_names + ["Convection"]

rows = []
for label, (name, rth) in zip(labels, rth_list):
    rows.append({
        "Layer": label,
        "Material": pretty(name),
        "Rth (°C/W)": round(rth, 3),
        "Temp rise (°C)": round(power_w * rth, 2),
    })

# The biggest resistance is the bottleneck
worst = max(rows, key=lambda row: row["Rth (°C/W)"])

with breakdown_tab:
    st.info(f"**{worst['Layer']}** holds back the most heat "
            f"({worst['Rth (°C/W)']} °C/W). Improve it first.")
    # temperature drop across each resistance = power * Rth
    drops_c = [power_w * rth for name, rth in rth_list]
    materials = [material for material, thickness_m in layers]
    st.image(stack_drawing(layer_names, materials, drops_c, tj, t_ambient_c),
             width="stretch")
    st.caption("Color shows temperature. Thicknesses are not to scale.")

    st.subheader("How the number is made")
    st.image(flow_chart(current_a, rds_on_mohm, power_w, total_rth,
                        t_ambient_c, tj), width="stretch")

    with st.expander("See the table"):
        st.table(rows)

# --- Sweep: change one layer and watch Tj ---
with sweep_tab:
    sweep_label = st.selectbox("Layer to sweep", layer_names,
                               index=layer_names.index("Thermal pad"))
    sweep_index = layer_names.index(sweep_label)

    current_material, current_m = layers[sweep_index]
    sweep_materials = st.multiselect("Materials to compare", material_names,
                                     default=[current_material],
                                     format_func=pretty)
    max_mm = st.number_input("Sweep up to thickness (mm)", min_value=0.1,
                             value=max(current_m * 1000 * 2, 0.1))

    # 21 evenly spaced thicknesses from 0 to max_mm
    thicknesses_mm = [max_mm * i / 20 for i in range(21)]
    thicknesses_m = [mm / 1000 for mm in thicknesses_mm]

    if sweep_materials:
        columns = {"Thickness (mm)": thicknesses_mm}  # one Tj column each
        for material in sweep_materials:
            columns[pretty(material)] = sweep_thickness(
                layers, sweep_index, material, thicknesses_m, current_a,
                rds_on_ohm, area_m2, h, heatsink_area_m2, t_ambient_c)
        st.line_chart(pd.DataFrame(columns), x="Thickness (mm)",
                      y=[pretty(m) for m in sweep_materials], y_label="Tj (°C)")
        st.caption("1D model: heat does not spread sideways, so a thicker "
                   "layer always reads hotter.")
    else:
        st.write("Pick at least one material.")

# --- Substrate comparison and double-sided cooling ---
with cooling_tab:
    st.subheader("Which substrate?")

    substrate_rows = []
    for name, rth, substrate_tj in compare_substrates(
            layers, layer_names.index("Substrate"), current_a, rds_on_ohm,
            area_m2, h, heatsink_area_m2, t_ambient_c):
        substrate_rows.append({
            "Substrate": pretty(name),
            "Substrate Rth (°C/W)": round(rth, 3),
            "Tj (°C)": round(substrate_tj, 2),
        })
    st.bar_chart(pd.DataFrame(substrate_rows), x="Substrate",
                 y="Substrate Rth (°C/W)")
    st.table(substrate_rows)
    st.caption("Typical thicknesses: Al₂O₃ and AlN 0.63 mm, Si₃N₄ 0.32 mm. "
               "IMS is 35 µm copper + 0.1 mm insulator + 1.5 mm aluminum.")

    st.subheader("Cool both sides?")

    top_heatsink_cm2 = st.number_input("Top heatsink surface area (cm²)",
                                       min_value=1.0, value=heatsink_cm2)

    double_tj, bottom_rth, top_rth = double_sided_temp(
        current_a, rds_on_ohm, layers, area_m2, h, heatsink_area_m2,
        top_heatsink_cm2 / 1e4, t_ambient_c)

    col1, col2, col3 = st.columns(3)
    col1.metric("Tj, one side", f"{tj:.1f} °C", border=True)
    col2.metric("Tj, two sides", f"{double_tj:.1f} °C",
                f"{double_tj - tj:.1f} °C", delta_color="inverse",
                border=True)
    col3.metric("Rth, two sides",
                f"{parallel_rth(bottom_rth, top_rth):.2f} °C/W", border=True)
    st.caption(f"Bottom path {bottom_rth:.2f} °C/W in parallel with top path "
               f"{top_rth:.2f} °C/W. The top path copies the layers below the "
               "die. The other tabs are one-sided.")

# --- How wrong is 1D for a small die? ---
@st.cache_data  # the 2D solver is slow-ish, so remember its answers
def die_size_rows():
    # Fixed test plate: copper, 10 mm wide, 2 mm thick, 10 mm deep,
    # 10 W, sink at 25 C. The % error does not depend on the power.
    die_widths_m = [mm / 1000 for mm in range(1, 11)]  # 1 to 10 mm
    return die_size_error(10, 400, 0.010, 0.002, 0.010, 25, die_widths_m)


with die_tab:
    st.subheader("Watch the heat spread")

    die_mm = st.slider("Die width (mm)", min_value=1, max_value=10, value=2)
    # Same test plate as the chart below
    hottest, grid, loops = solve_plate_2d(10, 400, 0.010, 0.002,
                                          die_mm / 1000, 0.010, 25)
    st.image(heat_map(grid, die_mm, 10, 25), width="stretch")
    st.caption("Side cut of a copper plate, 10 mm wide and 2 mm thick, with "
               "10 W going in. Orange is hottest. A small die makes the heat "
               "fan out sideways.")

    st.subheader("When can you trust the 1D model?")

    die_rows = []
    for die_width_m, rise_1d, rise_2d, error_pct in die_size_rows():
        die_rows.append({
            "Die width (mm)": round(die_width_m * 1000),
            "1D rise (°C)": round(rise_1d, 2),
            "2D rise (°C)": round(rise_2d, 2),
            "1D error (%)": round(error_pct, 1),
        })

    st.line_chart(pd.DataFrame(die_rows), x="Die width (mm)",
                  y="1D error (%)", y_label="1D error (%)")
    st.caption("Test plate: copper, 10 mm wide, 2 mm thick. The 1D model "
               "ignores sideways spreading, so a small die reads too hot. "
               "When the die covers the whole plate, 1D and 2D agree.")

    with st.expander("See the table"):
        st.table(die_rows)

# --- Read the uploaded CSV ---
def read_temps(uploaded):
    """Return (data, problem, rows skipped). problem is "" if all is well."""
    try:
        data = pd.read_csv(uploaded)
    except (pd.errors.EmptyDataError, pd.errors.ParserError,
            UnicodeDecodeError):
        return None, ("Could not read this file. Save it as a plain CSV "
                      "(UTF-8) and upload it again."), 0

    # "time_s, temp_c" has a space before temp_c, so trim the names
    data.columns = data.columns.str.strip()
    if "time_s" not in data.columns or "temp_c" not in data.columns:
        return None, "The CSV needs the column names time_s and temp_c.", 0

    # Text or blank temperatures become "missing", then are removed
    data["temp_c"] = pd.to_numeric(data["temp_c"], errors="coerce")
    skipped = data["temp_c"].isna().sum()
    data = data.dropna(subset=["temp_c"])
    if data.empty:
        return None, "The CSV has no temperature readings.", skipped
    return data, "", skipped


# --- Compare with a measurement ---
with measure_tab:
    st.write("Upload a CSV with two columns: time_s, temp_c")

    # The sensor sits somewhere in the stack, not on the die.
    # It only "sees" the rise across the resistances between it and the air.
    spots = [f"Below {label}" for label in layer_names]
    spot = st.selectbox("Where is the sensor?", spots, index=len(spots) - 1)

    first_after = spots.index(spot) + 1  # first resistance past the sensor
    rth_to_air = sum(rth for name, rth in rth_list[first_after:])
    predicted_c = t_ambient_c + power_w * rth_to_air

    uploaded = st.file_uploader("Measured temperatures (CSV)", type="csv")

    if uploaded is not None:
        data, problem, skipped = read_temps(uploaded)
        if problem:
            st.error(problem)
        else:
            if skipped:
                st.warning(f"Skipped {skipped} rows with no number in temp_c.")

            # The model is steady-state, so only use the end of the run
            last = data["temp_c"].tail(10)
            measured_c = last.mean()
            error_c = predicted_c - measured_c

            col1, col2, col3 = st.columns(3)
            col1.metric("Predicted at sensor", f"{predicted_c:.1f} °C")
            col2.metric("Measured (last 10 avg)", f"{measured_c:.1f} °C")
            col3.metric("Error (pred - meas)", f"{error_c:+.1f} °C")

            if last.max() - last.min() > 0.5:
                st.warning("Temperature is still changing, so it is not "
                           "steady yet. Record for longer.")

            data["predicted_c"] = predicted_c  # flat line for comparison
            st.line_chart(data, x="time_s", y=["temp_c", "predicted_c"])
