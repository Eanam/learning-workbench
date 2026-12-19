#!/usr/bin/env python3
"""Durable orchestration for existing learning skills; no background LLM or remote writes."""
import argparse, fcntl, hashlib, json, os, re, subprocess, sys, tempfile, uuid
from pathlib import Path
import workbench as w

def state_path(root):return root/'.learning/workflow.json'
DEFINITION=w.read_json(w.PLUGIN/'workflows/learning-cycle.json')

def save(root,state):
    phase=state['phase']
    if phase not in DEFINITION['states']:raise ValueError('Unknown workflow phase')
    previous=state_path(root)
    if previous.exists():
        old=w.read_json(previous)
        if old['run_id']==state['run_id'] and old['phase']!=phase and phase not in DEFINITION['states'][old['phase']]['next']:raise ValueError('Disallowed workflow transition')
    state['next_skill']=DEFINITION['states'][phase]['skill']
    state['updated_at']=w.now();path=state_path(root);path.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile(mode='w',dir=path.parent,delete=False,encoding='utf-8') as f:
        json.dump(state,f,ensure_ascii=False,indent=2);f.write('\n');tmp=f.name
    os.replace(tmp,path)
def read(root):
    path=state_path(root)
    if not path.exists():raise ValueError('No active workflow; run start first')
    return w.read_json(path)
def require(s,phase):
    if s['phase']!=phase:raise ValueError(f'Expected {phase}, found {s["phase"]}')
def event(s,action):s['history'].append({'at':w.now(),'action':action,'phase':s['phase']})
def valid_id(value):
    if not isinstance(value,str) or not re.fullmatch(r'[A-Za-z0-9-]{8,100}',value):raise ValueError('Invalid submission ID')
    return value

def start(root,deploy=False):
    root,c=w.load_course(root);path=state_path(root)
    consumed=[]
    if path.exists():
        previous=read(root)
        if previous['phase']!='complete':return previous
        consumed=previous.get('consumed',[])+[x['submission_id'] for x in previous.get('cycles',[])]
        consumed+= [r['parent_submission'] for r in previous.get('remediation',[])]
        archive=root/'.learning/workflows'/(previous['run_id']+'.json')
        if not archive.exists():w.write_json(archive,previous,exclusive=True)
    s={'schema_version':1,'run_id':str(uuid.uuid4()),'phase':'sync','deploy_requested':deploy,'history':[], 'cycles':[], 'baseline_lessons':[l['id'] for l in c['lessons']], 'consumed':sorted(set(consumed))}
    event(s,'start');save(root,s);return s

def next_step(root):
    root,c=w.load_course(root);s=read(root)
    if s['phase']=='sync':
        w.sync(root)
        pending=[];reviewed=[]
        completed={x['submission_id'] for x in s['cycles']} | set(s.get('consumed',[]))
        # Newest lesson first: an old clarify must not block feedback to a newer lesson.
        rank={l['id']:i for i,l in enumerate(c['lessons'])}
        for p in (root/'.learning/inbox').glob('*.json'):
            record=w.read_json(p);payload=record['payload'];sid=valid_id(payload['submission_id'])
            if payload['lesson_id'] not in rank:continue
            if sid in completed:continue
            review=root/'.learning/reviews'/(sid+'.json')
            item=(rank.get(payload['lesson_id'],-1),record.get('imported_at',''),sid)
            if review.exists() and w.read_json(review).get('payload_sha256')==record['payload_sha256']:reviewed.append(item)
            else:pending.append(item)
        candidates=pending or reviewed
        if not candidates:
            s['last_message']='没有新反馈，等待下一次继续。';save(root,s);return s
        _,_,sid=max(candidates);s['submission_id']=sid;s['phase']='review';event(s,'feedback-selected');save(root,s)
    if s['phase']=='review':
        sid=valid_id(s['submission_id']);path=root/'.learning/reviews'/(sid+'.json')
        if path.exists():
            review=w.read_json(path);original=w.read_json(root/'.learning/inbox'/(sid+'.json'))
            if review.get('payload_sha256')!=original['payload_sha256']:raise ValueError('Review hash mismatch')
            s['decision']=review['decision'];s['phase']='tutor' if review['decision']=='advance' else 'remediate' if review['decision'] in {'clarify','practice'} else 'hold'
            event(s,'review-applied');save(root,s)
    return s

def remediate(root,file):
    root,c=w.load_course(root);s=read(root);require(s,'remediate');data=w.read_json(file)
    questions=data.get('questions');text=data.get('explanation')
    if not isinstance(text,str) or not text.strip():raise ValueError('Remediation explanation required')
    if not isinstance(questions,list) or not questions:raise ValueError('At least one remediation question required')
    ids=[]
    for q in questions:
        if not isinstance(q,dict) or not isinstance(q.get('id'),str) or not w.SLUG.fullmatch(q['id']) or q['id'] in ids or not isinstance(q.get('prompt'),str) or not q['prompt'].strip():raise ValueError('Invalid remediation questions')
        ids.append(q['id'])
    # Store as a normal, isolated lesson snapshot so existing feedback evaluation remains reusable.
    lid='remedial-'+uuid.uuid4().hex[:12]
    source=f'# 补课\n\n## 正文内容\n\n{text}\n\n## 思考题\n\n'+ '\n'.join(f'{i}. {q["prompt"]}' for i,q in enumerate(questions,1))+'\n'
    relative=f'.learning/remediation/{lid}.md';meta={'schema_version':1,'course_id':c['course_id'],'lesson_id':lid,'content_version':hashlib.sha256(source.encode()).hexdigest()[:16],'questions':questions}
    # Registering allows unmodified record-review validation, but stays out of generated lessons.
    original=s['submission_id'];s.setdefault('remediation',[]).append({'parent_submission':original,'lesson_id':lid,'source':relative,'meta':meta})
    w.inside(root,relative).parent.mkdir(parents=True,exist_ok=True);w.inside(root,relative).write_text(source)
    w.write_json(w.snapshot_path(root,lid,meta['content_version']),{'meta':meta,'source':source,'source_path':relative},exclusive=True)
    s['phase']='waiting_answer';event(s,'remediation-presented');save(root,s);return s

def answer(root,file):
    root,c=w.load_course(root);s=read(root);require(s,'waiting_answer');r=s['remediation'][-1];data=w.read_json(file)
    # Never modify source answers. A remediation response is a new immutable submission.
    payload={**r['meta'],'submission_id':str(uuid.uuid4()),'answers':data.get('answers'),'feedback':data.get('feedback','')}
    extended={**c,'lessons':c['lessons']+[{'id':r['lesson_id'],'source':r['source']}]}
    w.import_payload(root,extended,payload,{'type':'workflow-chat','author_verified':False,'learner':c.get('learner'),'parent_submission':r['parent_submission']})
    s['submission_id']=payload['submission_id'];s['phase']='review';event(s,'remediation-answer');save(root,s);return s

def record_review(root,file):
    root,c=w.load_course(root);s=read(root);require(s,'review');data=w.read_json(file)
    if data.get('submission_id')!=s['submission_id']:raise ValueError('Review must match active submission')
    # Keep original record-review unchanged; scoped course extension recognizes remediation IDs.
    extended={**c,'lessons':c['lessons']+[{'id':r['lesson_id'],'source':r['source']} for r in s.get('remediation',[])]}
    w.record_review(root,file,course_override=extended)
    return next_step(root)

def taught(root,lesson_id):
    root,c=w.load_course(root);s=read(root);require(s,'tutor')
    lesson=next((l for l in c['lessons'] if l['id']==lesson_id),None)
    if not lesson:raise ValueError('Register generated lesson in course.json first')
    src=w.inside(root,lesson['source'])
    if not src.is_file():raise ValueError('Generated lesson missing')
    source_sid=s.get('remediation',[{}])[0].get('parent_submission',s['submission_id'])
    original=w.read_json(root/'.learning/inbox'/(source_sid+'.json'))
    if lesson_id==original['payload']['lesson_id']:raise ValueError('Tutor output must be a next lesson, not the reviewed lesson')
    if lesson_id in s.get('baseline_lessons',[]):raise ValueError('Select a newly generated lesson for this workflow')
    s['output_lesson']=lesson_id;s['output_hash']=hashlib.sha256(src.read_bytes()).hexdigest();s['phase']='site';event(s,'lesson-generated');save(root,s);return s

def built(root):
    root,c=w.load_course(root);s=read(root);require(s,'site')
    lesson=next(l for l in c['lessons'] if l['id']==s['output_lesson'])
    if hashlib.sha256(w.inside(root,lesson['source']).read_bytes()).hexdigest()!=s['output_hash']:raise ValueError('Tutor output changed; review changes before building')
    w.build(root)
    subprocess.run([sys.executable,str(w.PLUGIN/'skills/course-site/scripts/check.py'),str(w.inside(root,c.get('site_dir','site')))],check=True)
    s['phase']='deploy' if s['deploy_requested'] else 'complete';event(s,'site-built')
    if s['phase']=='complete':s['cycles'].append({'submission_id':s['submission_id'],'lesson_id':s['output_lesson']})
    save(root,s);return s

def deployed(root,file):
    root,c=w.load_course(root);s=read(root);require(s,'deploy');data=w.read_json(file)
    if data.get('conclusion')!='success' or not str(data.get('run_url','')).startswith('https://github.com/') or not str(data.get('site_url','')).startswith('https://'):raise ValueError('Successful deployment run and verified HTTPS site required')
    checks=data.get('checks',[])
    if not isinstance(checks,list) or len(checks)<3 or any(not isinstance(x,dict) or x.get('status')!=200 or not x.get('content_verified') or not str(x.get('url','')).startswith(data['site_url']) for x in checks):raise ValueError('Provide three successful, content-verified site HTTP checks')
    s['deployment']=data;s['phase']='complete';s['cycles'].append({'submission_id':s['submission_id'],'lesson_id':s['output_lesson']});event(s,'deployment-verified');save(root,s);return s

def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('action',choices=['start','next','status','remediate','answer','review','taught','build','deployed']);ap.add_argument('--course',type=Path,required=True);ap.add_argument('--file',type=Path);ap.add_argument('--lesson');ap.add_argument('--deploy',action='store_true');a=ap.parse_args()
    try:
        root,c=w.load_course(a.course);lock=root/'.learning/workflow.lock';lock.parent.mkdir(parents=True,exist_ok=True)
        with lock.open('a') as f:
            fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
            if a.action=='start':s=start(root,a.deploy)
            elif a.action=='next':s=next_step(root)
            elif a.action=='status':s=read(root)
            elif a.action=='remediate':s=remediate(root,a.file)
            elif a.action=='answer':s=answer(root,a.file)
            elif a.action=='review':s=record_review(root,a.file)
            elif a.action=='taught':s=taught(root,a.lesson)
            elif a.action=='build':s=built(root)
            else:s=deployed(root,a.file)
        print(json.dumps(s,ensure_ascii=False,indent=2))
    except (ValueError,OSError,KeyError,TypeError) as e:ap.exit(1,f'Error: {e}\n')
if __name__=='__main__':main()
