from datetime import datetime
from pathlib import Path
import sys
import tempfile
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import audit
import kernel
import record

original=record.parent_module('tests/test_parity')
auxiliary=record.parent_module('reader-v1.0.1/tests/test_reader')
Auxiliary=auxiliary.Auxiliary


class Parity(original.Parity):
    def test_seconds_rejected(self):
        with self.assertRaises(ValueError):audit.timestamp('2015-02-01 00:00:60Z',None)


class Clock(unittest.TestCase):
    def test_nonzero_seconds_preserved(self):
        a=kernel.stamp('2015-02-01 00:01:14-05:00');b=audit.timestamp('2015-02-01 00:01:14-05:00',None);self.assertEqual(a,b);self.assertEqual(a[0]-kernel.stamp('2015-02-01 00:01:00-05:00')[0],14)
    def test_jitter_retained(self):
        raw=('Timestamp,'+','.join('c'+str(i) for i in range(10))+'\n2015-02-01 00:01:14-05:00,'+','.join(['1']*10)+'\n2015-02-01 00:02:15-05:00,'+','.join(['2']*10)+'\n').encode()
        with tempfile.TemporaryDirectory(prefix='nist-clock-control-') as folder:
            path=Path(folder)/'control.csv';path.write_bytes(raw);a=kernel.prefix(path,'2015-02-01 00:00:00-05:00',['','NA']);b=audit.prefix(path,dict(origin='2015-02-01 00:00:00-05:00'),['','NA']);self.assertEqual(a,b);self.assertEqual(a[2]['source_interval_seconds_counts'],{'61':1});self.assertEqual(a[2]['UTC_minute_aligned_records'],0)
    def test_multiple_records_in_bin_remain(self):
        data=[dict(utc_second=t,source_row=i+1) for i,t in enumerate([14,20,3600])];w,items=kernel.window(data,0,0,'LEFT_CLOSED_START_LABEL');self.assertEqual(len(items),2);self.assertEqual(w['multiple_records_in_clock_bin'],1);self.assertEqual(w['absent_expected_minute_ticks'],59)


if __name__=='__main__':unittest.main()
