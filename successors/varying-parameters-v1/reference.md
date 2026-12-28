# Exact comfort with variable thermal parameters

This successor keeps the [accepted one-zone model](../corner-comfort-v1/reference.md)
with the same heat tape $F(t)$, one fixed weather phase per realization
and the same independent initial band. The temperature response is

$$
 C(t)T'(t)=H(t)(T_{\rm out}(t)-T(t))+F(t).
$$

Let $c\le C(t)\le C_{\rm hi}$ and $h\le H(t)\le H_{\rm hi}$,
where $c=C_{\rm lo}>0$ and $h=H_{\rm lo}>0$. Conductance can be
any measurable history in its interval. Take a right-continuous
capacitance history for which

$$
 M(t)=e^{(h/c)t}(C(t)-c)
$$

is nondecreasing. This condition implies locally bounded variation.
For absolutely continuous histories it is equivalent to
$C'(t)\ge -(h/c)(C(t)-c)$ almost everywhere. It permits upward
jumps and decreasing histories, including
$C(t)=c+(C_{\rm hi}-c)e^{-(h/c)t}$.

Under the cold-outdoor hypothesis $T_{\rm out}\le L$
and the original initial band inside $[L,U]$, all such histories
stay comfortable for all future times exactly when the two
constant plants $(c,h)$ and $(c,H_{\rm hi})$ do.

## Positive temperature map at fixed conductance

Fix $j\ge h$, a weather realization and an actual initial
temperature $T_0$. Write $q=T_{\rm out}+F/j$. Let $x$ solve
the reference equation with capacity $c$ and conductance $j$.
Let $y$ use the same conductance and the time-varying $C$.
Set $a=j/C$, $r=c/C$, $E(t)=\exp(\int_0^t a(s)\,ds)$ and
$g_j=E(1-r)$. Then $y'=a(x-y)+r x'$.
Integrating with $E$ and integrating the $Er\,dx$ term by parts
gives

$$
 y(t)=r(t)x(t)+E(t)^{-1}(1-r(0))T_0+
             E(t)^{-1}\int_{(0,t]}x(s)\,dg_j(s).
$$

The formula uses continuous $x$ and right-continuous $g_j$
of locally bounded variation. At a jump, the algebraic term
and the mass at the jump account for the same continuous
temperature. See the integrating-factor formula and Stieltjes
integration by parts and the chain rule for these operations. [MIT differential equations](https://ocw.mit.edu/courses/18-03sc-differential-equations-fall-2011/539a2280949de0de6ec2d420067af6b2_MIT18_03SCF11_s5_1text.pdf) · [Li, Theorems 14 and 15](https://www.math.utah.edu/~li/L-S%20integral.pdf)

The Stieltjes measure $dg_h$ is nonnegative exactly when $dM$
is nonnegative. For their continuous parts the chain rule gives

$$
 dg_h=E\frac{c}{C^2}\left(dC+\frac{h}{c}(C-c)\,dt\right),
 \qquad dM=e^{(h/c)t}\left(dC+\frac{h}{c}(C-c)\,dt\right).
$$

The factors are positive and the jump signs of both measures
are the signs of the capacity jumps. For $j\ge h$ the weight
$g_j=g_h\exp((j-h)\int_0^t ds/C(s))$ is also nondecreasing.
All coefficients in the temperature formula are therefore
nonnegative and sum to one, since $g_j(t)=E(t)(1-r(t))$.
If $x$ is confined to $[L,U]$, so is $y$.

For a fixed $j$ and arbitrary bounded forcing this positivity
condition is sharp within locally bounded-variation capacity
histories. If $dg_j$ has negative mass, choose a later evaluation
time and a smooth nonnegative reference excursion supported
strictly between start and evaluation, with negative integral
against $dg_j$. Such a test function exists by regularity of the
finite signed measure on a compact time interval. Add the excursion
to the lower boundary, scaled to stay inside the band, and realize
the reference with $q=x+(c/j)x'$. At evaluation the point and
initial weights multiply the lower boundary while the signed
history contribution is negative. This necessity allows a general
forcing. The frozen control below uses ordinary held nonnegative heat.

## Conductance comparison for every admitted capacity history

Apply the positive map separately to $j=h$ and $j=H_{\rm hi}$
with the same actual $C(t)$. This yields comfortable barriers
$T_h$ and $T_{H_{\rm hi}}$ if both constant plants pass.
For arbitrary measurable $H(t)$, set $z=T_H-T_h$. Then almost
everywhere

$$
 C(t)z'=-H(t)z+(H(t)-h)(T_{\rm out}-T_h)\le-H(t)z
$$

and $z(0)=0$. The inequality uses $T_h\ge L\ge T_{\rm out}$.
The integrating factor gives $T_H\le T_h$. Comparing to
$T_{H_{\rm hi}}$ gives $T_H\ge T_{H_{\rm hi}}$ by the same argument.
Thus both barriers control the entire interval of temperatures
for every initial state and fixed phase. The two constant
plants themselves belong to the variable class. A previously
admitted constant-member failure is also a failure in the enlarged
class.

## A capacity history outside the bound

Use $H=1$, $T_{\rm out}=0$, capacity bounds $[1,2]$ and
equilibria $q=2,0$ on alternating holds of length $\log 2$.
Start at $2/3$ and use band $[2/3,4/3]$. At capacity 1 the
decay over a hold is $1/2$, so the path repeats between
$2/3$ and $4/3$. The positive map applies to each fixed
capacity up to 2.

Now use capacity 1 while heating and 2 while cooling.
First heat brings the state to $4/3$. The next off hold
has decay $1/\sqrt2$. The second heating peak is
$1+\sqrt2/3>4/3$. Extend this history with capacity 1
after the second heating pulse. For an absolutely continuous
counterexample, replace each of the first two capacity jumps
by a linear ramp over the next $1/100$ hour. Both paths stay
in $[0,2]$, because their equilibria lie there. Their inverse
capacities differ by at most $1/2$ on two windows of length
$1/100$. Subtracting their equations and integrating bounds
the temperature discrepancy by
$2(1/2)(2/100)=1/50$ K. The smoothed peak lower bound
still exceeds $4/3$. These two histories show why the capacity
constraint matters even without discontinuities.

## Evidence boundary

The 5,832 verdicts use pinned constant-plant certificates and
legal-member failures. The new independent audit reopens every
role and checks its geometry, class and exact $h/c$. A separate
command replays the parent numeric audit. The two new authored
counterexamples use exact hold formulas and rational enclosures,
with distinct square-root constructions in the study and audit.
The classification remains conditional on the specified response
equation. A time-varying physical stored-energy law would need
to account for the energy associated with changing the capacity
itself. Physical calibration, maximal box radii and operating
authority remain open.
