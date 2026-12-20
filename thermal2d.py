"""Simple 2D finite-difference thermal model.

We look at a side cut (cross-section) of one plate:

        die (heat goes in here)
          ______
    ------########------   <- top: only the die part gets heat
    |                  |   <- sides: insulated (no heat leaves)
    |      plate       |
    |                  |
    --------------------   <- bottom: held at T_sink (the heatsink)

The plate is cut into small square cells. Each cell has one temperature.
Heat flows between touching cells like current through resistors.
We keep updating every cell until the temperatures stop changing.
"""

from thermal import layer_rth


def solve_plate_2d(power_w, k, plate_width_m, thickness_m, die_width_m,
                   depth_m, t_sink_c, cells_across=40, tolerance_c=1e-6,
                   max_loops=50000):
    """Return (hottest temperature in C, grid of temperatures, loops used).

    power_w       -- heat going into the top of the plate from the die, in W
    k             -- thermal conductivity of the plate, in W/(m*K)
    plate_width_m -- width of the plate, in meters
    thickness_m   -- thickness of the plate, in meters
    die_width_m   -- width of the die sitting in the middle of the top
    depth_m       -- size of everything into the page, in meters
    t_sink_c      -- temperature of the bottom face, in degrees C
    cells_across  -- number of cells across the width (more = more exact,
                     but slower)

    grid[row][col]: row 0 is the top, the last row is the bottom.
    If it does not settle in max_loops, returns (None, grid, max_loops).
    """
    # Square cells: same size (dx) in both directions
    dx = plate_width_m / cells_across
    cols = cells_across
    rows = max(1, round(thickness_m / dx))

    # Conductance between two touching square cells, in W/K.
    # G = k * (face area) / (distance) = k * (dx * depth) / dx = k * depth
    g = k * depth_m

    # Bottom cells connect to the heatsink through half a cell
    # (from the cell center down to the bottom face), so 2x the conductance.
    g_sink = 2 * k * depth_m

    # Which top cells sit under the die? (die is centered)
    die_cells = max(1, round(die_width_m / dx))
    first_die_col = (cols - die_cells) // 2
    heat_per_cell = power_w / die_cells

    # Start with every cell at the heatsink temperature
    grid = [[t_sink_c] * cols for _ in range(rows)]

    for loop in range(1, max_loops + 1):
        biggest_change = 0

        for r in range(rows):
            for c in range(cols):
                # Energy balance for this cell:
                #   heat in from source + sum(G * (T_neighbor - T)) = 0
                # Solve for T:
                #   T = (heat in + sum(G * T_neighbor)) / sum(G)
                sum_g = 0
                sum_g_t = 0

                # Neighbors that exist. A missing neighbor = insulated edge.
                if r > 0:
                    sum_g += g
                    sum_g_t += g * grid[r - 1][c]
                if r < rows - 1:
                    sum_g += g
                    sum_g_t += g * grid[r + 1][c]
                if c > 0:
                    sum_g += g
                    sum_g_t += g * grid[r][c - 1]
                if c < cols - 1:
                    sum_g += g
                    sum_g_t += g * grid[r][c + 1]

                # Bottom row also talks to the heatsink
                if r == rows - 1:
                    sum_g += g_sink
                    sum_g_t += g_sink * t_sink_c

                # Top row under the die gets heat
                heat_in = 0
                if r == 0 and first_die_col <= c < first_die_col + die_cells:
                    heat_in = heat_per_cell

                new_t = (heat_in + sum_g_t) / sum_g
                biggest_change = max(biggest_change, abs(new_t - grid[r][c]))
                grid[r][c] = new_t  # use the new value right away

        # Settled: no cell moved more than tolerance_c this loop
        if biggest_change < tolerance_c:
            hottest = max(max(row) for row in grid)
            return hottest, grid, loop

    return None, grid, max_loops


def die_size_error(power_w, k, plate_width_m, thickness_m, depth_m,
                   t_sink_c, die_widths_m, cells_across=40):
    """Compare the 1D model with the 2D model for several die widths.

    Returns a list of rows, one per die width:
        (die width in m, 1D temp rise in C, 2D temp rise in C, 1D error in %)

    The 1D model uses only the die area: it assumes heat goes straight
    down and never spreads sideways. That is what the main app does.
    The 2D model lets heat spread, so it is the "truth" here.
    Error = (1D rise - 2D rise) / 2D rise * 100. Positive = 1D too hot.
    """
    dx = plate_width_m / cells_across
    rows = []

    for die_width_m in die_widths_m:
        hottest, grid, loops = solve_plate_2d(
            power_w, k, plate_width_m, thickness_m, die_width_m, depth_m,
            t_sink_c, cells_across)
        rise_2d = hottest - t_sink_c

        # Use the die width the grid really used (a whole number of cells)
        die_cells = max(1, round(die_width_m / dx))
        die_area_m2 = die_cells * dx * depth_m

        # Fair comparison: the 2D hottest cell sits at a cell center, half a
        # cell below the top face, so its path down is thickness - dx / 2.
        # Give the 1D model the same path length.
        rise_1d = power_w * layer_rth(thickness_m - dx / 2, k, die_area_m2)

        error_pct = (rise_1d - rise_2d) / rise_2d * 100
        rows.append((die_width_m, rise_1d, rise_2d, error_pct))

    return rows
