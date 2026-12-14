"""Independent Decimal80 analytic root/primitive evaluation; no primary import."""

from decimal import Context, Decimal as D, ROUND_HALF_EVEN
from fractions import Fraction as F

CTX = Context(prec=80,rounding=ROUND_HALF_EVEN)
ZERO = D(0)


def q(x):
    x=F(x)
    return CTX.divide(D(x.numerator),D(x.denominator))
def add(a,b):return CTX.add(a,b)
def sub(a,b):return CTX.subtract(a,b)
def mul(a,b):return CTX.multiply(a,b)
def div(a,b):return CTX.divide(a,b)


def interval(start,capacity,conductance,outdoor,internal,heating,cooling,duration,lower,upper,occupied=True):
    C,H,h=map(q,(capacity,conductance,duration))
    rate=div(H,C)
    forcing=q(F(internal)+F(heating)-F(cooling))
    equilibrium=q(F(outdoor)+(F(internal)+F(heating)-F(cooling))/F(conductance))
    def temperature(time):return add(equilibrium,mul(sub(start,equilibrium),CTX.exp(mul(rate,time).copy_negate())))
    def integral(a,z,boundary):
        e0=CTX.exp(mul(rate,a).copy_negate());e1=CTX.exp(mul(rate,z).copy_negate())
        return add(mul(sub(equilibrium,boundary),sub(z,a)),mul(sub(start,equilibrium),div(sub(e0,e1),rate)))
    end=temperature(h)
    value=time=ZERO
    maximum=max(ZERO,sub(q(lower),start),sub(q(lower),end),sub(start,q(upper)),sub(end,q(upper))) if occupied else ZERO
    if occupied:
        for boundary,sign in ((q(lower),-1),(q(upper),1)):
            d0=mul(D(sign),sub(start,boundary));d1=mul(D(sign),sub(end,boundary))
            if max(d0,d1)<=0:continue
            if min(d0,d1)>=0:a,z=ZERO,h
            else:
                ratio=div(sub(start,equilibrium),sub(boundary,equilibrium))
                crossing=max(ZERO,min(h,div(CTX.ln(ratio),rate)))
                a,z=(ZERO,crossing) if d0>0 else (crossing,h)
            value=add(value,max(ZERO,mul(D(sign),integral(a,z,boundary))))
            time=add(time,sub(z,a))
    stored=mul(C,sub(end,start));inputs=mul(forcing,h);environmental=mul(H,integral(ZERO,h,q(outdoor))).copy_negate()
    return {'end':end,'comfort_Kh':value,'violation_h':time,'maximum_deviation_K':maximum,
            'thermal_change_kWh':stored,'zone_input_kWh':inputs,'envelope_exchange_kWh':environmental,
            'balance_residual_kWh':sub(stored,add(inputs,environmental))}
