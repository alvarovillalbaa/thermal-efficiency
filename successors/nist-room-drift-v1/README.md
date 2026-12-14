# Room-temperature forecasts on low-power hours

This study joins three Year 1 files from NIST's Net-Zero Energy
Residential Test Facility. Its [acquisition receipt](acquisition.json)
binds the added indoor and outdoor files to the publisher checksums.
The existing HVAC archive identifies the low-power evaluation subset.
[Official dataset](https://pages.nist.gov/netzero/data.html)

For each room, fit the 2013 side of the split and carry its coefficients
into 2014. Compare persistence, constant drift and a bounded
linear adjustment for the observed outdoor–indoor temperature gradient.
Only the origin's temperatures enter a prediction. Both power labels
define a low-power pair after the fact. The hourly data and the 200 W
threshold describe a subset of the recorded electrical operation.
[Protocol](protocol.json)

Replay from this directory in Python 3.11 or 3.12.

```sh
python3 -B run.py replay --freeze-sha256 "$(shasum -a 256 freeze.json | cut -d ' ' -f 1)"
```
