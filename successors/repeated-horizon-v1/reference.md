# Repeating the finite heat tape, with its seam intact

The source [terminal family](../terminal-inventory-v1/model.md) closes one
finite F=48h map, with a weather period P=24h. It explicitly leaves repeated
control and boundary dwell unproved. This successor repeats that finite heat
tape verbatim. It does not continue the untruncated original minimum-period
cycle. The two commands can differ after F. All 324 exposed initial-band/phase
roles, 27 heat tapes and 108 weather roles remain.

The [MIT integrating-factor handout](https://ocw.mit.edu/courses/18-03sc-differential-equations-fall-2011/ec99d6c64d562537e7d01708f075f1ae_MIT18_03SCF11_rec_04s5.pdf)
was reopened on2026-11-21; its extracted first page gives the homogeneous-plus-
particular solution and sinusoidal forcing context. The specialized repeat
and comfort statements below are local derivations, without a novelty claim,
imported empirical parameter or hardware validation.

## The repeat seam is a physical run boundary only when the state changes

The tape begins on. If its last state is off, that off duration ends at the
next on and must meet the original minimum off dwell. If its last state is
on, its final truncated on duration merges with the next copy's first on
duration. Resetting the controller clock does not create a compressor restart.
All other complete runs retain their source lengths. The initial on run at
t=0 is checked separately; it starts without a preceding copy. A constant-on
tape has no subsequent switch and hence no finite cyclic dwell violation.

This purely commanded dwell test does not model actual compressor startup,
minimum-flow behavior, delay, defrost or measured equipment reliability.
Thermal comfort and dwell are reported independently and jointly. Failing
this fixed command family does not exclude another schedule or plant.

## All future times reduce to the first horizon and the periodic limit

For the unchanged scalar model C T'=H(Tout-T)+g+Q u, tau=C/H>0,
let u_F repeat the finite heat tape. Since F=2P, both u_F and the fixed-phase
outdoor forcing repeat after F, without measuring or resetting the phase.
The one-period state map is affine with slope alpha=exp(-F/tau) in(0,1).
For each phase it has one exact fixed state, producing a unique F-periodic
temperature Tper(s,phi). It is precisely the earlier symbolic terminal-closing
family, now extended with the repeated forcing. No numerical midpoint is
treated as an exact initialization command.

Let Tfirst(s,eta,phi) start at Tstar+eta, eta in[-rho,rho], as in the parent.
The difference of two solutions of this same forced equation is its initial
difference times exp(-t/tau). Consequently, for any integer n>=0 and s in[0,F],

    T(nF+s,eta,phi)
      = Tper(s,phi)+alpha^n*[Tfirst(s,eta,phi)-Tper(s,phi)]
      = (1-alpha^n)*Tper(s,phi)+alpha^n*Tfirst(s,eta,phi).

For each fixed eta,phi,s the sequence lies on the segment joining its first
value and its limit. A closed comfort interval is convex and closed. Thus
comfort at every future time for every allowed eta and fixed phi is equivalent
to BOTH universal first-horizon comfort AND universal periodic-limit comfort.
Necessity uses n=0 and the limit n→infinity; sufficiency uses the convex
combination. This permits exact all-time certification without sampling a
long but finite number of repetitions. The first-horizon temperature includes
zero-initial weather response; substituting a steady sinusoid there would
silently change the allowed initial states and is not done.

The periodic base B(s) is monotone during each held heat segment. Its exact
extrema occur among all hold endpoints. The periodic sinusoidal response has
phase radius R=A/sqrt(1+(2*pi*tau/P)^2). Taking B_min-R and B_max+R is sharp
over independent time and one fixed phase: at any selected endpoint a single
phase can align the weather response. The maximizing phase may differ by
endpoint; that is consistent with universal quantification over all phases.

## A strict limit failure supplies a finite counterexample

If the periodic limit lies strictly outside comfort by margin m at some
endpoint s, fix the corresponding aligned phase and choose eta=0, which is
in every source initial band. At t=0 the distance to that periodic initial
state is bounded by M=|c|+R, where c is the nominal closing-center offset.
At nF+s the distance is at most alpha^n*M, since exp(-s/tau)<=1.
Choose any finite n with alpha^n*M<m. The trajectory then violates the same
bound at a finite time. Registered doubling gives a constructive sufficient
n, checked independently. It does not identify a first or minimum violation
time. If the first horizon already has a strict witness, retain that witness
as the reason; do not relabel it as a newly discovered future failure.

## Scope and arithmetic

The primary positive-series exponential and N+decay*c path are compared to
the inherited independent alternating-series exponential and direct periodic
state propagation. The auditor reconstructs every old continuous cover or
strict witness, every new endpoint and the triple-tape dwell runs. Source
bytes, Fraction and the written ODE/theorem are shared. These are bounded
numerical proofs in the stated model, not a formal proof assistant or new
empirical confirmation. Initial bands and weather amplitudes remain authored.

No physical initialization, sensing, clock calibration, equipment map,
parameter drift, weather prediction, feedback, electricity/COP/saving,
reliability, downstream flexibility offer or operating authority follows.
The all-time result requires the exactly repeated forcing and fixed positive
C,H. Data recovered from the damaged laptop remain a separate provenance-
preserving reconciliation task. Every earlier failure and outcome is retained.
