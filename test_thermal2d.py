from math import isclose

from thermal import layer_rth
from thermal2d import die_size_error, solve_plate_2d

# A copper plate, 10 mm wide, 2 mm thick, 10 mm deep, 10 W in, sink at 25 C
K = 400
WIDTH = 0.010
THICK = 0.002
DEPTH = 0.010
POWER = 10
T_SINK = 25


def test_full_width_die_matches_1d():
    # Die covers the whole top -> heat goes straight down -> pure 1D.
    hottest, grid, loops = solve_plate_2d(POWER, K, WIDTH, THICK, WIDTH,
                                          DEPTH, T_SINK)
    # Cell temperatures are at cell centers, so the top cell sits half a
    # cell (dx / 2) below the top face. Its 1D path is THICK - dx / 2.
    dx = WIDTH / 40
    rth = layer_rth(THICK - dx / 2, K, WIDTH * DEPTH)
    assert isclose(hottest, T_SINK + POWER * rth, rel_tol=1e-3)


def test_small_die_is_between_the_two_1d_guesses():
    # Die is 2 mm wide on a 10 mm plate -> heat spreads sideways.
    die = 0.002
    hottest, grid, loops = solve_plate_2d(POWER, K, WIDTH, THICK, die,
                                          DEPTH, T_SINK)
    # 1D using only the die area: ignores spreading -> too hot
    too_hot = T_SINK + POWER * layer_rth(THICK, K, die * DEPTH)
    # 1D using the whole plate area: perfect spreading -> too cold
    too_cold = T_SINK + POWER * layer_rth(THICK, K, WIDTH * DEPTH)
    assert too_cold < hottest < too_hot


def test_heat_in_equals_heat_out():
    # Energy check: all 10 W must leave through the bottom face.
    hottest, grid, loops = solve_plate_2d(POWER, K, WIDTH, THICK, 0.002,
                                          DEPTH, T_SINK)
    g_sink = 2 * K * DEPTH
    heat_out = sum(g_sink * (t - T_SINK) for t in grid[-1])
    assert isclose(heat_out, POWER, rel_tol=1e-3)


def test_1d_error_shrinks_as_die_grows():
    # Small die: lots of sideways spreading -> 1D is far too hot.
    # Full-width die: no spreading -> 1D and 2D agree.
    widths = [0.001, 0.003, 0.005, 0.010]
    rows = die_size_error(POWER, K, WIDTH, THICK, DEPTH, T_SINK, widths)
    errors = [error_pct for width, rise_1d, rise_2d, error_pct in rows]
    assert errors[0] > errors[1] > errors[2] > errors[3]
    assert errors[0] > 0
    assert abs(errors[3]) < 0.5  # full width: within half a percent


# Lets you run this file directly with: python3 test_thermal2d.py
if __name__ == "__main__":
    test_full_width_die_matches_1d()
    test_small_die_is_between_the_two_1d_guesses()
    test_heat_in_equals_heat_out()
    test_1d_error_shrinks_as_die_grows()
    print("All 2D tests passed")
