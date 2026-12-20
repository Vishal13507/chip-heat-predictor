from math import isclose

from thermal import (
    MATERIALS,
    conduction_loss,
    heatsink_rth,
    junction_temp,
    junction_temp_from_stack,
    layer_rth,
    stack_rth,
)

# isclose() is used because decimals in Python have tiny rounding errors,
# so == can fail even when the math is right.


def test_junction_temp():
    # 25 C + 5 W * 8 C/W = 25 + 40 = 65 C
    assert junction_temp(5, 8, 25) == 65


def test_layer_rth():
    # 0.001 m / (400 * 0.0001 m^2) = 0.001 / 0.04 = 0.025 C/W
    assert isclose(layer_rth(0.001, 400, 0.0001), 0.025)


def test_stack_rth():
    # copper:      0.001  / (400 * 0.0001) = 0.025 C/W
    # thermal pad: 0.0003 / (3 * 0.0001)   = 1.0   C/W
    # total = 1.025 C/W
    layers = [("copper", 0.001), ("thermal_pad", 0.0003)]
    assert isclose(stack_rth(layers, 0.0001), 1.025)


def test_heatsink_rth():
    # 1 / (10 * 0.01) = 1 / 0.1 = 10 C/W
    assert isclose(heatsink_rth(10, 0.01), 10)


def test_conduction_loss():
    # 10^2 A * 0.02 ohm = 2 W
    assert isclose(conduction_loss(10, 0.02), 2)


def test_junction_temp_from_stack():
    # P = 2 W, layers = 1.025 C/W, convection = 10 C/W
    # Tj = 25 + 2 * 11.025 = 47.05 C
    layers = [("copper", 0.001), ("thermal_pad", 0.0003)]
    tj, rth_list = junction_temp_from_stack(
        current_a=10, rds_on_ohm=0.02, layers=layers, area_m2=0.0001,
        h=10, heatsink_area_m2=0.01, t_ambient_c=25)

    assert isclose(tj, 47.05)

    names = [name for name, rth in rth_list]
    assert names == ["copper", "thermal_pad", "convection"]
    assert isclose(rth_list[0][1], 0.025)
    assert isclose(rth_list[1][1], 1.0)
    assert isclose(rth_list[2][1], 10)


def test_materials():
    names = ["silicon", "SiC", "GaN", "SAC305", "copper", "aluminum",
             "Al2O3", "AlN", "Si3N4", "FR4", "thermal_pad"]
    for name in names:
        assert MATERIALS[name] > 0


# Lets you run this file directly with: python3 test_thermal.py
if __name__ == "__main__":
    test_junction_temp()
    test_layer_rth()
    test_stack_rth()
    test_heatsink_rth()
    test_conduction_loss()
    test_junction_temp_from_stack()
    test_materials()
    print("All tests passed")
