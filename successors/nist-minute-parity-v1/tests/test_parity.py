from fractions import Fraction as F
from pathlib import Path
import sys
import tempfile
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import audit
import kernel
import record


class Parity(unittest.TestCase):
    def test_explicit_UTC(self):self.assertEqual(kernel.stamp('2015-02-01 05:00:00Z')[0],kernel.stamp('2015-02-01 00:00:00-05:00')[0])
    def test_conditional_offset(self):
        from datetime import datetime
        offset=datetime.fromisoformat('2015-02-01 00:00:00-05:00').tzinfo
        self.assertEqual(kernel.stamp('2015-02-01 00:00:00',offset),(audit.timestamp('2015-02-01 00:00:00','-05:00')))
    def test_offset_not_invented(self):
        with self.assertRaises(AssertionError):kernel.stamp('2015-02-01 00:00:00')
    def test_seconds_rejected(self):
        with self.assertRaises(ValueError):audit.timestamp('2015-02-01 00:00:01Z',None)
    def test_CSV_quotes(self):self.assertEqual(audit.fields('a,"b,c","d""e"'),['a','b,c','d"e'])
    def test_unclosed_CSV(self):
        with self.assertRaises(ValueError):audit.fields('a,"b')
    def test_missing_is_not_zero(self):self.assertIsNone(kernel.number('NA',['','NA']));self.assertEqual(kernel.number('0',['','NA']),0)
    def test_nonfinite_refused(self):
        with self.assertRaises(ValueError):audit.numeric('NaN',['','NA'])
    def test_scientific_lexeme(self):self.assertEqual(kernel.number('-1.25e-3',[]),audit.numeric('-1.25e-3',[]));self.assertEqual(audit.numeric('-1.25e-3',[]),F(-1,800))
    def test_integer_common_mean(self):self.assertEqual(audit.mean_exact([F(1,3),F(2,7)]),F(13,42))
    def test_zero_mean_compatible(self):self.assertEqual(kernel.comparison(F(0),[F(1),F(-1)],F(1),F(0),'BINARY64_MEAN_MODEL',True)['status'],'COMPATIBLE_UNDER_HYPOTHESIS')
    def test_temperature_mapping(self):
        a,b=kernel.affine('x','C_TO_F_C_DECLARED_CHANNELS',['x']);self.assertEqual(a*F(20)+b,68)
    def test_inverse_mapping(self):
        a,b=kernel.affine('x','F_TO_C_C_DECLARED_CHANNELS',['x']);self.assertEqual(a*F(68)+b,20)
    def test_unmapped_identity(self):self.assertEqual(kernel.affine('power','C_TO_F_C_DECLARED_CHANNELS',['temp']),(F(1),F(0)))
    def test_encoding_can_differ_from_binary(self):
        args=[F(1)+F(1,20000),[F(1)],F(1),F(0)];self.assertEqual(kernel.comparison(*args,'BINARY64_MEAN_MODEL',True)['status'],'INCOMPATIBLE_UNDER_HYPOTHESIS');self.assertEqual(kernel.comparison(*args,'FOUR_DECIMAL_ENCODING_MODEL',True)['status'],'COMPATIBLE_UNDER_HYPOTHESIS')
    def test_encoding_not_unbounded(self):self.assertEqual(audit.compare(F(2),[F(1)],F(1),F(0),'FOUR_DECIMAL_ENCODING_MODEL',True)['status'],'INCOMPATIBLE_UNDER_HYPOTHESIS')
    def test_unavailable_not_empty_observation(self):self.assertEqual(kernel.comparison(F(1),[],F(1),F(0),'BINARY64_MEAN_MODEL',False)['status'],'WINDOW_UNAVAILABLE')
    def test_empty_numeric_minutes(self):self.assertEqual(audit.compare(F(0),[],F(1),F(0),'BINARY64_MEAN_MODEL',True)['status'],'NO_NUMERIC_MINUTES')
    def test_hourly_missing_priority(self):self.assertEqual(kernel.comparison(None,[],F(1),F(0),'BINARY64_MEAN_MODEL',False)['status'],'HOURLY_MISSING')
    def test_window_endpoint_conventions(self):
        data=[dict(utc_second=60*i,source_row=i+1) for i in range(181)]
        left,a=kernel.window(data,3600,0,'LEFT_CLOSED_START_LABEL');right,b=kernel.window(data,3600,0,'RIGHT_CLOSED_END_LABEL')
        self.assertEqual((a[0]['utc_second'],a[-1]['utc_second']),(3600,7140));self.assertEqual((b[0]['utc_second'],b[-1]['utc_second']),(60,3600));self.assertEqual(left['present_minute_ticks'],right['present_minute_ticks'])
    def test_before_origin_unavailable(self):
        w,items=kernel.window([dict(utc_second=3600,source_row=1)],0,0,'RIGHT_CLOSED_END_LABEL');self.assertFalse(w['available']);self.assertIsNone(w['absent_expected_minute_ticks']);self.assertEqual(items,[])
    def test_incomplete_prefix_tail(self):
        header='Timestamp,'+','.join('c'+str(i) for i in range(10))+'\r\n';line=lambda t:t+','+','.join(['1']*9+['NA'])+'\r\n'
        raw=(header+line('2015-02-01 00:00:00-05:00')+line('2015-02-01 00:01:00-05:00')+'2015-02-01 00:02:00-05:00,1,').encode()
        with tempfile.TemporaryDirectory(prefix='nist-prefix-control-') as folder:
            path=Path(folder)/'fixture.csv';path.write_bytes(raw);primary=kernel.prefix(path,'2015-02-01 00:00:00-05:00',['','NA']);other=audit.prefix(path,dict(origin='2015-02-01 00:00:00-05:00'),['','NA']);self.assertEqual(primary,other);self.assertEqual(primary[2]['complete_rows'],2);self.assertEqual(primary[2]['missing_cells'],2);self.assertGreater(primary[2]['discarded_incomplete_tail_bytes'],0)
    def test_duplicate_source_time(self):
        data=[dict(utc_second=0,source_row=1),dict(utc_second=0,source_row=2),dict(utc_second=3600,source_row=3)]
        with self.assertRaises(AssertionError):kernel.window(data,0,0,'LEFT_CLOSED_START_LABEL')
    def test_duplicate_JSON(self):
        with self.assertRaises(ValueError):record.decode('{"a":1,"a":2}')


if __name__=='__main__':unittest.main()
