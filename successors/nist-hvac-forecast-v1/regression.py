"""Fit one bounded outdoor coefficient with optional HVAC terms."""

from fractions import Fraction as Q


def solve(matrix, target):
    terms = [list(row) + [value] for row, value in zip(matrix, target, strict=True)]
    size = len(terms)
    for i in range(size):
        pivot = next((j for j in range(i, size) if terms[j][i]), None)
        if pivot is None:
            raise ValueError('full-rank training design required')
        terms[i], terms[pivot] = terms[pivot], terms[i]
        scale = terms[i][i]
        terms[i] = [Q(value, scale) for value in terms[i]]
        for j, row in enumerate(terms):
            if i != j and row[i]:
                terms[j] = [a-row[i]*b for a,b in zip(row, terms[i], strict=True)]
    return [values[-1] for values in terms]


def fit(samples, features):
    if not features:
        return {'intercept_K': Q(0), 'coefficients': {}}
    columns = [(Q(1),*(x[key] for key in features)) for x,_ in samples]
    targets = [y for _,y in samples]
    axes = list(zip(*columns, strict=True))
    normal = [[sum(a*b for a,b in zip(x,y,strict=True)) for y in axes] for x in axes]
    rhs = [sum(a*b for a,b in zip(axis,targets,strict=True)) for axis in axes]
    coefficients = solve(normal,rhs)
    if not 0 <= coefficients[1] <= 1:
        bound = min(Q(1),max(Q(0),coefficients[1]))
        free = [i for i in range(len(coefficients)) if i!=1]
        remaining = solve([[normal[i][j] for j in free] for i in free],
                          [rhs[i]-bound*normal[i][1] for i in free])
        coefficients = [remaining[0],bound,*remaining[1:]]
    return {'intercept_K': coefficients[0], 'coefficients': dict(zip(features,coefficients[1:],strict=True))}


def prediction(card, inputs):
    return card['intercept_K'] + sum(value*inputs[key] for key,value in card['coefficients'].items())
