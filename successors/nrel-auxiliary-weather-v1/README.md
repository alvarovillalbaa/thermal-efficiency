# Auxiliary heat under matched outdoor-temperature mixtures

Table 12 in the NREL report gives auxiliary runtime and the
percentage of heating time with auxiliary operation in nine
temperature bins. This analysis uses six bins from 8 to 32 °F
with numeric percentages at all 12 sites. It compares all-electric
sites separately from Site 3, which uses a gas furnace. The §5.4
narrative names winter 2021–2022, while the table caption names
2022–2023. The analysis treats Table 12 as a standalone summary.
[NREL table rendering](https://www.nrel.gov/docs/fy23osti/84745.pdf#page=69) ·
[DOE table rendering](https://heatpumpdata.energy.gov/system/files/files/cchp-2024-09/Winkler%20Ramaraj%20-%202023%20-%20Field%20Validation%20of%20Air-Source%20Heat%20Pumps%20for%20Cold%20Climates.pdf#page=69)

For heating time `H`, auxiliary time `A` and displayed
fraction range `[pL,pU]`, keep `pL*H ≤ A ≤ pU*H` and
the printed interval for `A`. All numeric bins together
must fit the available data hours. Numeric 0% constrains the
fraction at display resolution, and a missing percentage
supplies no ratio. To verify a site-specific ratio bound `r`,
minimize `A-rH` or `rH-A` in total across the matched bins.
Each bin's optimal choice of `A` is piecewise linear in `H`.
Assign additional feasible hours in order of improving marginal
slope. Exact ratios from the attaining profiles determine the
bounds. The audit checks the feasible profile and the supporting
multiplier of the hours cap against both endpoints and the kink
of every bin. Zero exposure at a numeric zero-percent cell is
interpreted as a limiting case of positive exposure.

The equal-bin mean is one declared shared temperature mixture.
The arbitrary-mixture comparison takes the extremes of the six
pairwise bin differences. The reported range allows independent
site rounding while using the same weights across two sites.
The audit checks that even the least permitted percentages in
all numeric cells can fit the total hours, so equal-weight and
arbitrary-weight bounds are sharp under the display model.

The DOE catalogue unit CSV was inaccessible to the available
transports. Auxiliary runtime is an operating-mode comparison
excluding defrost. Heat delivered, electrical energy and
representative weather remain separate.
[DOE data catalogue](https://heatpumpdata.energy.gov/data/studies/nrel-field-validation-air-source-heat-pumps-cold-climates-2021-2023)
