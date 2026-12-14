from datetime import datetime, timedelta, timezone
from fractions import Fraction as Q
from types import SimpleNamespace
import unittest

from radiant import match_issues, metrics, origins


class RadiantTests(unittest.TestCase):
    def test_selects_hour_label_before_release_and_keeps_refusal_reason(self):
        start = datetime(2015,2,1,tzinfo=timezone.utc)
        hour = timedelta(hours=1)
        times = [start+i*hour for i in range(4)]
        rows = [SimpleNamespace(issue=stamp,target=(21000000,21000000)) for stamp in times]
        sensor = {times[0]:(Q(24),Q(20)),times[1]:(Q(41),Q(10)),times[2]:(None,Q(20))}
        plan = {"radiant_screen_degC":[10,40],"origin_radiant_label_before_issue_hours":1}
        chosen,counts = origins(rows,sensor,plan)
        self.assertEqual(chosen[times[1]][1],(24000000,20000000))
        self.assertEqual(counts,{"admitted":1,"no_source_label":1,"missing_reading":1,"outside_screen":1})

    def test_longer_window_requires_parent_support_without_future_sensor(self):
        start = datetime(2015,2,1,tzinfo=timezone.utc)
        hour = timedelta(hours=1)
        rows = [SimpleNamespace(issue=start+i*hour,target=(i,i)) for i in (0,1,3)]
        fields = {start:(rows[0],(1,2))}
        issues,selected = match_issues(rows,fields,2,[2])
        self.assertEqual(issues,[start.isoformat()])
        self.assertEqual(selected,[(rows[0],(1,2),(1,1))])

    def test_scores_keep_bias_and_empty_subgroup(self):
        self.assertEqual(metrics([-1,3]),{"MAE_K":Q(2,1000000),"bias_K":Q(1,1000000),"p95_K":Q(3,1000000)})
        self.assertEqual(metrics([]),{"MAE_K":None,"bias_K":None,"p95_K":None})


if __name__ == "__main__":
    unittest.main()
