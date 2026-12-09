/* BloomTutor feedback: local drafts; explicit, user-confirmed GitHub submission. */
(() => {
  'use strict';
  const form = document.querySelector('#learning-feedback');
  if (!form) return;
  const meta = window.LESSON_META, config = window.FEEDBACK_CONFIG || {};
  const key = `bloom-feedback:${meta.course_id}:${meta.lesson_id}:${meta.content_version}`;
  const status = document.querySelector('#submission-status');
  const draftStatus = document.querySelector('#draft-status');
  const link = document.querySelector('#issue-link');
  const makeId = () => crypto.randomUUID ? crypto.randomUUID() : `s-${Date.now()}-${Math.random().toString(36).slice(2)}`;
  let draft = {submission_id:makeId(), created_at:new Date().toISOString(), values:{}};
  try { const saved = JSON.parse(localStorage.getItem(key)); if (saved && saved.values && saved.submission_id) draft=saved; }
  catch (_) { draftStatus.textContent='无法读取本地草稿，请及时下载备份。'; }
  for (const [name,value] of Object.entries(draft.values)) if (form.elements.namedItem(name)) form.elements.namedItem(name).value=value;
  if (!form.elements.repo.value) form.elements.repo.value=config.repo || '';
  function save() {
    const values=Object.fromEntries(new FormData(form));
    if (JSON.stringify(values)!==JSON.stringify(draft.values) || !draft.updated_at) draft.updated_at=new Date().toISOString();
    draft.values=values;
    try { localStorage.setItem(key,JSON.stringify(draft)); draftStatus.textContent='草稿已保存到当前浏览器。'; }
    catch (_) { draftStatus.textContent='浏览器无法保存草稿，请下载反馈 JSON 备份。'; }
  }
  form.addEventListener('input',() => { save(); link.hidden=true; status.textContent=''; });
  form.addEventListener('change',save);
  function payload() {
    save();
    return {...meta, submission_id:draft.submission_id, created_at:draft.created_at, updated_at:draft.updated_at,
      answers:meta.questions.map(q=>({question_id:q.id,answer:form.elements[q.id].value,
        confidence:form.elements[`confidence-${q.id}`].value, assistance:form.elements[`help-${q.id}`].value})),
      feedback:form.elements.feedback.value};
  }
  function download(p) {
    const url=URL.createObjectURL(new Blob([JSON.stringify(p,null,2)],{type:'application/json'}));
    const a=document.createElement('a');a.href=url;a.download=`learning-feedback-${p.submission_id}.json`;a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
  }
  document.querySelector('#download-feedback').addEventListener('click',()=>download(payload()));
  document.querySelector('#new-submission').addEventListener('click',()=>{
    if (!confirm('将清空当前答题草稿并开始新的提交。需要保留的话请先下载 JSON，是否继续？')) return;
    const repo=form.elements.repo.value; form.reset();form.elements.repo.value=repo;
    draft={submission_id:makeId(),created_at:new Date().toISOString(),values:{}};save();link.hidden=true;status.textContent='已开始新作答。';
  });
  form.addEventListener('submit',e=>{
    e.preventDefault();
    const repo=form.elements.repo.value.trim();
    if (!/^[A-Za-z0-9][A-Za-z0-9-]*\/[A-Za-z0-9_.-]+$/.test(repo)) {status.textContent='请填写有效的反馈仓库：owner/repo。';return;}
    const p=payload();
    if (p.answers.some(a=>!a.answer.trim())) { status.textContent='请填写每道题的答案，不能只输入空格。'; return; }
    // Fence breakout in learner text cannot alter the machine-readable envelope.
    const json=JSON.stringify(p,null,2).replace(/`/g,'\\u0060');
    const url=new URL(`https://github.com/${repo}/issues/new`);
    url.searchParams.set('title',`[learning-feedback] ${p.course_id}/${p.lesson_id} ${p.submission_id}`);
    url.searchParams.set('body',`<!-- bloom-feedback:v1 -->\n\n本课作答与反馈，待导师分析；不表示已掌握。\n\n\`\`\`json\n${json}\n\`\`\`\n`);
    if (url.href.length>7500) {
      download(p);
      url.searchParams.set('body',`<!-- bloom-feedback:attachment:v1 -->\n\n提交 ID：${p.submission_id}\n课程：${p.course_id} / ${p.lesson_id}\n\n答案较长，请把刚下载的 JSON 文件拖入此 Issue 后发布。`);
      status.textContent='答案较长，已下载 JSON。请在 GitHub 将文件拖入正文后再发布。';
    } else status.textContent='请打开下面链接，检查答案后点击 GitHub 的 Submit new issue。重复生成仍使用同一提交 ID。';
    link.href=url.href;link.hidden=false;
  });
})();
