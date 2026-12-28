# All-future tolerance of arbitrary bounded net heat

The [parent](../repeated-horizon-v1/reference.md) owns the fixed positive
one-zone C,H, repeated finite 48-hour heat tape, 24-hour weather and original
independent initial bands. Add d(t), any measurable net thermal rate with
|d(t)|<=D. It may vary arbitrarily and need not repeat. The nominal heat
command stays unchanged. Negative net heat can mean extra loss; it is not
an instruction to operate the heater at a negative output.

The [MIT integrating-factor handout](https://ocw.mit.edu/courses/18-03sc-differential-equations-fall-2011/ec99d6c64d562537e7d01708f075f1ae_MIT18_03SCF11_rec_04s5.pdf),
page 1, was reopened for the homogeneous/particular solution and integrating
factor. The comparison, radius and infinite-time reductions below are derived
locally. No external plant parameter, empirical tolerance or novelty claim is imported.

## The exact disturbance extrema are constant inputs

For the same initial temperature, let Delta be disturbed minus nominal state.
With tau=C/H,

    Delta(t)=1/C*integral_0^t exp(-(t-s)/tau)*d(s) ds.
    |Delta(t)|<=D/H*(1-exp(-t/tau)).

The kernel is positive. Both inequalities are attained by the constant
disturbances d=+D and d=-D, so checking these two trajectories is equivalent
to checking every bounded disturbance, at every time, for each initial state
and fixed weather phase. This is an exact robust-input statement, not a
random-disturbance simulation or a steady D/H shift at t=0.

For either constant extremal input, nominal forcing is still 48-hour periodic.
Its steady trajectory shifts by +/-D/H, while its first-horizon shift remains
+/-D/H*(1-exp(-t/tau)). The scalar affine-contraction identity gives

    T(nF+s)=(1-alpha^n)*Tper_d(s)+alpha^n*Tfirst_d(s),
    alpha=exp(-F/tau),   0<alpha<1.

Closed comfort is therefore equivalent to universal first-horizon and
periodic-limit comfort for both extremal constants. Sufficiency is convexity;
necessity uses n=0 and the limit. Arbitrary actual d need not share this
periodicity: comparison with the two extremal constant trajectories supplies
the guarantee. The unknown weather phase is fixed within each realization,
not reset to a different value at every time. A pointwise worst phase is a
valid existential counterexample when a universal assertion is refuted.

## A maximal robust radius exists in each nominally admitted role

For t>0 let m_low(t) and m_high(t) be the margins of the exact nominal
initial-band/phase envelopes from the comfort limits. The admissible budget
at that time is at most

    H*min(m_low(t),m_high(t))/(1-exp(-t/tau)).

The periodic limit contributes H times its lower and upper comfort margins.
The initial band at t=0 is checked independently. The all-future admissible
set is the intersection of the resulting closed intervals in D. In each of
the 22 admitted nominal roles it is [0,Dstar], nonempty, closed and bounded
by a finite periodic margin. Dstar is the infimum of the supports above.
It is an attained boundary of this mathematical input class; its exact numeric
value is not identified by an enclosure. Each of the other 302 roles already
has a strict zero-disturbance witness, so its nonnegative feasible set is empty.
Reporting its radius as an admitted zero would be wrong.

For a time leaf [a,b], a nominal range enclosure gives margin lower m. Since
1-exp(-t/tau)<=1-exp(-b/tau), the radius lower

    H*max(0,m)/[1-exp(-b/tau)_lower]

is valid throughout the leaf. Clipping a negative bound to zero uses the
independently accepted nominal certificate. Complete binary partitions cover
every held segment. Their minimum and the periodic lower certify an admissible
radius. A single actual time, initial endpoint and extremal phase give an
upper support on Dstar; a periodic endpoint is also an upper support. Adaptive
refinement stops at an absolute enclosure width of 1e-4 kW or keeps the
registered unresolved status. The resolution is numerical, not uncertainty.

## Supports and concrete exclusions have different boundary meanings

An upper support U proves Dstar<=U. It does not mean D=U is excluded, since
closed comfort can admit equality. Every D>U is excluded by the selected
support. The stored probe U+1e-4 kW supplies a strict finite counterexample.
For a finite support, choose the constant sign, initial-band endpoint and one
fixed phase aligning the zero-initial weather response at that time.

For a periodic support, choose initial offset zero and a fixed phase aligning
the steady weather response at that endpoint. Let its strict violation margin
be m>0. The distance from this initial temperature to the shifted periodic
initial state is at most M=|c|+R+D/H, using the source closing-center offset c
and weather radius R. Choose a finite integer n with alpha^n M<m. The same
phase and constant disturbance then violate at nF+s. The recorded doubling
count is sufficient, not the first or minimum violation time.

Registered budgets at or below the certified lower pass; those strictly above
the support upper have such a refutation. A budget inside the bracket remains
unresolved. Source dwell labels are retained independently. The disturbance
does not change compressor switches, but no real actuator/dwell behavior is
inferred from a commanded tape.

## Interpretation and arithmetic

An additive error budget can combine separately justified bounds as
D=Du+Dg+H*Dout for useful-heat, internal-gain and outdoor-temperature errors.
This algebra is conditional on the same fixed H and declared boundaries;
none of those physical bounds is measured here. Parameter drift or a different
plant law cannot be silently folded in without a supported net-heat bound.

The primary reuses pinned 64-bit positive exponential/cosine primitives and
40-bit temperature-enclosure output. The audit uses the separate inherited
96-bit negative exponential, half-angle sine and direct periodic propagation.
It reads certificate trees rather than rerunning adaptive discovery. Source,
Fraction and written ODE/theory remain shared. There is no formal proof
assistant, independent physical review or new confirmation specimen.

No physical calibration, feedback policy, humidity/ventilation qualification,
COP, electrical saving, downstream offer, hardware or operating authority follows.
All old certificates, failures, empirical HOLDs and recovered-laptop gates remain.
