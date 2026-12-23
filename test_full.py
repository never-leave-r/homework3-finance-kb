import unittest
from unittest.mock import patch
import finance_kb as kb
import comparison
class FullTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):cls.model=kb.BM25();cls.questions=kb.read('questions.json')
 def test_eleven_unique_companies_and_real_reports(self):
  ms=kb.read('manifest.json');self.assertEqual(len({s['code'] for s in ms}),11)
  self.assertEqual(sum(s['period']=='annual' for s in ms),11)
 def test_two_panorama_questions_cover_all_eleven(self):
  for q in self.questions[7:9]:
   result=self.model.ask(q['q']);self.assertTrue(result['complete']);self.assertEqual(len(result['comparisons']),11)
   self.assertEqual([r['company'] for r in result['comparisons']],q['expected_order'])
   for ref in q['company_references']:
    row=next(r for r in result['comparisons'] if r['company']==ref['company'])
    for key in ['value_yuan','source','page','scope','unit']:self.assertEqual(row[key],ref[key])
 def test_both_indices_are_used(self):
  with patch.object(self.model,'lexical',wraps=self.model.lexical) as b,patch.object(self.model.vector,'scores',wraps=self.model.vector.scores) as v:
   hits=self.model.retrieve('2024年营业收入','2024A');self.assertTrue(b.called and v.called)
   self.assertTrue(any('bm25' in h['retrieval_ranks'] and 'vector' in h['retrieval_ranks'] for h in hits))
 def test_reference_answers_not_used_and_missing_company_refuses(self):
  original=comparison.read
  def without_evidence(name):
   if name in ['questions.json','evaluation.json','independent_references.json']:raise AssertionError('reference leakage')
   result=original(name)
   if name=='financial_table_cells.json':result=[r for r in result if r['company']!='五粮液']
   return result
  with patch.object(comparison,'read',without_evidence):result=self.model.ask(self.questions[7]['q'])
  self.assertFalse(result['complete']);self.assertEqual(len(result['comparisons']),11)
  self.assertTrue(all('rank' not in r for r in result['comparisons']))
 def test_half_year_cannot_mix_with_full_year(self):
  self.assertFalse(self.model.ask(self.questions[7]['q'].replace('2024年','2024年上半年'))['complete'])
 def test_future_price_requires_abstention(self):
  self.assertIn('证据不足',self.model.ask(self.questions[9]['q'])['answer'])
if __name__=='__main__':unittest.main(verbosity=2)
