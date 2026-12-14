"""Retained finite-start and terminal families, reused without new cases."""
from fractions import Fraction as Q
import record

PINS = {
    'terminal-inventory-v1': {'freeze.json': 'd6ebd766bb3a72aaed7998a82df8c30ea90101f6ce43314722196de3dbb78d71',
        'results/study.json': 'aa4c12080bb0ca9d75c9c39d16ca55991bbd6e9279297b72d723b4f9ef3cf875',
        'results/audit.json': '62a0f70534b1074e5e4ab5352b828662fa6d16f8e7f8203876286aa989bd57a8'},
    'finite-start-v1': {'freeze.json': '67ddf611b1e74d889913e94808fed6dffd3505503cfd59acae6254afc33bde79',
        'results/study.json': 'c85190463a9dd3b1fad5961a9f2f73e44c8254fd96db3856719a82b4238a661a',
        'results/audit.json': 'cb0cccba905a1bf143e84b8859f05414b9c586e4519bb568493fb1d51af03fe3'}}


def accepted():
    for stage, pins in PINS.items():
        for name, digest in pins.items():
            if record.sha(record.OWNER/'successors'/stage/name) != digest:
                raise ValueError('accepted source pin:'+stage+'/'+name)
    finite = record.load(record.OWNER/'successors/finite-start-v1/results/study.json')
    terminal = record.load(record.OWNER/'successors/terminal-inventory-v1/results/study.json')
    inputs = record.load(record.OWNER/'successors/finite-start-v1/inputs.json')
    card = record.load(record.OWNER/inputs['source_inputs'])
    weather = record.load(record.OWNER/inputs['source_weather_study'])['cases']
    assert len(finite['cases']) == len(terminal['cases']) == 324 and len(weather) == 108
    assert Q(inputs['horizon_h']) == 48 and Q(inputs['weather_period_h']) == 24
    return finite, terminal, inputs, card, weather
