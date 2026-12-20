"""Drawings for the app, built as SVG text.

SVG is a picture made of shapes: polygons, lines and text, placed with
(x, y) points. y grows downward.
No physics here. The numbers come in already calculated.
"""

LINE = "#8b8b93"   # outlines
TEXT = "#d4d4d8"   # main text
FAINT = "#8b8b93"  # small text
HOT = (232, 130, 92)   # coral (red, green, blue)
COOL = (74, 128, 130)  # muted teal


# Screen names for materials whose code name looks odd. ₂ ₃ ₄ are subscripts.
PRETTY_NAMES = {
    "thermal_pad": "thermal pad",
    "IMS_dielectric": "IMS dielectric",
    "Al2O3": "Al₂O₃",
    "Si3N4": "Si₃N₄",
}


def pretty(name):
    """Return the name to show on screen (unchanged if it is not listed)."""
    return PRETTY_NAMES.get(name, name)


def heat_color(fraction, shade=1.0):
    """Return a color between COOL (fraction 0) and HOT (fraction 1).

    shade below 1 makes it darker, used for the sides of a box.
    """
    fraction = min(max(fraction, 0), 1)
    mixed = [int((c + (h - c) * fraction) * shade) for h, c in zip(HOT, COOL)]
    return f"rgb({mixed[0]},{mixed[1]},{mixed[2]})"


def polygon(points, fill, stroke=LINE):
    """Return one filled shape through a list of (x, y) points."""
    text = " ".join(f"{x},{y}" for x, y in points)
    return (f'<polygon points="{text}" fill="{fill}" stroke="{stroke}" '
            'stroke-width="1.5" stroke-linejoin="round"/>')


def words(x, y, content, size=14, color=TEXT, anchor="start", bold=False):
    """Return one line of text."""
    weight = 600 if bold else 400
    return (f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" '
            f'text-anchor="{anchor}" font-weight="{weight}">{content}</text>')


def slab(cx, y, half_width, height, fraction, stroke=LINE):
    """Return a flat box seen from a corner (isometric view).

    cx, y      -- the far (top) corner of the box
    half_width -- distance from the middle to the left or right corner
    height     -- how tall the sides are
    fraction   -- how hot it is, 0 to 1, which sets the color
    """
    w = half_width
    d = half_width / 2  # depth is half the width, which gives the 3D look

    far = (cx, y)
    right = (cx + w, y + d)
    near = (cx, y + 2 * d)
    left = (cx - w, y + d)

    def down(point):
        return (point[0], point[1] + height)

    return (
        polygon([left, near, down(near), down(left)],
                heat_color(fraction, 0.35), stroke)
        + polygon([near, right, down(right), down(near)],
                  heat_color(fraction, 0.5), stroke)
        + polygon([far, right, near, left],
                  heat_color(fraction, 0.7), stroke)
    )


def fins(cx, y, half_width):
    """Return heatsink fins hanging under the two front edges of a slab."""
    d = half_width / 2
    parts = ""
    for i in range(7):
        step = (i + 0.5) / 7
        # one fin on the left edge and one on the right edge
        for x0 in (cx - half_width, cx + half_width):
            x = x0 + (cx - x0) * step
            top = y + d + d * step
            parts += (f'<path d="M{x} {top} v30" stroke="{LINE}" '
                      'stroke-width="7" stroke-linecap="round"/>')
    return parts


def stack_drawing(layer_names, materials, drops_c, tj_c, t_ambient_c):
    """Return an exploded view of the layers, die on top, as SVG text.

    layer_names -- five names, die first
    materials   -- five material names
    drops_c     -- temperature drop of the five layers, then of the air
    """
    half_widths = [62, 62, 105, 115, 135]
    heights = [16, 7, 18, 14, 22]
    tops = [30, 108, 170, 258, 350]  # y of the far corner of each layer
    cx = 190

    total_rise = tj_c - t_ambient_c
    worst = drops_c.index(max(drops_c))  # biggest drop = bottleneck

    shapes = ""
    labels = ""
    temp = tj_c  # temperature at the top of the current layer
    for i in range(5):
        fraction = (temp - t_ambient_c) / total_rise if total_rise else 0
        outline = "#ffd2bf" if i == worst else LINE
        part = slab(cx, tops[i], half_widths[i], heights[i], fraction, outline)
        if i == 4:
            part = fins(cx, tops[i] + heights[i], half_widths[i]) + part
        # put lower layers first, so the upper ones are drawn over them
        shapes = part + shapes

        y = tops[i] + half_widths[i] / 2  # height of the right corner
        labels += (f'<path d="M{cx + half_widths[i] + 8} {y} H390" '
                   f'stroke="{LINE}" stroke-dasharray="3 4"/>')
        labels += words(400, y - 4, layer_names[i], 15, bold=True)
        labels += words(400, y + 14, f"{pretty(materials[i])} · drops "
                        f"{drops_c[i]:.2f} °C", 12, FAINT)
        labels += words(645, y + 5, f"{temp:.1f} °C", 17,
                        heat_color(fraction), "end", True)
        temp -= drops_c[i]

    air = (words(400, 478, "Air", 15, bold=True)
           + words(400, 496, f"convection drops {drops_c[5]:.2f} °C", 12,
                   "#ffd2bf" if worst == 5 else FAINT)
           + words(645, 487, f"{t_ambient_c:.1f} °C", 17, heat_color(0),
                   "end", True))

    # arrow on the left showing which way the heat goes
    arrow = (f'<path d="M28 60 V430 m-7 -12 l7 12 l7 -12" fill="none" '
             'stroke="#e8825c" stroke-width="3" stroke-linecap="round"/>'
             + words(28, 42, "heat", 13, "#e8825c", "middle"))

    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 655 520" '
            'width="655" height="520" font-family="-apple-system, Helvetica, '
            f'sans-serif">{shapes}{labels}{air}{arrow}</svg>')


def flow_chart(current_a, rds_on_mohm, power_w, total_rth, t_ambient_c, tj_c):
    """Return a left-to-right chart of how Tj is calculated, as SVG text."""
    boxes = [
        ("Current and R<tspan dy='3' font-size='8'>ds(on)</tspan>", f"{current_a:g} A, {rds_on_mohm:g} mΩ"),
        ("Heat  P = I² × R", f"{power_w:.2f} W"),
        ("Rise  P × Rth", f"{power_w * total_rth:.1f} °C"),
        ("Tj = air + rise", f"{tj_c:.1f} °C"),
    ]
    extras = ["", "", f"Rth = {total_rth:.2f} °C/W",
              f"air = {t_ambient_c:g} °C"]

    parts = ""
    for i, ((title, value), extra) in enumerate(zip(boxes, extras)):
        x = 4 + i * 156
        last = i == len(boxes) - 1
        edge = "#e8825c" if last else "#3a3a3f"
        parts += (f'<rect x="{x}" y="8" width="124" height="66" rx="14" '
                  f'fill="#232326" stroke="{edge}" stroke-width="1.5"/>')
        parts += words(x + 62, 32, title, 11, FAINT, "middle")
        parts += words(x + 62, 58, value, 16,
                       "#e8825c" if last else TEXT, "middle", True)
        parts += words(x + 62, 92, extra, 11, FAINT, "middle")
        if not last:
            parts += (f'<path d="M{x + 129} 41 h20 m-6 -5 l6 5 l-6 5" '
                      f'fill="none" stroke="{LINE}" stroke-width="1.5"/>')

    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 600 100" '
            'width="600" height="100" font-family="-apple-system, Helvetica, '
            f'sans-serif">{parts}</svg>')


def heat_map(grid, die_width_mm, plate_width_mm, t_sink_c):
    """Return a side view of the 2D plate as SVG text, one square per cell.

    grid[row][col] holds cell temperatures in C. Row 0 is the top.
    """
    cell = 16  # size of one cell on screen, in pixels
    width = len(grid[0]) * cell
    height = len(grid) * cell
    top = 40  # room above the plate for the die
    hottest = max(max(row) for row in grid)
    rise = hottest - t_sink_c

    parts = ""
    for r, row in enumerate(grid):
        for c, temp in enumerate(row):
            fraction = (temp - t_sink_c) / rise if rise else 0
            color = heat_color(fraction)
            parts += (f'<rect x="{c * cell}" y="{top + r * cell}" '
                      f'width="{cell}" height="{cell}" fill="{color}" '
                      f'stroke="{color}"/>')

    # the die: a bar on top, centered, to the same scale as the plate
    die_width = width * die_width_mm / plate_width_mm
    die_x = (width - die_width) / 2
    parts += (f'<rect x="{die_x}" y="{top - 14}" width="{die_width}" '
              f'height="12" fill="{heat_color(1)}"/>')
    parts += words(width / 2, 14, f"die {die_width_mm:g} mm, hottest "
                   f"{hottest:.2f} °C", 15, TEXT, "middle", True)
    parts += words(width / 2, top + height + 22,
                   f"heatsink held at {t_sink_c:g} °C", 13, FAINT, "middle")

    return ('<svg xmlns="http://www.w3.org/2000/svg" '
            f'viewBox="0 0 {width} {top + height + 32}" width="{width}" '
            f'height="{top + height + 32}" font-family="-apple-system, '
            f'Helvetica, sans-serif">{parts}</svg>')
