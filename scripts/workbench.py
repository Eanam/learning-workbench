#!/usr/bin/env python3
"""Portable learning workflow. Local writes; GitHub feedback reads; deployment is explicit."""
from __future__ import annotations
import argparse, datetime as dt, hashlib, html, json, re, shutil, subprocess, sys, tempfile, os, urllib.parse, urllib.request, urllib.error
from pathlib import Path

PLUGIN=Path(__file__).resolve().parents[1]
ENGINE=PLUGIN/'skills/course-site/engine'
SLUG=re.compile(r'[A-Za-z0-9][A-Za-z0-9_-]{0,79}\Z')
REPO=re.compile(r'[A-Za-z0-9][A-Za-z0-9-]*/[A-Za-z0-9_.-]+\Z')
CONFIDENCE={'unsure','partial','confident'}
ASSISTANCE={'independent','notes','solution'}

def now():return dt.datetime.now(dt.timezone.utc).isoformat()
def digest(p):return hashlib.sha256(json.dumps(p,sort_keys=True,ensure_ascii=False).encode()).hexdigest()
def write_json(path,value,exclusive=False):
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('x' if exclusive else 'w',encoding='utf-8') as f:json.dump(value,f,ensure_ascii=False,indent=2);f.write('\n')
def read_json(path):return json.loads(path.read_text(encoding='utf-8'))
def inside(root,relative):
    if not isinstance(relative,str) or Path(relative).is_absolute():raise ValueError('Expected a relative path')
    p=(root/relative).resolve()
    if not p.is_relative_to(root.resolve()) or p==root.resolve():raise ValueError('Path must stay inside the course: '+relative)
    return p

def load_course(root):
    root=Path(root).resolve();c=read_json(root/'course.json')
    if c.get('schema_version')!=1 or not SLUG.fullmatch(c.get('course_id','')):raise ValueError('Invalid course identity')
    if not isinstance(c.get('title'),str) or not c['title'].strip():raise ValueError('Course title required')
    if c.get('feedback_repo') and not REPO.fullmatch(c['feedback_repo']):raise ValueError('Invalid feedback repository')
    if c.get('feedback_repo') and not c.get('learner'):raise ValueError('Feedback repository requires an explicit learner login')
    site=inside(root,c.get('site_dir','site'))
    # Generated output must never include state or the plugin runtime.
    if site.parts[len(root.parts)] in {'.learning','.workbench','.git'}:raise ValueError('Invalid site directory')
    ids=set()
    for lesson in c.get('lessons',[]):
        lid=lesson.get('id','')
        if not SLUG.fullmatch(lid) or lid in ids:raise ValueError('Invalid or duplicate lesson ID')
        ids.add(lid);src=inside(root,lesson['source'])
        if src.is_relative_to(site) or site.is_relative_to(src):raise ValueError('Source overlaps generated output')
    return root,c

def numbered_items(text):
    """Keep continuation paragraphs/code inside numbered questions."""
    result=[];current=[];fenced=False
    for line in text.splitlines():
        if re.match(r'^\s*(```|~~~)',line):fenced=not fenced
        match=re.match(r'^\d+[.)、]\s+(.+)',line) if not fenced else None
        if match:
            if current:result.append('\n'.join(current).strip())
            current=[match.group(1)]
        elif current:current.append(line)
    if current:result.append('\n'.join(current).strip())
    return result

def parse_source(source,lesson):
    title=lesson.get('title') or next((m.group(1) for m in re.finditer(r'^# (.+)$',source,re.M)),lesson['id'])
    # H2/H3 markers inside fenced examples do not split the lesson.
    headings=[];fence=None
    for m in re.finditer(r'^.*$',source,re.M):
        line=m.group();fm=re.match(r'^\s*(`{3,}|~{3,})',line)
        if fm:
            token=fm.group(1)[0]
            if fence==token:fence=None
            elif fence is None:fence=token
            continue
        if fence is None:
            h=re.match(r'^(#{2,3})\s+(.+?)\s*$',line)
            if h:headings.append((m.start(),m.end(),len(h.group(1)),h.group(2)))
    blocks=[];question_text=None
    for i,(start,end,level,name) in enumerate(headings):
        if level!=2:continue
        stop=next((h[0] for h in headings[i+1:] if h[2]==2),len(source))
        body=source[end:stop].strip()
        if name==lesson.get('questions_heading','思考题'):question_text=body;continue
        if name in {'你的反馈','Feedback'}:continue
        subs=[h for h in headings if end<h[0]<stop and h[2]==3]
        if subs:
            intro=source[end:subs[0][0]].strip()
            if intro:blocks.append((name,intro))
            for j,h in enumerate(subs):blocks.append((h[3],source[h[1]:(subs[j+1][0] if j+1<len(subs) else stop)].strip()))
        elif body:blocks.append((name,body))
    if not blocks:
        fallback=source.split('\n',1)[1] if '\n' in source else source
        blocks=[(title,fallback)]
    if 'questions' in lesson:
        questions=lesson['questions']
    else:
        questions=[{'id':f'q{i}','prompt':p} for i,p in enumerate(numbered_items(question_text or ''),1)]
    qids=set()
    for q in questions:
        if not isinstance(q,dict) or not SLUG.fullmatch(q.get('id','')) or q['id'] in qids or not isinstance(q.get('prompt'),str) or not q['prompt'].strip():raise ValueError('Invalid question definition')
        qids.add(q['id'])
    return title,blocks,questions

def lesson_snapshot(root,c,lesson):
    source=inside(root,lesson['source']).read_text(encoding='utf-8')
    title,blocks,questions=parse_source(source,lesson)
    # v1-compatible content hash; independent question definitions also affect version.
    version=hashlib.sha256((source+(json.dumps(lesson['questions'],sort_keys=True,ensure_ascii=False) if 'questions' in lesson else '')+(lesson.get('questions_heading','') if lesson.get('questions_heading','思考题')!='思考题' else '')).encode()).hexdigest()[:16]
    meta={'schema_version':1,'course_id':c['course_id'],'lesson_id':lesson['id'],'content_version':version,'questions':questions}
    return meta,title,blocks,source

def snapshot_path(root,lid,version):return root/'.learning/content'/lid/(version+'.json')
def form_html(questions):
    E=html.escape
    out=['<form id="learning-feedback"><p>答案自动保存在当前浏览器。提交后由导师评估，不表示已掌握。</p>']
    for i,q in enumerate(questions,1):
        qid=E(q['id'],quote=True)
        out.append(f'<fieldset><legend>思考题 {i}</legend><p>{E(q["prompt"])}</p><label for="answer-{qid}">你的答案</label><textarea id="answer-{qid}" name="{qid}" rows="7" required maxlength="12000"></textarea>')
        for kind,label,options in [('confidence','答题信心',[('unsure','不确定'),('partial','部分理解'),('confident','有信心')]),('help','作答过程',[('independent','独立作答'),('notes','参考教材或提示'),('solution','看过答案后修改')])]:
            out.append(f'<label for="{kind}-{qid}">{label}</label><select id="{kind}-{qid}" name="{kind}-{qid}">'+''.join(f'<option value="{v}">{t}</option>' for v,t in options)+'</select>')
        out.append('</fieldset>')
    out.append('''<label for="feedback-text">困惑与调整建议</label><textarea id="feedback-text" name="feedback" rows="5" maxlength="12000"></textarea><label for="issue-repo">反馈仓库（owner/repo）</label><input id="issue-repo" name="repo" placeholder="owner/repo"><p>请在 GitHub 检查后确认发布。公开仓库里的答案和反馈会公开可见。</p><p id="draft-status" role="status" aria-live="polite"></p><div class="feedback-actions"><button type="submit" class="btn go">生成反馈 Issue</button><button type="button" id="download-feedback" class="btn">下载反馈 JSON</button><button type="button" id="new-submission" class="btn">开始一次新作答</button></div><a id="issue-link" hidden target="_blank" rel="noopener noreferrer">前往 GitHub 发布反馈</a><p id="submission-status" role="status" aria-live="polite"></p></form>''')
    return ''.join(out)

def section(title,body,key=None):
    e=html.escape;key=key or title
    return f'<section class="lesson" data-title="{e(title,quote=True)}" data-short="{e(title[:24],quote=True)}" data-badge="LEARN" data-time="" data-level="" data-sub="{e(key,quote=True)}"><aside class="side-src" hidden><div class="s-text"><p>结合具体案例解释本节概念。</p></div><div class="s-key">{e(key)}</div><ul class="s-learn"><li>能用自己的话解释并应用</li></ul></aside><div class="prose">{body}</div></section>'

def _build(root,site):
    import markdown
    root,c=load_course(root)
    # Validate all sources before touching a previous build.
    lessons=[(l,*lesson_snapshot(root,c,l)) for l in c.get('lessons',[])]
    site.mkdir(parents=True,exist_ok=True)
    shutil.copytree(ENGINE/'assets',site/'assets',dirs_exist_ok=True);shutil.copy(ENGINE/'build.py',site/'build.py')
    units=[];links=[]
    for l,meta,title,blocks,source in lessons:
        folder=site/l['id'];folder.mkdir(exist_ok=True)
        rendered=[]
        for name,body in blocks:
            chunk=markdown.markdown(body,extensions=['tables','fenced_code'])
            interaction=l.get('interaction',{})
            if interaction.get('after')==name:
                if not SLUG.fullmatch(interaction.get('widget','')):raise ValueError('Invalid widget name')
                chunk+=f'<div class="stage" data-widget="{interaction["widget"]}"></div>'
            rendered.append(section(name,chunk,l.get('key_ideas',{}).get(name)))
        if meta['questions']:rendered.append(section('作答与反馈',form_html(meta['questions']),'独立作答，暴露理解，再向导师反馈。'))
        else:rendered.append(section('学习反馈',form_html([]),'本篇没有测验题，可提交自由反馈。'))
        (folder/'content.html').write_text('\n'.join(rendered),encoding='utf-8')
        interaction=l.get('interaction')
        if interaction:shutil.copy(inside(root,interaction['script']),folder/'widgets.js')
        else:(folder/'widgets.js').write_text('window.SYMBOLS = {};\n',encoding='utf-8')
        (folder/'lesson-meta.js').write_text('window.LESSON_META = '+json.dumps(meta,ensure_ascii=False)+';\n',encoding='utf-8')
        snapshot={'meta':meta,'source':source,'source_path':l['source']}
        sp=snapshot_path(root,l['id'],meta['content_version'])
        if sp.exists() and read_json(sp)!=snapshot:raise ValueError('Content version collision')
        if not sp.exists():write_json(sp,snapshot,exclusive=True)
        units.append({'id':l['id'],'name':title,'folder':l['id'],'color':'#7a61cc','status':'ready','blurb':l.get('blurb','')})
        links.append(f'<li><a href="{l["id"]}/index.html">{html.escape(title)}</a></li>')
    write_json(site/'classbook.json',{'title':c['title'],'subtitle':'互动学习工作台','description':c.get('description',c['title']),'brand':[c['title'],'学习手册'],'credit_short':['Learning Workbench','自主学习'],'avatar':'✦','key':'learning-'+c['course_id'],'lang':c.get('language','zh-CN'),'languages':c.get('languages',{}),'units':units})
    (site/'feedback-config.js').write_text('window.FEEDBACK_CONFIG = '+json.dumps({'repo':c.get('feedback_repo',''),'author':c.get('learner','')},ensure_ascii=False)+';\n',encoding='utf-8')
    (site/'home.html').write_text('<section class="prose" style="max-width:850px;margin:40px auto;padding:24px"><h1>'+html.escape(c['title'])+'</h1><p>阅读、探索、作答，再根据反馈调整学习路径。浏览进度不代表已掌握。</p><ol>'+''.join(links)+'</ol><p>Learning Workbench · 基于 BloomTutor 教学方法与 Classbook 引擎。</p></section>',encoding='utf-8')
    (site/'.nojekyll').touch()
    shutil.copytree(PLUGIN/'licenses',site/'licenses',dirs_exist_ok=True)
    for name in ['LICENSE','THIRD_PARTY_NOTICES.md']:shutil.copy(PLUGIN/name,site/name)
    subprocess.run([sys.executable,str(site/'build.py')],check=True)
    (site/'.workbench-generated').write_text(c['course_id']+'\n')

def build(root):
    root,c=load_course(root);target=inside(root,c.get('site_dir','site'))
    if target.exists() and (not (target/'.workbench-generated').is_file() or (target/'.workbench-generated').read_text().strip()!=c['course_id']):
        raise ValueError('Output already exists and is not owned by this course; choose a new site_dir')
    staging=root/'.learning/staging';staging.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=staging) as tmp:
        stage=Path(tmp)/'site';_build(root,stage)
        backup=Path(tmp)/'previous'
        target.parent.mkdir(parents=True,exist_ok=True)
        if target.exists():os.replace(target,backup)
        try:os.replace(stage,target)
        except BaseException:
            if backup.exists():os.replace(backup,target)
            raise
    print('Site:',target)

def init(root,course_id,title,repo='',learner='',site_dir='site'):
    root=Path(root).resolve();root.mkdir(parents=True,exist_ok=True)
    if (root/'course.json').exists():raise ValueError('course.json already exists; edit it rather than reinitialize')
    if not SLUG.fullmatch(course_id):raise ValueError('Use a stable slug as course_id')
    if repo and (not REPO.fullmatch(repo) or not learner):raise ValueError('Feedback repo requires owner/repo and learner login')
    lessons=[{'id':p.stem,'source':p.name} for p in sorted(root.glob('[0-9][0-9]*.md')) if SLUG.fullmatch(p.stem)]
    inside(root,site_dir)
    write_json(root/'course.json',{'schema_version':1,'course_id':course_id,'title':title,'language':'zh-CN','site_dir':site_dir,'feedback_repo':repo,'learner':learner,'lessons':lessons},exclusive=True)
    ignore=root/'.gitignore';text=ignore.read_text() if ignore.exists() else ''
    for pattern in ['.learning/','.venv/','__pycache__/']:
        if pattern not in text.splitlines():text+=('\n' if text and not text.endswith('\n') else '')+pattern+'\n'
    ignore.write_text(text)
    print('Initialized:',root/'course.json')

def validate_payload(root,c,p):
    if not isinstance(p,dict) or p.get('schema_version')!=1 or p.get('course_id')!=c['course_id']:raise ValueError('Wrong course or schema')
    lid=p.get('lesson_id','');version=p.get('content_version','');sid=p.get('submission_id','')
    if not isinstance(lid,str) or not SLUG.fullmatch(lid) or lid not in {l['id'] for l in c['lessons']}:raise ValueError('Unknown lesson')
    if not isinstance(sid,str) or not re.fullmatch(r'[A-Za-z0-9-]{8,100}',sid):raise ValueError('Invalid submission ID')
    if not isinstance(version,str) or not re.fullmatch(r'[a-f0-9]{16}',version):raise ValueError('Invalid content version')
    path=snapshot_path(root,lid,version)
    if not path.exists():raise ValueError('Unknown published content version; build or recover snapshot before import')
    snapshot=read_json(path);expected={q['id'] for q in snapshot['meta']['questions']};answers=p.get('answers')
    if not isinstance(answers,list) or len(answers)!=len(expected):raise ValueError('Answer count does not match this version')
    if any(not isinstance(a,dict) for a in answers) or {a.get('question_id') for a in answers}!=expected:raise ValueError('Question IDs do not match this version')
    for a in answers:
        if not isinstance(a.get('answer'),str) or not a['answer'].strip() or len(a['answer'])>12000:raise ValueError('Invalid answer')
        if a.get('confidence') not in CONFIDENCE or a.get('assistance') not in ASSISTANCE:raise ValueError('Invalid answer metadata')
    if not isinstance(p.get('feedback'),str) or len(p['feedback'])>12000:raise ValueError('Invalid free feedback')
    return snapshot

def import_payload(root,c,p,origin):
    validate_payload(root,c,p)
    path=root/'.learning/inbox'/(p['submission_id']+'.json');h=digest(p)
    if path.exists():
        if read_json(path)['payload_sha256']!=h:raise ValueError('Submission ID reused with modified content; start a new submission')
        print('Already imported:',p['submission_id']);return
    write_json(path,{'status':'pending_review','imported_at':now(),'origin':origin,'payload_sha256':h,'payload':p},exclusive=True)
    print('Imported:',p['submission_id'])

def api(path,params=None):
    # Pass GET query fields through gh's typed CLI parameters, not an ampersand URL.
    # This avoids gh treating `&page=...` as additional CLI syntax.
    command=['gh','api','--method','GET',path]
    for key,value in (params or {}).items():
        flag='--field' if isinstance(value,(int,float)) and not isinstance(value,bool) else '--raw-field'
        command.extend([flag,f'{key}={value}'])
    return json.loads(subprocess.run(command,check=True,capture_output=True,text=True).stdout)

MAX_ATTACHMENT_BYTES=2*1024*1024
ISSUE_SUBMISSION_RE=re.compile(r'(?im)^\s*提交 ID\s*[：:]\s*([a-f0-9-]{36})\s*$')
ATTACHMENT_URL_RE=re.compile(r'https://github\.com/(?:user-attachments/files/\d+/[^\s)<>"\]]+|[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+/files/\d+/[^\s)<>"\]]+)',re.I)

def issue_submission_id(body):
    matches=ISSUE_SUBMISSION_RE.findall(body or '')
    if len(matches)!=1:raise ValueError('Issue must contain exactly one submission ID before downloading its attachment')
    return matches[0]

def attachment_url_from_issue(body):
    # Accept only GitHub attachment URLs; never fetch arbitrary URLs from Issue text.
    urls=list(dict.fromkeys(ATTACHMENT_URL_RE.findall(body or '')))
    if len(urls)!=1:raise ValueError(f'Expected exactly one GitHub JSON attachment URL; found {len(urls)}')
    url=urls[0].rstrip('.,;')
    parsed=urllib.parse.urlsplit(url)
    if parsed.scheme!='https' or parsed.hostname!='github.com' or parsed.username or parsed.password or parsed.port not in (None,443):
        raise ValueError('Attachment URL is not an allowed GitHub HTTPS URL')
    if not parsed.path.lower().endswith('.json'):raise ValueError('GitHub attachment filename must end in .json')
    return urllib.parse.urlunsplit(('https','github.com',parsed.path,'',''))

class SafeAttachmentRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        old=urllib.parse.urlsplit(req.full_url);new=urllib.parse.urlsplit(newurl)
        if new.scheme!='https' or new.username or new.password or new.port not in (None,443):
            raise urllib.error.URLError('Attachment redirected to a disallowed URL')
        host=(new.hostname or '').lower()
        if host!='github.com' and not host.endswith('.githubusercontent.com'):
            raise urllib.error.URLError('Attachment redirected outside GitHub asset hosts')
        # Do not forward the GitHub API credential to a different host.
        headers={k:v for k,v in req.headers.items() if k.lower() not in {'authorization','cookie','host'}}
        if old.hostname==new.hostname:
            headers.update({k:v for k,v in req.headers.items() if k.lower() in {'authorization','cookie'}})
        return urllib.request.Request(newurl,data=req.data,headers=headers,origin_req_host=req.origin_req_host,unverifiable=True,method=req.get_method())

def github_token():
    result=subprocess.run(['gh','auth','token','--hostname','github.com'],check=True,capture_output=True,text=True)
    token=result.stdout.strip()
    if not token:raise ValueError('gh has no GitHub token available for attachment download')
    return token

def fetch_attachment_json(url,token,opener=None):
    opener=opener or urllib.request.build_opener(SafeAttachmentRedirect())
    request=urllib.request.Request(url,headers={'Authorization':'Bearer '+token,'Accept':'application/json, application/octet-stream','User-Agent':'learning-workbench'})
    try:
        with opener.open(request,timeout=30) as response:
            final=urllib.parse.urlsplit(response.geturl())
            if final.scheme!='https' or ((final.hostname or '').lower()!='github.com' and not (final.hostname or '').lower().endswith('.githubusercontent.com')):
                raise ValueError('Attachment resolved to a disallowed host')
            declared=response.headers.get('Content-Length')
            if declared and int(declared)>MAX_ATTACHMENT_BYTES:raise ValueError('JSON attachment exceeds 2 MiB limit')
            raw=response.read(MAX_ATTACHMENT_BYTES+1)
        if len(raw)>MAX_ATTACHMENT_BYTES:raise ValueError('JSON attachment exceeds 2 MiB limit')
        payload=json.loads(raw.decode('utf-8-sig'))
        if not isinstance(payload,dict):raise ValueError('JSON attachment must contain an object')
        return payload
    except ValueError:raise
    except Exception as exc:
        # Do not echo tokens or potentially signed redirect URLs into the transcript.
        raise ValueError(f'Could not fetch the verified GitHub attachment ({type(exc).__name__})') from None

def sync(root,file=None,issue=None):
    root,c=load_course(root)
    if file:
        import_payload(root,c,read_json(Path(file)),{'type':'manual-file','file':Path(file).name,'repo':c.get('feedback_repo'),'issue':issue,'author_verified':False});return
    repo=c.get('feedback_repo');author=c.get('learner')
    if not repo or not author:raise ValueError('Configure feedback_repo and learner before syncing')
    errors=[];page=1;token=None
    while True:
        issues=api(f'repos/{repo}/issues',{'state':'all','per_page':100,'page':page})
        for item in issues:
            if 'pull_request' in item or item['user']['login'].lower()!=author.lower():continue
            body=item.get('body') or ''
            if body.startswith('<!-- bloom-feedback:attachment:v1 -->'):
                try:
                    expected_sid=issue_submission_id(body)
                    url=attachment_url_from_issue(body)
                    if token is None:token=github_token()
                    payload=fetch_attachment_json(url,token)
                    if payload.get('course_id')!=c['course_id']:continue
                    if payload.get('submission_id')!=expected_sid:raise ValueError('Attachment submission ID does not match the verified Issue')
                    import_payload(root,c,payload,{'type':'github-issue-attachment','repo':repo,'number':item['number'],'url':item['html_url'],'author':item['user']['login'],'author_verified':True,'attachment_url':url,'updated_at':item['updated_at']})
                except (ValueError,TypeError,KeyError,json.JSONDecodeError) as e:errors.append(f'Issue #{item["number"]}: {e}')
                continue
            if not body.startswith('<!-- bloom-feedback:v1 -->'):continue
            try:
                matches=re.findall(r'^```json\s*\n(.*?)\n```\s*$',body,re.M|re.S)
                if len(matches)!=1:raise ValueError('Expected one fenced JSON payload')
                payload=json.loads(matches[0])
                if isinstance(payload,dict) and payload.get('course_id')!=c['course_id']:continue
                import_payload(root,c,payload,{'type':'github-issue','repo':repo,'number':item['number'],'url':item['html_url'],'author':item['user']['login'],'author_verified':True,'updated_at':item['updated_at']})
            except (ValueError,TypeError,KeyError,json.JSONDecodeError) as e:errors.append(f'Issue #{item["number"]}: {e}')
        if len(issues)<100:break
        page+=1
    if errors:raise ValueError('\n'.join(errors))

def status(root):
    root,c=load_course(root);pending=[];reviewed=[]
    for path in sorted((root/'.learning/inbox').glob('*.json')):
        record=read_json(path);review=root/'.learning/reviews'/path.name
        if review.exists() and read_json(review).get('payload_sha256')==record['payload_sha256']:
            reviewed.append({'submission_id':path.stem,'decision':read_json(review)['decision']})
        else:pending.append(path.stem)
    print(json.dumps({'course_id':c['course_id'],'lessons':[l['id'] for l in c['lessons']],'pending_reviews':pending,'reviews':reviewed},ensure_ascii=False,indent=2))

def record_review(root,file,course_override=None):
    root,c=load_course(root);c=course_override or c;review=read_json(Path(file));sid=review.get('submission_id','')
    if not re.fullmatch(r'[A-Za-z0-9-]{8,100}',sid):raise ValueError('Invalid submission ID')
    original=read_json(root/'.learning/inbox'/(sid+'.json'));p=original['payload'];validate_payload(root,c,p)
    if review.get('payload_sha256')!=original['payload_sha256']:raise ValueError('Review must cite exact payload hash')
    if review.get('decision') not in {'clarify','practice','advance','hold'}:raise ValueError('Invalid decision')
    evidence=review.get('evidence');answers={a['question_id']:a['answer'] for a in p['answers']}
    if not isinstance(evidence,list) or len(evidence)!=len(answers) or any(not isinstance(e,dict) for e in evidence) or {e.get('question_id') for e in evidence}!=set(answers):raise ValueError('Provide evidence for every answer')
    for e in evidence:
        if e.get('verdict') not in {'correct','partial','incorrect','unverified'} or not isinstance(e.get('rationale'),str) or not e['rationale'].strip():raise ValueError('Verdict and rationale required')
        if not isinstance(e.get('quote'),str) or not e['quote'] or e['quote'] not in answers[e['question_id']]:raise ValueError('Evidence quote must occur in the actual answer')
    if not isinstance(review.get('next_action'),str) or not review['next_action'].strip():raise ValueError('Describe next action')
    dest=root/'.learning/reviews'/(sid+'.json')
    if dest.exists():raise ValueError('Review already recorded; preserve history and resolve amendments explicitly')
    review['recorded_at']=now();write_json(dest,review,exclusive=True);print('Recorded review:',dest)

def prepare_deploy(root):
    root,c=load_course(root);runtime=root/'.workbench/learning-workbench'
    if root.is_relative_to(PLUGIN) or PLUGIN.is_relative_to(root):raise ValueError('Runtime export requires a separate course directory')
    if runtime.exists():raise ValueError('Vendored runtime already exists; review before replacing')
    site=c.get('site_dir','site')
    if not re.fullmatch(r'[A-Za-z0-9_-]+',site):raise ValueError('CI site_dir must be a simple directory name')
    workflow=root/'.github/workflows/learning-pages.yml'
    if workflow.exists():raise ValueError('learning-pages.yml already exists')
    # Ship the complete portable package so CI never depends on the original plugin location.
    shutil.copytree(PLUGIN,runtime,ignore=shutil.ignore_patterns('__pycache__','.git','dist'))
    site=c.get('site_dir','site')
    if not re.fullmatch(r'[A-Za-z0-9_-]+',site):raise ValueError('CI site_dir must be a simple directory name')
    workflow=root/'.github/workflows/learning-pages.yml'
    if workflow.exists():raise ValueError('learning-pages.yml already exists')
    workflow.parent.mkdir(parents=True,exist_ok=True)
    workflow.write_text('''name: Learning Workbench Pages
on:
  workflow_dispatch:
permissions:
  contents: read
  pages: write
  id-token: write
concurrency:
  group: pages
  cancel-in-progress: false
jobs:
  deploy:
    runs-on: ubuntu-latest
    environment:
      name: github-pages
      url: ${{ steps.deployment.outputs.page_url }}
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: '3.12'
      - run: pip install -r .workbench/learning-workbench/scripts/requirements.txt
      - run: python .workbench/learning-workbench/scripts/workbench.py build --course .
      - uses: actions/configure-pages@v5
      - uses: actions/upload-pages-artifact@v3
        with:
          path: '''+site+'''
      - id: deployment
        uses: actions/deploy-pages@v4
''',encoding='utf-8')
    print('Prepared local workflow; review, commit and push before explicit deployment:',workflow)

def deploy(root):
    root,c=load_course(root);repo=c.get('site_repo') or c.get('feedback_repo')
    if not repo or not REPO.fullmatch(repo):raise ValueError('Configure site_repo or feedback_repo')
    if not (root/'.github/workflows/learning-pages.yml').exists():raise ValueError('Run prepare-deploy first')
    # Never changes repository visibility or creates repositories.
    r=subprocess.run(['gh','api',f'repos/{repo}/pages'],capture_output=True,text=True)
    if r.returncode:subprocess.run(['gh','api','--method','POST',f'repos/{repo}/pages','-f','build_type=workflow'],check=True)
    else:
        page=json.loads(r.stdout)
        if page.get('build_type')!='workflow':raise ValueError('Existing Pages uses another source; review migration explicitly')
    subprocess.run(['gh','workflow','run','learning-pages.yml','--repo',repo],check=True)
    print('Deployment dispatched. Watch the run and verify the resulting HTTP site before reporting success.')

def main():
    ap=argparse.ArgumentParser(description=__doc__);subs=ap.add_subparsers(dest='command',required=True)
    for name in ['init','build','sync','status','record-review','prepare-deploy','deploy']:
        sub=subs.add_parser(name);sub.add_argument('--course',required=True,type=Path)
        if name=='init':
            sub.add_argument('--id',required=True);sub.add_argument('--title',required=True);sub.add_argument('--repo',default='');sub.add_argument('--learner',default='');sub.add_argument('--site-dir',default='site')
        if name=='sync':sub.add_argument('--file',type=Path);sub.add_argument('--issue',type=int)
        if name=='record-review':sub.add_argument('--file',required=True,type=Path)
    a=ap.parse_args()
    try:
        if a.command=='init':init(a.course,a.id,a.title,a.repo,a.learner,a.site_dir)
        elif a.command=='build':build(a.course)
        elif a.command=='sync':sync(a.course,a.file,a.issue)
        elif a.command=='status':status(a.course)
        elif a.command=='record-review':record_review(a.course,a.file)
        elif a.command=='prepare-deploy':prepare_deploy(a.course)
        elif a.command=='deploy':deploy(a.course)
    except (ValueError,KeyError,FileNotFoundError,json.JSONDecodeError) as e:ap.exit(1,f'Error: {e}\n')
if __name__=='__main__':main()
