# PDF label reader correction 1.0.1

The first frozen inventory omitted the literal (-) annotation before the year
in COP row labels and stopped with IndexError. Its result was not written;
the subsequently invoked auditor therefore had no inventory to read. Both
failures are preserved in the owner evidence. Parent code and bytes remain.

This explicit successor replaces only the PDF extraction function, accepting
that annotation while keeping the three thermal/electrical/COP rows distinct.
Seven original intake controls and three regression controls run per runtime.
Source/hourly/unit logic and the separate Decimal verifier are reused from
the pinned parent. Schema1.0.0 is unchanged; producer revision is1.0.1.

Run inventory.py and audit.py here; --check reopens the captured result.
The full source was already exposed. This correction supplies no new holdout,
source independence, calibration or physical validation.
