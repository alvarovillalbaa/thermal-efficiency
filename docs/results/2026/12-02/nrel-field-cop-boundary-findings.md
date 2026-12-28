# Heating-mode COP and defrost in the NREL field study

The reported values for **8 of 11 all-electric sites** can be
reconciled under the report's heating-mode equations and the
display precision in Table 11. Sites 8, 11 and 12 are incompatible
under this reconstruction. The gas-backup site stays in the source
roster with its fuel input unmeasured. These are winter 2021–2022
summary data. Site 12 has 2,524 reported monitoring hours because
of a logger issue. The other sites have 4,367–4,368 hours.
[Winkler and Ramaraj, Table 11 and §5.1](https://www.nrel.gov/docs/fy23osti/84745.pdf#page=56)

For Site 8, even the most favorable compressor COP and compressor
electricity inside the displayed rounding intervals yield at most
77.25% of heat from the compressor once the minimum published
resistance energy is included. The reported 81% permits a minimum
of 80.5% under rounding. Seasonal blower accounting can only lower
the attainable compressor fraction under the printed equations.
The same fraction check excludes Sites 11 and 12. These conflicts
are conditional on mapping the paper's heating totals to equations
24–27. Resolving their origin requires the original mode-specific
ledgers or the authors' aggregation code.
[Exact compatibility witnesses and contradictions](../../../../successors/nrel-field-cop-boundary-v1/results/study.json)

## What changes when defrost electricity is included

An accounting sensitivity starts from each published system COP,
retains its inferred heating-mode numerator and adds the reported
reverse-cycle electricity. A diagnostic COP floor of 2.0 is
guaranteed in five sites before adding defrost and four afterward
when the reverse cycle receives zero useful heat credit. Site 5
changes from guaranteed above to guaranteed below. Site 12 moves
from an interval that straddles the floor to one below it, and its
reported heating ledger already requires reconciliation.

| Site | Published heating COP with rounding | With defrost, zero heat credit | With defrost, one kWh of heat credit per kWh of defrost electricity |
|---|---:|---:|---:|
| 5 | 2.150–2.250 | approx. 1.830–1.942 | approx. 1.979–2.079 |
| 7 | 1.850–1.950 | approx. 1.342–1.446 | approx. 1.617–1.705 |
| 12 | 1.950–2.050 | approx. 1.829–1.937 | approx. 1.891–1.992 |

Site 5 reports 804 kWh of reverse-cycle electricity and needs
about **340–918 kWh of additional net useful heat** during those
periods to reach COP 2.0 across the sensitivity inputs. Site 7
reports 2,266 kWh of reverse-cycle electricity in 6.3% of monitored
hours. That is about 25.8–27.5% of the electricity counted in this
expanded boundary. The report documents an episode of indoor
cooling during reverse-cycle operation at Site 7.
[Reverse-cycle discussion, §5.6](https://www.nrel.gov/docs/fy23osti/84745.pdf#page=78)

The net delivered heat in defrost is missing from the table.
The two credit choices are sensitivity inputs. The actual net
heat could fall outside them. Fan-only and off-mode electricity are
outside this calculation. Defrost recovery was excluded from the
reported reverse-cycle energy and was not subtracted from the
reported heating totals. The public hourly CSV request returned
HTTP 400, so the analysis relies on the two published table
transcriptions. It leaves whole-season thermal performance and
meter-level reconciliation open.
[Study and source notes](../../../../successors/nrel-field-cop-boundary-v1/README.md)

The result replayed byte for byte under Python 3.11 in a read-only
Gitless stage. The Python 3.12 audit checked eight feasible ledgers,
three exact incompatibility certificates and 352 defrost boundary
corners. Both processes rejected altered pins.
[Verification](nrel-field-cop-boundary-verification.json)

```sh
python3.12 -B tools/verify_nrel_field_cop_export.py \
  --freeze-sha256 5a42df26331a0f1aadcbad9e61b18a818d307c2954ead8d776db23493ce1b3b9 \
  --study-sha256 fa62d7d5a3f17d1fc06f43c767f90a2b89436b64f4012e7348c876114e12e6b8 \
  --replay-python python3.11 --audit-python python3.12
```
