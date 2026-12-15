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
 def test_attachment_issue_downloads_and_imports_automatically(self):
  self.build();payload=self.payload();sid='55ddf871-54fe-4f92-96a8-4e96d1a6c579';payload['submission_id']=sid
  body=f"<!-- bloom-feedback:attachment:v1 -->\n\n提交 ID：{sid}\n课程：probability / 01\n\n答案较长，请把刚下载的 JSON 文件拖入此 Issue 后发布。\n\nhttps://github.com/user-attachments/files/123456/learning-feedback-{sid}.json"
  item={'body':body,'user':{'login':'learner'},'number':2,'html_url':'https://github.com/example/course/issues/2','updated_at':'2026-12-15T00:00:00Z'}
  with patch.object(w,'api',return_value=[item]),patch.object(w,'github_token',return_value='test-token'),patch.object(w,'fetch_attachment_json',return_value=payload) as fetch:
   w.sync(self.root)
  fetch.assert_called_once_with(f'https://github.com/user-attachments/files/123456/learning-feedback-{sid}.json','test-token')
  record=json.loads(next((self.root/'.learning/inbox').glob('*.json')).read_text())
  self.assertEqual(record['payload'],payload);self.assertEqual(record['origin']['type'],'github-issue-attachment');self.assertTrue(record['origin']['author_verified'])
  with patch.object(w,'api',return_value=[item]),patch.object(w,'github_token',return_value='test-token'),patch.object(w,'fetch_attachment_json',return_value=payload):w.sync(self.root)
  self.assertEqual(len(list((self.root/'.learning/inbox').glob('*.json'))),1)
 def test_attachment_rejects_untrusted_hosts_multiple_links_and_wrong_id(self):
  sid='55ddf871-54fe-4f92-96a8-4e96d1a6c579'
  for body in [f'<!-- bloom-feedback:attachment:v1 -->\n提交 ID：{sid}\nhttps://example.com/answer.json',f'<!-- bloom-feedback:attachment:v1 -->\n提交 ID：{sid}\nhttps://github.com/user-attachments/files/1/a.json\nhttps://github.com/user-attachments/files/2/b.json']:
   with self.assertRaises(ValueError):w.attachment_url_from_issue(body)
  with self.assertRaises(ValueError):w.attachment_url_from_issue(f'<!-- bloom-feedback:attachment:v1 -->\n提交 ID：{sid}\nhttp://github.com/user-attachments/files/1/a.json')
  body=f'<!-- bloom-feedback:attachment:v1 -->\n提交 ID：{sid}\nhttps://github.com/user-attachments/files/1/a.json'
  item={'body':body,'user':{'login':'learner'},'number':2,'html_url':'https://github.com/example/course/issues/2','updated_at':'2026-12-15T00:00:00Z'}
  wrong=self.payload();wrong['submission_id']='another-submission-123'
  with patch.object(w,'api',return_value=[item]),patch.object(w,'github_token',return_value='test-token'),patch.object(w,'fetch_attachment_json',return_value=wrong):
   with self.assertRaisesRegex(ValueError,'does not match'):
    with contextlib.redirect_stdout(io.StringIO()):w.sync(self.root)
  self.assertFalse((self.root/'.learning/inbox'/f'{wrong["submission_id"]}.json').exists())
 def test_github_issues_api_passes_query_as_typed_get_fields(self):
  result=__import__('subprocess').CompletedProcess(['gh','api'],0,'[]','')
  with patch.object(w.subprocess,'run',return_value=result) as run:
   self.assertEqual(w.api('repos/example/course/issues',{'state':'all','per_page':100,'page':2}),[])
  command=run.call_args.args[0]
  self.assertEqual(command[:5],['gh','api','--method','GET','repos/example/course/issues'])
  self.assertIn(['--raw-field','state=all'],[command[i:i+2] for i in range(len(command)-1)])
  self.assertIn(['--field','per_page=100'],[command[i:i+2] for i in range(len(command)-1)])
  self.assertIn(['--field','page=2'],[command[i:i+2] for i in range(len(command)-1)])
  self.assertNotIn('&', ' '.join(command))
 def test_attachment_download_size_and_redirect_host_guards(self):
  class Response:
   headers={'Content-Length':str(w.MAX_ATTACHMENT_BYTES+1)}
   def __enter__(self):return self
   def __exit__(self,*args):pass
   def geturl(self):return 'https://github.com/user-attachments/files/1/a.json'
   def read(self,n):return b'{}'
  class Opener:
   def open(self,*args,**kwargs):return Response()
  with self.assertRaisesRegex(ValueError,'exceeds'):
   w.fetch_attachment_json('https://github.com/user-attachments/files/1/a.json','secret-token',Opener())
  req=__import__('urllib.request',fromlist=['Request']).Request('https://github.com/user-attachments/files/1/a.json',headers={'Authorization':'Bearer secret-token'})
  handler=w.SafeAttachmentRedirect()
  redirected=handler.redirect_request(req,None,302,'Found',{},'https://release-assets.githubusercontent.com/file.json')
  self.assertNotIn('Authorization',redirected.headers)
  with self.assertRaises(Exception):handler.redirect_request(req,None,302,'Found',{},'https://example.com/file.json')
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
