"""Re-anchor a stale radiant-air gap on the available current air."""

from datetime import timedelta
from fractions import Fraction as Q

HOUR = timedelta(hours=1)


def gap(air,sensor):
    return tuple(r-t for r,t in zip(sensor,air,strict=True))


def fit_gap(pairs):
    """Exact least squares for y=b+a*x constrained to 0<=a<=1."""
    n = len(pairs)
    if not n:
        raise ValueError("At least one training pair required")
    x,y = zip(*pairs)
    sx,sy = sum(x),sum(y)
    variance = n*sum(u*u for u in x)-sx*sx
    covariance = n*sum(u*v for u,v in pairs)-sx*sy
    slope = min(Q(1),max(Q(0),Q(covariance,variance))) if variance else Q(0)
    return {"slope":slope,"intercept_micro":(sy-slope*sx)/n,"mean_gap_micro":Q(sy,n)}


def windows(tape,paired,ages,lead,months=None):
    """Common issues with complete past air tape, aged sensors and target support."""
    depth = max(ages)
    for issue,(row,sensor) in paired.items():
        if months is not None and issue.month not in months:
            continue
        if any(issue+i*HOUR not in tape for i in range(-depth,lead)):
            continue
        older = [paired.get(issue-a*HOUR) for a in ages]
        if any(item is None for item in older):
            continue
        yield row,sensor,dict(zip(ages,older,strict=True)),tape[issue+(lead-1)*HOUR].target


def sensor_estimates(air,previous_air,previous_sensor,coefficients):
    old = gap(previous_air,previous_sensor)
    return {
        "stale_radiant":previous_sensor,
        "stale_gap":tuple(t+g for t,g in zip(air,old,strict=True)),
        "adapted_gap":tuple(t+round(c["intercept_micro"]+c["slope"]*g)
                            for t,g,c in zip(air,old,coefficients,strict=True)),
    }
