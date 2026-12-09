"""Browser integration of generic questions, feedback payload, and offline pages; no remote writes."""
import functools,http.server,importlib.util,json,re,tempfile,threading,urllib.parse
from pathlib import Path
from playwright.sync_api import sync_playwright
P=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('wb',P/'scripts/workbench.py');w=importlib.util.module_from_spec(spec);spec.loader.exec_module(w)
with tempfile.TemporaryDirectory() as tmp:
 root=Path(tmp)/'study';root.mkdir();(root/'01.md').write_text('# 概率\n\n## 正文内容\n\n### 随机事件\n\n掷骰子。\n\n## 思考题\n\n1. 如何解释概率？\n')
 w.init(root,'probability','概率学习','example/course','learner');c=w.load_course(root)[1];c['lessons'][0]['questions']=[{'id':'explain-event','prompt':'解释随机事件。'},{'id':'transfer_2','prompt':'换一个场景说明。'}];w.write_json(root/'course.json',c);w.build(root)
 server=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(http.server.SimpleHTTPRequestHandler,directory=str(root/'site')));threading.Thread(target=server.serve_forever,daemon=True).start()
 try:
  with sync_playwright() as p:
   browser=p.chromium.launch();page=browser.new_page(viewport={'width':1440,'height':1000});errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
   page.goto(f'http://127.0.0.1:{server.server_port}/01/index.html#s2');page.wait_for_timeout(250)
   page.locator('#answer-explain-event').fill('原始答案 ` ``` <script>，说明事件的不确定性。');page.locator('#answer-transfer_2').fill('换到抽签场景。')
   page.locator('#confidence-explain-event').select_option('confident');page.reload();page.wait_for_timeout(250);assert page.locator('#answer-transfer_2').input_value()=='换到抽签场景。'
   page.get_by_role('button',name='生成反馈 Issue').click();href=page.locator('#issue-link').get_attribute('href');body=urllib.parse.parse_qs(urllib.parse.urlparse(href).query)['body'][0];payload=json.loads(re.search(r'```json\n(.*?)\n```',body,re.S).group(1));w.validate_payload(root,c,payload)
   assert payload['answers'][0]['confidence']=='confident';sid=payload['submission_id'];w.import_payload(root,c,payload,{'type':'test','author_verified':True});page.wait_for_timeout(30);page.get_by_role('button',name='生成反馈 Issue').click();again=urllib.parse.parse_qs(urllib.parse.urlparse(page.locator('#issue-link').get_attribute('href')).query)['body'][0];again_payload=json.loads(re.search(r'```json\n(.*?)\n```',again,re.S).group(1));assert payload==again_payload;w.import_payload(root,c,again_payload,{'type':'test','author_verified':True})
   with page.expect_download() as d:page.locator('#download-feedback').click()
   assert json.loads(Path(d.value.path()).read_text())['submission_id']==sid
   page.locator('#answer-transfer_2').fill('长答案'*3000)
   with page.expect_download():page.get_by_role('button',name='生成反馈 Issue').click()
   assert 'attachment%3Av1' in page.locator('#issue-link').get_attribute('href')
   page.set_viewport_size({'width':380,'height':850});assert page.evaluate('document.documentElement.scrollWidth <= innerWidth+1');page.screenshot(path='/tmp/learning-workbench-mobile.png',full_page=True)
   page.goto((root/'site/01/index.html').as_uri()+'#s2');page.wait_for_timeout(200);assert page.locator('#learning-feedback').count()==1
   assert not errors,errors;browser.close();print('PASS: custom question IDs, draft restore, JSON roundtrip/import, long-answer fallback, mobile width, offline page, no JS errors')
 finally:server.shutdown()
