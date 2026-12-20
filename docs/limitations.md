# Limitations

- **One area for all solid layers.** Real heat spreads sideways, so lower layers
  use more area than the die. With a small die area, the resistance of the lower
  layers (especially the thermal pad) comes out too high.
- **Steady state only.** It gives the final temperature, not how fast it gets there.
- **Fixed R_ds(on) and k.** Both change with temperature. R_ds(on) rises as a
  MOSFET heats up, so real losses can be higher than predicted.
- **Conduction loss only.** Switching losses are ignored.
