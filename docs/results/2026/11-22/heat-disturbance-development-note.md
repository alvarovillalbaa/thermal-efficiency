# Unfrozen JSON control correction

Development attempt 01 ran 32 controls on both interpreters: 31 passed and
one errored because the duplicate-JSON test tried to open a nonexistent file.
The [receipt](heat-disturbance-development-01.json) and
[exact test source](heat-disturbance-development-01-test.py.txt) remain.

The corrected control supplies literal duplicate-key bytes through a mocked
read, then exercises the existing strict parser. No numerical algorithm,
plant/source input, radius target, disturbance budget or scientific outcome
changed. This correction precedes the scientific freeze and first complete
new matrix; it does not create an independent confirmation study.
