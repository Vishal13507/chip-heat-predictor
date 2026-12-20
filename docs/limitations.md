# Limitations

- **One area for all solid layers (1D).** Real heat spreads sideways, so lower
  layers use more area than the die. With a small die area, the resistance of the
  lower layers (especially the thermal pad) comes out too high.
- **The 2D model is a study, not the full stack.** It solves one uniform copper
  plate with a fixed-temperature bottom, to show the size of the spreading error.
  It does not correct the calculator's Tj.
- **Steady state only.** It gives the final temperature, not how fast it gets there.
- **Temperature effects are partial.** R_ds(on) can rise with Tj (optional, a
  straight-line rule, main result only; the tabs keep it fixed). Thermal
  conductivity k is always fixed.
- **Conduction loss only.** Switching losses are ignored.
- **Not yet compared with measured data.**
