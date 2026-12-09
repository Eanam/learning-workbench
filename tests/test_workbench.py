import contextlib, copy, importlib.util, io, json, shutil, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
PLUGIN=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('workbench',PLUGIN/'scripts/workbench.py');w=importlib.util.module_from_spec(spec);spec.loader.exec_module(w)

class WorkbenchTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name)/'course';self.root.mkdir()
  (self.root/'01.md').write_text('# 概率学习\n\n## 正文内容\n\n### 事件与概率\n\n骰子是一个例子。\n\n```text\n## 这是代码不是章节\n```\n\n## 思考题\n\n1. 如何解释概率？\n   请用自己的话回答。\n\n## 你的反馈\n')
  (self.root/'02.md').write_text('# 第二课\n\n## 正文内容\n\n### 条件概率\n\n改变已知信息。\n\n## 思考题\n\n1. 第一题？\n2. 第二题？\n3. 第三题？\n4. 第四题？\n')
  with contextlib.redirect_stdout(io.StringIO()):w.init(self.root,'probability','概率','example/course','learner')
 def tearDown(self):self.tmp.cleanup()
 def build(self):
  with contextlib.redirect_stdout(io.StringIO()):w.build(self.root)
 def config(self):return w.load_course(self.root)[1]
 def payload(self,lid='01'):
  c=self.config();l=next(x for x in c['lessons'] if x['id']==lid);meta,*_=w.lesson_snapshot(self.root,c,l)
  return {**meta,'submission_id':'test-submission-123','answers':[{'question_id':q['id'],'answer':'概率表示事件发生的可能性','confidence':'partial','assistance':'independent'} for q in meta['questions']],'feedback':'想看更多例子'}
 def test_multilesson_counts_and_fenced_headings(self):
  self.build();cfg=json.loads((self.root/'site/classbook.json').read_text());self.assertEqual(len(cfg['units']),2)
  self.assertEqual(len(self.payload()['questions']),1);self.assertEqual(len(self.payload('02')['questions']),4)
  self.assertNotIn('data-title="这是代码不是章节"',(self.root/'site/01/content.html').read_text())
 def test_history_duplicate_conflict_and_unknown_version(self):
  self.build();c=self.config();p=self.payload();w.import_payload(self.root,c,p,{'author_verified':True});w.import_payload(self.root,c,p,{})
  self.assertEqual(len(list((self.root/'.learning/inbox').glob('*.json'))),1)
  changed=copy.deepcopy(p);changed['feedback']='changed'
  with self.assertRaises(ValueError):w.import_payload(self.root,c,changed,{})
  with (self.root/'01.md').open('a') as f:f.write('\n新版本说明\n')
  self.build();w.validate_payload(self.root,c,p)
  bad=copy.deepcopy(p);bad['content_version']='0'*16
  with self.assertRaises(ValueError):w.validate_payload(self.root,c,bad)
 def test_question_ids_and_path_boundaries(self):
  c=self.config();c['site_dir']='../outside';w.write_json(self.root/'course.json',c)
  with self.assertRaises(ValueError):w.build(self.root)
  c['site_dir']='site';c['lessons'][0]['source']='../outside.md';w.write_json(self.root/'course.json',c)
  with self.assertRaises(ValueError):w.load_course(self.root)
 def test_custom_questions_versions_and_output_protection(self):
  c=self.config();c['lessons'][0]['questions']=[{'id':'explain-loop','prompt':'解释一下？'}];w.write_json(self.root/'course.json',c);self.build();p=self.payload();w.validate_payload(self.root,c,p)
  c['lessons'][0]['questions'][0]['prompt']='换一个问题？';w.write_json(self.root/'course.json',c);self.build();self.assertNotEqual(p['content_version'],self.payload()['content_version'])
  other=self.root/'another';other.mkdir();(other/'keep.txt').write_text('handwritten');c['site_dir']='another';w.write_json(self.root/'course.json',c)
  with self.assertRaises(ValueError):self.build()
  self.assertEqual((other/'keep.txt').read_text(),'handwritten')
 def test_stale_pages_removed_and_failed_build_preserved(self):
  self.build();before=(self.root/'site/01/index.html').read_text();c=self.config();c['lessons'].pop();w.write_json(self.root/'course.json',c);self.build();self.assertFalse((self.root/'site/02').exists())
  (self.root/'01.md').unlink()
  with self.assertRaises(FileNotFoundError):self.build()
  self.assertEqual((self.root/'site/01/index.html').read_text(),before)
 def test_review_quotes_hash_and_repeat(self):
  self.build();c=self.config();p=self.payload();w.import_payload(self.root,c,p,{'author_verified':True})
  review={'submission_id':p['submission_id'],'payload_sha256':w.digest(p),'decision':'clarify','evidence':[{'question_id':'q1','verdict':'partial','quote':'不在答案中的话','rationale':'需要澄清'}],'next_action':'请补一个具体例子'}
  path=self.root/'review.json';w.write_json(path,review)
  with self.assertRaises(ValueError):w.record_review(self.root,path)
  review['evidence'][0]['quote']='事件发生的可能性';w.write_json(path,review);w.record_review(self.root,path)
  with self.assertRaises(ValueError):w.record_review(self.root,path)
 def test_sync_filters_authors_prs_and_other_courses(self):
  self.build();p=self.payload();body='<!-- bloom-feedback:v1 -->\n\n```json\n'+json.dumps(p)+'\n```\n';item={'body':body,'user':{'login':'learner'},'number':1,'html_url':'https://github.com/example/course/issues/1','updated_at':'2026-12-09T00:00:00Z'}
  other=copy.deepcopy(item);other['user']['login']='foreign';pr={**item,'pull_request':{}}
  with patch.object(w,'api',return_value=[other,pr,item]):w.sync(self.root)
  self.assertEqual(len(list((self.root/'.learning/inbox').glob('*.json'))),1)
 def test_zero_question_lesson_feedback(self):
  c=self.config();c['lessons'][0]['questions']=[];w.write_json(self.root/'course.json',c);self.build();w.validate_payload(self.root,c,self.payload())
 def test_prepare_deploy_is_local_and_self_contained(self):
  w.prepare_deploy(self.root);runtime=self.root/'.workbench/learning-workbench';self.assertTrue((runtime/'plugin.json').exists());self.assertTrue((self.root/'.github/workflows/learning-pages.yml').exists())
  spec=importlib.util.spec_from_file_location('relocated',runtime/'scripts/workbench.py');module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
  with patch.object(w,'ENGINE',Path('/missing-original-engine')):module.build(self.root)
  self.assertTrue((self.root/'site/01/index.html').exists())
  with self.assertRaises(ValueError):w.prepare_deploy(self.root)
if __name__=='__main__':unittest.main()
