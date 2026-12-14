# Heating-mode COP and defrost boundary of the NREL field summary

The study starts from Table 11 and equations 24–27 in the 2023
Winkler and Ramaraj report. The archived site and metric rows were
read from two text renderings of the same publication. The 108
value slots include three omitted values for the gas-backup site.
The hourly CSV request returned HTTP 400. This analysis uses
reported summaries rather than raw measurements or PDF bytes.
[Publisher text](https://www.nrel.gov/docs/fy23osti/84745.pdf#page=56) ·
[DOE archive text](https://heatpumpdata.energy.gov/system/files/files/cchp-2024-09/Winkler%20Ramaraj%20-%202023%20-%20Field%20Validation%20of%20Air-Source%20Heat%20Pumps%20for%20Cold%20Climates.pdf#page=56)

Let C be compressor-based heating electricity including its blower
and A be the reported auxiliary resistance electricity in heating
modes. Let Q be compressor heat estimated by multiplying C by the
compressor-only COP. The unknown total blower electricity in those
heating modes is b, with y of it in auxiliary-only heating. The
seasonal blower total bounds b from above. Under this reading of the
published equations, the numerator H is Q+A+b, and the denominator E
is C+A+y because the compressor-mode blower is already in C. The
fraction of heat from the compressor is Q/H. Each printed energy,
COP and heat fraction admits half a unit in its displayed last digit.

Compatibility can be tested using linear inequalities in C, A and Q.
If the reported system COP is in [sL,sU], admissible E values must
intersect [H/sU,H/sL] and [C+A,C+H−Q]. The compressor fraction range
[fL,fU] restricts H to [Q/fU,Q/fL]. The remaining limits require an
intersection between two upper and four lower bounds on H. An exact
linear elimination yields a witness or a weighted sum of inequalities
that contradicts zero. The audit checks the witness in the original
energy ledger or verifies the nonnegative weights by direct addition.

The separate defrost sensitivity uses the published system COP as
given. It holds its inferred heating-mode numerator fixed, includes
the reported reverse-cycle electricity D, and grants a diagnostic
heat credit zD where z is either zero or one. The resulting ratio is
(sE+zD)/(E+D), where E is between C+A and C+A+B and B is all seasonal
blower electricity. This loose E band avoids committing to an
unreported division of the blower load. The heat credit choices are
accounting sensitivities. The net heat during reverse-cycle operation
is unavailable and can be negative. Other omitted modes remain outside
the calculation. The COP 2.0 threshold is authored for this study.
