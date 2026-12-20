# Physics

## Junction temperature: `Tj = T_ambient + P * Rth`

**What it means:** the chip runs hotter than the air by an amount equal to the
heat it makes times how hard it is for that heat to get out. It is Ohm's law
for heat: temperature acts like voltage, power like current.

**Units:** Tj and T_ambient in °C, P in W, Rth in °C/W.

**Example:** 5 W through 8 °C/W in 25 °C air: 25 + 5 × 8 = **65 °C**.

## Layer resistance: `R = t / (k * A)`

**What it means:** how much one flat layer resists heat passing through it.
Thicker is worse. A better conductor or a larger area is better.

**Units:** t in m, k in W/(m·K), A in m², R in °C/W. (A temperature *difference*
of 1 K equals 1 °C, so K/W and °C/W are the same.)

**Example:** 1 mm of copper (k = 400) over 1 cm² (0.0001 m²):
0.001 / (400 × 0.0001) = **0.025 °C/W**.

## Stack resistance: `R_total = R1 + R2 + ...`

**What it means:** heat has to cross every layer one after another, so the
resistances add, like resistors in series.

**Units:** all in °C/W.

**Example:** the copper above (0.025) plus 0.3 mm of thermal pad (k = 3) over
1 cm² (1.0): 0.025 + 1.0 = **1.025 °C/W**. The pad is much thinner than the
copper but has 40 times its resistance.

## Heatsink to air: `R = 1 / (h * A)`

**What it means:** at the surface, moving air carries heat away (convection).
A faster airflow (bigger h) or more fin area lowers the resistance. Rough h
values: 5 to 25 for still air, 25 to 250 with a fan.

**Units:** h in W/(m²·K), A in m², R in °C/W.

**Example:** h = 10, A = 0.01 m²: 1 / (10 × 0.01) = **10 °C/W**.

## Conduction loss: `P = I^2 * R_ds(on)`

**What it means:** a MOSFET that is fully on behaves like a small resistor, and
the power lost in it turns into heat.

**Units:** I in A, R_ds(on) in Ω, P in W.

**Example:** 10 A through 0.02 Ω: 10² × 0.02 = **2 W**. Doubling the current
makes four times the heat.

## Putting it together

**What it means:** find the heat (P), add up every resistance from die to air,
then use the junction temperature formula. The largest single resistance is the
bottleneck.

**Units:** as above.

**Example:** 2 W, layers 1.025 °C/W, convection 10 °C/W, air at 25 °C:
25 + 2 × (1.025 + 10) = **47.05 °C**. Here convection is the bottleneck.
