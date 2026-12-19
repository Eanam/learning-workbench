import importlib.util,json,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
P=Path(__file__).resolve().parents[1];sys.path.insert(0,str(P/'scripts'))
import workflow as f
import workbench as w
class WorkflowTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name)/'course';self.root.mkdir()
  (self.root/'01.md').write_text('# 首课\n\n## 正文内容\n\n内容\n\n## 思考题\n\n1. 为什么？\n')
  w.init(self.root,'test-course','测试','example/course','learner');w.build(self.root);c=w.load_course(self.root)[1];meta,*_=w.lesson_snapshot(self.root,c,c['lessons'][0]);self.sid='initial-submission-123'
  self.payload={**meta,'submission_id':self.sid,'answers':[{'question_id':'q1','answer':'因为存在反馈','confidence':'unsure','assistance':'independent'}],'feedback':''};w.import_payload(self.root,c,self.payload,{'type':'test'})
 def tearDown(self):self.tmp.cleanup()
 def file(self,name,obj):
  path=self.root/name;w.write_json(path,obj);return path
 def review(self,decision):
  s=f.read(self.root);record=w.read_json(self.root/'.learning/inbox'/(s['submission_id']+'.json'))
  return self.file('review.json',{'submission_id':s['submission_id'],'payload_sha256':record['payload_sha256'],'decision':decision,'evidence':[{'question_id':a['question_id'],'verdict':'correct' if decision=='advance' else 'partial','quote':a['answer'],'rationale':'测试理由'} for a in record['payload']['answers']],'next_action':'测试下一步'})
 def begin(self,deploy=False):
  f.start(self.root,deploy)
  with patch.object(w,'sync'):return f.next_step(self.root)
 def teach(self):
  (self.root/'02.md').write_text('# 下一课\n\n## 正文内容\n\n新内容\n\n## 思考题\n\n1. 新问题？\n');c=w.load_course(self.root)[1];c['lessons'].append({'id':'02','source':'02.md'});w.write_json(self.root/'course.json',c);return f.taught(self.root,'02')
 def test_full_remediation_resume_then_build_and_deploy(self):
  self.assertEqual(self.begin(True)['phase'],'review');f.record_review(self.root,self.review('clarify'))
  self.assertEqual(f.read(self.root)['phase'],'remediate')
  with self.assertRaises(ValueError):f.taught(self.root,'01')
  s=f.remediate(self.root,self.file('remediation.json',{'explanation':'具体补讲','questions':[{'id':'r1','prompt':'请解释反馈'}]}));self.assertEqual(s['phase'],'waiting_answer')
  self.assertEqual(f.start(self.root,True)['run_id'],s['run_id'])
  with self.assertRaises(ValueError):f.record_review(self.root,self.review('advance'))
  s=f.answer(self.root,self.file('answer.json',{'answers':[{'question_id':'r1','answer':'工具结果改变下一步','confidence':'partial','assistance':'notes'}]}));self.assertEqual(s['phase'],'review')
  self.assertEqual(f.record_review(self.root,self.review('advance'))['phase'],'tutor')
  self.assertEqual(self.teach()['phase'],'site');self.assertEqual(f.built(self.root)['phase'],'deploy')
  with self.assertRaises(ValueError):f.deployed(self.root,self.file('receipt.json',{'conclusion':'failure'}))
  base='https://example.github.io/course/'
  receipt={'conclusion':'success','run_url':'https://github.com/example/course/actions/runs/1','site_url':base,'checks':[{'url':base+p,'status':200,'content_verified':True} for p in ['', '02/index.html','feedback-config.js']]}
  self.assertEqual(f.deployed(self.root,self.file('receipt.json',receipt))['phase'],'complete')
  s=f.start(self.root);self.assertIn(self.sid,s['consumed'])
  with patch.object(w,'sync'):self.assertEqual(f.next_step(self.root)['phase'],'sync')
  self.assertEqual(w.read_json(self.root/'.learning/inbox'/(self.sid+'.json'))['payload'],self.payload)
 def test_failed_build_retains_stage_and_no_repeated_tutor(self):
  self.begin();f.record_review(self.root,self.review('advance'));self.teach()
  with patch.object(w,'build',side_effect=ValueError('bad build')):
   with self.assertRaises(ValueError):f.built(self.root)
  self.assertEqual(f.read(self.root)['phase'],'site')
  self.assertEqual(f.start(self.root)['phase'],'site')
  self.assertEqual(f.built(self.root)['phase'],'complete')
 def test_missing_answers_and_hold_do_not_advance(self):
  self.begin();f.record_review(self.root,self.review('practice'));f.remediate(self.root,self.file('remedy.json',{'explanation':'补讲','questions':[{'id':'r1','prompt':'解释'}]}))
  with self.assertRaises(ValueError):f.answer(self.root,self.file('empty.json',{'answers':[]}))
  self.assertEqual(f.read(self.root)['phase'],'waiting_answer')
  f.answer(self.root,self.file('answer.json',{'answers':[{'question_id':'r1','answer':'仍不清楚','confidence':'unsure','assistance':'notes'}]}));self.assertEqual(f.record_review(self.root,self.review('hold'))['phase'],'hold')
 def test_newer_feedback_precedes_old_clarify(self):
  self.begin();f.record_review(self.root,self.review('clarify'))
  state=f.read(self.root);state['phase']='sync';w.write_json(f.state_path(self.root),state)
  c=w.load_course(self.root)[1];other={**self.payload,'submission_id':'another-submission-123'};w.import_payload(self.root,c,other,{})
  with patch.object(w,'sync'):self.assertEqual(f.next_step(self.root)['submission_id'],other['submission_id'])
if __name__=='__main__':unittest.main()
