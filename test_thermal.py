from math import isclose

from thermal import (
    MATERIALS,
    compare_substrates,
    conduction_loss,
    double_sided_temp,
    electro_thermal_tj,
    heatsink_rth,
    junction_temp,
    junction_temp_from_stack,
    layer_rth,
    parallel_rth,
    rds_at_temp,
    stack_rth,
    sweep_thickness,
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


def test_sweep_thickness():
    # P = 2 W, convection = 10 C/W, copper layer = 0.025 C/W
    # pad 0.3 mm = 1 C/W -> Tj = 25 + 2 * 11.025 = 47.05 C
    # pad 0.6 mm = 2 C/W -> Tj = 25 + 2 * 12.025 = 49.05 C
    layers = [("copper", 0.001), ("thermal_pad", 0.0003)]
    tj_list = sweep_thickness(
        layers, 1, "thermal_pad", [0.0003, 0.0006], current_a=10,
        rds_on_ohm=0.02, area_m2=0.0001, h=10, heatsink_area_m2=0.01,
        t_ambient_c=25)

    assert isclose(tj_list[0], 47.05)
    assert isclose(tj_list[1], 49.05)
    assert layers[1] == ("thermal_pad", 0.0003)  # original not changed


def test_compare_substrates():
    # area = 0.0001 m^2, copper = 0.025 C/W, convection = 10 C/W, P = 2 W
    # Al2O3: 0.00063 / (24 * 0.0001) = 0.2625 C/W
    # Tj = 25 + 2 * (0.025 + 0.2625 + 10) = 45.575 C
    layers = [("copper", 0.001), ("FR4", 0.0016)]
    results = compare_substrates(
        layers, 1, current_a=10, rds_on_ohm=0.02, area_m2=0.0001, h=10,
        heatsink_area_m2=0.01, t_ambient_c=25)

    names = [name for name, rth, tj in results]
    assert names == ["Al2O3", "AlN", "Si3N4", "IMS"]
    assert isclose(results[0][1], 0.2625)
    assert isclose(results[0][2], 45.575)
    assert layers[1] == ("FR4", 0.0016)  # original not changed


def test_parallel_rth():
    # two equal paths give half: 10 and 10 -> 5 C/W
    assert isclose(parallel_rth(10, 10), 5)


def test_double_sided_temp():
    # bottom = 0.025 + 1 + 10 = 11.025 C/W, top (no die) = 1 + 10 = 11 C/W
    # total = 11.025 * 11 / 22.025, P = 2 W
    layers = [("copper", 0.001), ("thermal_pad", 0.0003)]
    tj, bottom, top = double_sided_temp(
        current_a=10, rds_on_ohm=0.02, layers=layers, area_m2=0.0001, h=10,
        heatsink_area_m2=0.01, top_heatsink_area_m2=0.01, t_ambient_c=25)

    assert isclose(bottom, 11.025)
    assert isclose(top, 11)
    assert isclose(tj, 25 + 2 * 11.025 * 11 / 22.025)


def test_rds_at_temp():
    # 0.02 ohm * (1 + 0.005 * (125 - 25)) = 0.02 * 1.5 = 0.03 ohm
    assert isclose(rds_at_temp(0.02, 0.005, 125), 0.03)


def test_electro_thermal_no_alpha():
    # alpha = 0 means Rds never changes, so we get the old answer: 47.05 C
    tj, rds, loops = electro_thermal_tj(10, 0.02, 0, 11.025, 25)
    assert isclose(tj, 47.05)


def test_electro_thermal_matches_hand_math():
    # Tj - Ta = Rth * I^2 * Rds_25 * (1 + alpha * (Tj - 25))
    # Let k = Rth * I^2 * Rds_25 = 11.025 * 100 * 0.02 = 22.05
    # Solve for Tj: Tj = (Ta + k * (1 - 25 * alpha)) / (1 - k * alpha)
    #             = (25 + 22.05 * 0.875) / (1 - 0.11025) = 49.78 C
    k = 22.05
    exact = (25 + k * (1 - 25 * 0.005)) / (1 - k * 0.005)
    tj, rds, loops = electro_thermal_tj(10, 0.02, 0.005, 11.025, 25)
    assert isclose(tj, exact, abs_tol=0.01)
    assert tj > 47.05  # hotter than the fixed-Rds answer


def test_electro_thermal_runaway():
    # k * alpha = 11.025 * 40^2 * 0.02 * 0.005 = 1.76, which is >= 1
    # so each loop adds more heat than the last: no answer
    tj, rds, loops = electro_thermal_tj(40, 0.02, 0.005, 11.025, 25)
    assert tj is None


# Lets you run this file directly with: python3 test_thermal.py
if __name__ == "__main__":
    test_junction_temp()
    test_layer_rth()
    test_stack_rth()
    test_heatsink_rth()
    test_conduction_loss()
    test_junction_temp_from_stack()
    test_materials()
    test_sweep_thickness()
    test_compare_substrates()
    test_parallel_rth()
    test_double_sided_temp()
    test_rds_at_temp()
    test_electro_thermal_no_alpha()
    test_electro_thermal_matches_hand_math()
    test_electro_thermal_runaway()
    print("All tests passed")
