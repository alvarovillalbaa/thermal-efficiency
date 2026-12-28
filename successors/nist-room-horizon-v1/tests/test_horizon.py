from datetime import datetime, timedelta, timezone
from fractions import Fraction as Q
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from independent import endpoint_pair, kernel
from rollout import Edge, recursive, supported
from run import encoded


class HorizonTests(unittest.TestCase):
    def test_recursive_model_uses_predicted_room_state(self):
        card = {'intercept_K':Q(0),'coefficients':{'external_gradient_K':Q(1,2)}}
        a = Edge(Q(20),Q(88),Q(10),Q(0),Q(0),'low_to_low')
        b = Edge(Q(88),Q(15),Q(30),Q(0),Q(0),'low_to_low')
        held = recursive(card,a.room,[a,a])
        observed = recursive(card,a.room,[a,b])
        self.assertEqual((held,observed),(Q(25,2),Q(45,2)))
        raw = [(*step[:5],True,True) for step in (a,b)]
        self.assertEqual(endpoint_pair(raw,kernel(card,2)),(held,observed))

    def test_window_never_crosses_partition_or_missing_edge(self):
        initial = datetime(2014,1,1,tzinfo=timezone.utc)
        stamps = [initial+timedelta(hours=h) for h in range(7)]
        e = Edge(Q(20),Q(21),Q(10),Q(0),Q(0),'low_to_low')
        edges = {stamps[i]:e for i in (0,1,3,5)}
        windows,counts,_ = supported(stamps,edges,(stamps[0],stamps[3],stamps[-1]),[2],encoded)
        self.assertEqual(len(windows[2,'train']),1)
        self.assertEqual(windows[2,'test'],[])
        self.assertEqual(counts['2/test/incomplete_edges'],1)
        self.assertEqual(counts['2/partition_edge/partition_edge'],4)
