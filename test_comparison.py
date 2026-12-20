import copy,unittest
from unittest.mock import patch
import finance_kb as kb
class ComparisonTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):cls.model=kb.BM25();cls.qs=[q for q in kb.read('questions.json') if q['id'] in [8,9]]
 def test_both_questions_all_companies(self):
  for q in self.qs:
   with self.subTest(question=q['id']):
    r=self.model.ask(q['q']);self.assertTrue(r['complete'])
    self.assertEqual([c['company'] for c in r['comparisons']],q['expected_order'])
    for ref in q['company_references']:
     a=next(c for c in r['comparisons'] if c['company']==ref['company'])
     for key in ['source','page','value_yuan','scope','unit']:self.assertEqual(a[key],ref[key])
 def test_missing_company_does_not_rank(self):
  r=self.model.ask(self.qs[0]['q'],'2024A');self.assertFalse(r['complete'])
  self.assertTrue(all('rank' not in c for c in r['comparisons']))
 def test_unsupported_period(self):
  r=self.model.ask(self.qs[0]['q'].replace('2024','2023'));self.assertFalse(r['comparisons'])
  r=self.model.ask(self.qs[0]['q'].replace('2024年','2024年上半年'));self.assertFalse(r['comparisons'])
 def test_values_are_read_from_evidence(self):
  original=kb.read;pages=copy.deepcopy(original('pages.json'))
  for p in pages:
   if p['source']=='WLY2024A' and p['page']==7:p['text']=p['text'].replace('89,175,178,322.70','999,999,999,999.99')
  def checked_read(name):
   if name in ['questions.json','evaluation.json']:raise AssertionError('runtime must not read test answers')
   return pages if name=='pages.json' else original(name)
  with patch.object(kb,'read',checked_read):r=self.model.ask(self.qs[0]['q'])
  self.assertEqual(r['comparisons'][0]['company'],'五粮液')
  self.assertEqual(r['comparisons'][0]['value_yuan'],'999999999999.99')
if __name__=='__main__':unittest.main(verbosity=2)
