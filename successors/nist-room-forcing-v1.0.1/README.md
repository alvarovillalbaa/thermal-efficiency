# Exact integer execution of the room forcing comparison

The [registered design](../nist-room-forcing-v1/README.md) defines
the scientific comparison. This execution lifts all input rationals
to a common scale `S` and the fitted coefficients to a denominator
`D`. The scale covers the source precision, the means of up to seven
inputs and all possible powers of the blend weights.

Write `p/D` for carry and `F_i/(S D)` for the non-state terms in
the one-hour predictor. Then the scaled temperature numerator at
step `i+1` is `p*x_i + D**i*F_i`. The closed-form audit uses
`p**h * x_0` plus the weighted sum of the individual inputs. Both
are exact integers at the same denominator `S D**h`. A common
denominator also preserves all comparisons of signed and absolute
errors during aggregation.

Use the execution digest from the
[verification receipt](../../docs/results/2026/11-25/nist-room-forcing-verification.json).

```sh
python3.12 -B -m unittest discover -s tests
python3.12 -B run_lifted.py replay --freeze-sha256 <execution-freeze-sha256>
```
