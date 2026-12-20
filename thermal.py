def junction_temp(power_w, rth_c_per_w, t_ambient_c):
    """Return the junction temperature in degrees C.

    power_w      -- power lost as heat in the chip, in watts (W)
    rth_c_per_w  -- total thermal resistance, junction to ambient, in C/W
    t_ambient_c  -- surrounding air temperature, in degrees C

    Formula: Tj = T_ambient + P * Rth
    """
    # Temperature rise above ambient = power * thermal resistance
    return t_ambient_c + power_w * rth_c_per_w


# Thermal conductivity k, in W/(m*K), at about room temperature.
# These are typical values. Real parts vary with grade and temperature,
# so use the datasheet number when you have one.
MATERIALS = {
    "silicon": 150,
    "SiC": 370,
    "GaN": 130,
    "SAC305": 58,      # lead-free solder
    "copper": 400,
    "aluminum": 205,   # heatsink alloys are roughly 170-220
    "Al2O3": 24,       # alumina ceramic
    "AlN": 170,        # aluminum nitride ceramic
    "Si3N4": 80,       # silicon nitride ceramic (varies a lot by grade)
    "FR4": 0.3,        # normal PCB material, a poor conductor
    "thermal_pad": 3,
    "IMS_dielectric": 3,  # polymer insulator in an IMS board (about 1-8)
}


# Typical substrates, each as a list of (material name, thickness in meters).
# Copper on the ceramic plates is left out: it adds very little resistance.
SUBSTRATES = {
    "Al2O3": [("Al2O3", 0.00063)],
    "AlN": [("AlN", 0.00063)],
    "Si3N4": [("Si3N4", 0.00032)],  # strong, so it can be made thinner
    "IMS": [("copper", 0.000035),          # circuit copper
            ("IMS_dielectric", 0.0001),    # electrical insulator
            ("aluminum", 0.0015)],         # metal base
}


def layer_rth(thickness_m, k, area_m2):
    """Return the thermal resistance of one flat layer, in C/W.

    thickness_m -- layer thickness in meters
    k           -- thermal conductivity in W/(m*K)
    area_m2     -- area the heat flows through, in square meters
    """
    return thickness_m / (k * area_m2)


def stack_rth(layers, area_m2):
    """Return the total thermal resistance of layers in series, in C/W.

    layers  -- list of (material name, thickness in meters)
    area_m2 -- area the heat flows through, in square meters
    """
    total = 0
    for material, thickness_m in layers:
        total += layer_rth(thickness_m, MATERIALS[material], area_m2)
    return total


def heatsink_rth(h, area_m2):
    """Return the thermal resistance from a surface to the air, in C/W.

    h       -- convection coefficient in W/(m^2*K)
    area_m2 -- surface area touching the air, in square meters
    """
    return 1 / (h * area_m2)


def conduction_loss(current_a, rds_on_ohm):
    """Return the heat made by a MOSFET that is on, in watts.

    current_a  -- current through the MOSFET, in amps
    rds_on_ohm -- on-resistance, in ohms
    """
    return current_a ** 2 * rds_on_ohm


def junction_temp_from_stack(current_a, rds_on_ohm, layers, area_m2,
                             h, heatsink_area_m2, t_ambient_c):
    """Return (Tj in degrees C, list of (name, Rth in C/W)).

    The list goes from the die side to the air, so the biggest Rth
    in it is the bottleneck.

    layers           -- list of (material name, thickness in meters)
    area_m2          -- area heat flows through in the solid layers
    h                -- convection coefficient in W/(m^2*K)
    heatsink_area_m2 -- heatsink surface area touching the air
    t_ambient_c      -- air temperature in degrees C
    """
    # Resistance of each solid layer
    rth_list = []
    for material, thickness_m in layers:
        rth = layer_rth(thickness_m, MATERIALS[material], area_m2)
        rth_list.append((material, rth))

    # Last step: from the heatsink surface into the air
    rth_air = heatsink_rth(h, heatsink_area_m2)
    rth_list.append(("convection", rth_air))

    total_rth = stack_rth(layers, area_m2) + rth_air
    power_w = conduction_loss(current_a, rds_on_ohm)
    tj = junction_temp(power_w, total_rth, t_ambient_c)

    return tj, rth_list


def sweep_thickness(layers, layer_index, material, thicknesses_m, current_a,
                    rds_on_ohm, area_m2, h, heatsink_area_m2, t_ambient_c):
    """Return one Tj (degrees C) for each thickness of one layer.

    Only the layer at layer_index changes. All other layers stay the same.

    layers        -- list of (material name, thickness in meters)
    layer_index   -- which layer to change (0 = the die)
    material      -- material to use for that layer
    thicknesses_m -- list of thicknesses to try, in meters
    The rest are the same as in junction_temp_from_stack.
    """
    tj_list = []
    for thickness_m in thicknesses_m:
        trial = list(layers)  # copy, so the original stack is not changed
        trial[layer_index] = (material, thickness_m)
        tj, rth_list = junction_temp_from_stack(
            current_a, rds_on_ohm, trial, area_m2, h, heatsink_area_m2,
            t_ambient_c)
        tj_list.append(tj)
    return tj_list


def compare_substrates(layers, substrate_index, current_a, rds_on_ohm,
                       area_m2, h, heatsink_area_m2, t_ambient_c):
    """Return a list of (name, substrate Rth in C/W, Tj in degrees C).

    Each option in SUBSTRATES takes the place of the layer at
    substrate_index. All other layers stay the same.
    The rest are the same as in junction_temp_from_stack.
    """
    results = []
    for name, substrate_layers in SUBSTRATES.items():
        above = layers[:substrate_index]
        below = layers[substrate_index + 1:]
        trial = above + substrate_layers + below
        tj, rth_list = junction_temp_from_stack(
            current_a, rds_on_ohm, trial, area_m2, h, heatsink_area_m2,
            t_ambient_c)
        results.append((name, stack_rth(substrate_layers, area_m2), tj))
    return results


def parallel_rth(rth_a, rth_b):
    """Return the total of two thermal resistances in parallel, in C/W."""
    return rth_a * rth_b / (rth_a + rth_b)


def double_sided_temp(current_a, rds_on_ohm, layers, area_m2, h,
                      heatsink_area_m2, top_heatsink_area_m2, t_ambient_c):
    """Return (Tj in degrees C, bottom path Rth, top path Rth).

    Heat leaves the die two ways at once. The bottom path is the normal
    stack. The top path is assumed to copy it without the die (layers[0]),
    with its own heatsink.

    top_heatsink_area_m2 -- top heatsink surface area touching the air
    The rest are the same as in junction_temp_from_stack.
    """
    bottom = stack_rth(layers, area_m2) + heatsink_rth(h, heatsink_area_m2)
    top = (stack_rth(layers[1:], area_m2)
           + heatsink_rth(h, top_heatsink_area_m2))

    power_w = conduction_loss(current_a, rds_on_ohm)
    tj = junction_temp(power_w, parallel_rth(bottom, top), t_ambient_c)
    return tj, bottom, top


def rds_at_temp(rds_25_ohm, alpha_per_c, temp_c):
    """Return the MOSFET on-resistance at a given temperature, in ohms.

    rds_25_ohm  -- on-resistance at 25 C (the datasheet number), in ohms
    alpha_per_c -- how fast Rds rises, per degree C (about 0.005 for silicon)
    temp_c      -- junction temperature, in degrees C

    Formula: Rds(T) = Rds_25 * (1 + alpha * (T - 25))
    """
    return rds_25_ohm * (1 + alpha_per_c * (temp_c - 25))


def electro_thermal_tj(current_a, rds_25_ohm, alpha_per_c, total_rth,
                       t_ambient_c, tolerance_c=0.01, max_loops=1000):
    """Return (Tj in degrees C, Rds at that Tj in ohms, loops used).

    Hotter chip -> higher Rds -> more I^2 * R heat -> hotter chip.
    We guess Tj, compute the heat, compute a new Tj, and repeat
    until Tj stops changing by more than tolerance_c.

    If Tj never settles, that is thermal runaway: the chip keeps
    heating until it fails. Then this returns (None, None, max_loops).

    total_rth -- junction-to-ambient thermal resistance, in C/W
    """
    tj = t_ambient_c  # first guess: the chip is at air temperature

    for loop in range(1, max_loops + 1):
        rds = rds_at_temp(rds_25_ohm, alpha_per_c, tj)
        power_w = conduction_loss(current_a, rds)
        new_tj = junction_temp(power_w, total_rth, t_ambient_c)

        # Settled: this loop barely changed the answer
        if abs(new_tj - tj) < tolerance_c:
            return new_tj, rds_at_temp(rds_25_ohm, alpha_per_c, new_tj), loop

        tj = new_tj

    # Ran out of loops without settling -> runaway
    return None, None, max_loops
