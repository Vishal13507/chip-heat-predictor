def junction_temp(power_w, rth_c_per_w, t_ambient_c):
    """Return the junction temperature in degrees C.

    power_w      -- power lost as heat in the chip, in watts (W)
    rth_c_per_w  -- total thermal resistance, junction to ambient, in C/W
    t_ambient_c  -- surrounding air temperature, in degrees C

    Formula: Tj = T_ambient + P * Rth
    """
    # Temperature rise above ambient = power * thermal resistance
    return t_ambient_c + power_w * rth_c_per_w
