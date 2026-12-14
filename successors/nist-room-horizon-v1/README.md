# Room forecasts from one to twelve hours

The accepted one-hour study estimates room-temperature change from
the outdoor gradient and origin HVAC telemetry. Here both variants
are iterated for one, three, six and twelve hours without a new
room-temperature reading. A direct model forecasts each horizon
using the same origin inputs. Persistence provides the common
baseline.
[Registered protocol](protocol.json) ·
[Earlier one-hour study](../nist-hvac-forecast-v1/README.md)

A separate diagnostic gives the recursive model the future recorded
outdoor temperature, heat-pump electrical power and duct temperature
difference. This comparison isolates how the fitted model reacts
when supplied the observed driver path. It is an archival replay of
one dwelling with hourly measurements.
[NIST Year 1 data](https://pages.nist.gov/netzero/data.html)

Replay from this directory with Python 3.11 or 3.12.

```sh
python3 -B run.py replay --freeze-sha256 "$(shasum -a 256 freeze.json | cut -d ' ' -f 1)"
```
