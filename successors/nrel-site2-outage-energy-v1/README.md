# Site 2 auxiliary electricity during the reported compressor outage

How much of the winter auxiliary electricity plotted for Site 2 falls
between the dates NREL associates with compressor nonoperation?

Use the native RGB layer of Figure 37 from the frozen report, PDF page
67 (printed page 52), image object 406 0. The dates come from §5.4 and
the heating-only comparison comes from the independently transcribed
Table 11. The report's description of the fault uses this plot, so the
daily plot and the reported dates are evidence from the same study.
[NREL report](https://www.osti.gov/servlets/purl/1973090)

The method was set after inspecting the figure, its raster geometry and
the report's date conventions, before summing the daily trace. Register
the left and right dates using the midpoint of the two-pixel gray axis
ticks. Verify the six intervening ticks against a linear calendar scale
and check the right-hand 0–160 kWh scale against the horizontal plot
rules. For each calendar day, take the height range of the exact opaque
trace color within one, two or three pixels of the rounded calendar
column. Add two vertical pixels on each side for raster and calibration
ambiguity, then clip to the plotted range. Crossing slopes and finite
stroke width widen the intervals. Where a color is absent allow the
entire 0–160 kWh range and count the affected days.

The primary winter ends on March 30 inclusive, as written in §5.1.
The longer case adds March 31 because Table 11 lists 4,367 hours for
Site 2, one hour short of 182 nominal 24-hour days. For each cutoff
calculate the share for the outage start of February 16 and for a
strict interior that omits both transition dates. Use the same red trace
for both parts of each share. Keep the red trace's total over February 16
through April 11 alongside the daily orange outdoor-unit (ODU) series.
Test overlap between the winter red total and the Table 11 rounding
interval without assuming matching mode boundaries.

The bounds describe a raster model for this plotted case. Timestamped
electricity, mode and temperature logs would be needed to allocate
within-day use by operating mode or temperature. Fault attribution,
replacement heat, avoided electricity and equal thermal service would
require additional evidence.

```sh
python3.11 -B successors/nrel-site2-outage-energy-v1/run_outage.py replay \
  --freeze-sha256 <freeze hash> --study-sha256 <study hash>
python3.12 -B successors/nrel-site2-outage-energy-v1/run_outage.py audit \
  --freeze-sha256 <freeze hash> --study-sha256 <study hash>
```

The verification receipt records both hashes and the exact offline inputs.
