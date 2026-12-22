import unittest
from backend.blackout import parse_observations, parse_units, run_checkpoint, DataError

class BlackoutTests(unittest.TestCase):
    def setUp(self):
        self.obs = parse_observations(b'event_step,available_step,x,y,observation,source,confidence\n0,0,10,10,burning,camera,0.9\n1,3,11,10,unaffected,sensor,0.8\n2,2,12,10,affected,thermal,0.7\n')
        self.units = parse_units(b'unit_id,x,y,available_from_step,range_cells,capacity\nU-1,8,10,0,8,2\nU-2,50,50,5,4,1\n')
    def test_grid_and_checkpoint_causality(self):
        result=run_checkpoint(self.obs,self.units,1)
        self.assertEqual(result['grid']['width'],64)
        self.assertEqual(result['grid']['cell_size_m'],100)
        self.assertEqual(result['observations_used'],1)
        self.assertEqual(result['future_or_unavailable_packets_excluded'],2)
        self.assertEqual(len(result['newly_affected_probability_30m']),64)
        self.assertEqual(len(result['newly_affected_probability_30m'][0]),64)
    def test_unit_availability_is_respected(self):
        result=run_checkpoint(self.obs,self.units,1)
        self.assertTrue(all(a['unit_id']=='U-1' for a in result['resource_candidates']))
    def test_invalid_coordinate_rejected(self):
        with self.assertRaises(DataError):
            parse_observations(b'event_step,available_step,x,y,observation,source,confidence\n0,0,64,0,burning,s,1\n')
    def test_probability_out_of_range_rejected(self):
        with self.assertRaises(DataError):
            parse_observations(b'event_step,available_step,x,y,observation,source,confidence\n0,0,0,0,1.5,s,1\n')

if __name__=='__main__': unittest.main()
