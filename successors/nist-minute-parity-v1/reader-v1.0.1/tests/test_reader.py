from pathlib import Path
import sys
import tempfile
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import audit
import kernel
import record

original=record.parent_module('tests/test_parity')
Parity=original.Parity


class Auxiliary(unittest.TestCase):
    def test_auxiliary_cells_retained(self):
        names=['Timestamp','DayOfWeek','TimeStamp_Count']+['c'+str(i) for i in range(10)]
        raw=(','.join(names)+'\n2015-02-01 00:00:00-05:00,Monday,1,'+','.join(['2']*10)+'\n').encode()
        with tempfile.TemporaryDirectory(prefix='nist-auxiliary-control-') as folder:
            path=Path(folder)/'control.csv';path.write_bytes(raw);a=kernel.prefix(path,'2015-02-01 00:00:00-05:00',['','NA']);b=audit.prefix(path,dict(origin='2015-02-01 00:00:00-05:00'),['','NA'])
            self.assertEqual(a,b);self.assertEqual(len(a[0]),11);self.assertEqual(a[2]['numeric_cells'],10);self.assertEqual(a[2]['auxiliary_cells'],2);self.assertEqual(a[2]['auxiliary_lexemes'][0]['lexemes']['DayOfWeek'],'Monday')
    def test_unknown_extra_channel_refused(self):
        names=['Timestamp','DayOfWeek','Other']+['c'+str(i) for i in range(10)];raw=(','.join(names)+'\n').encode()
        with tempfile.TemporaryDirectory(prefix='nist-auxiliary-unknown-') as folder:
            path=Path(folder)/'control.csv';path.write_bytes(raw)
            with self.assertRaises(ValueError):audit.prefix(path,dict(origin='2015-02-01 00:00:00-05:00'),['','NA'])


if __name__=='__main__':unittest.main()
