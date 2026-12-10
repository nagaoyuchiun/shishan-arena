'use strict';
const $ = selector => document.querySelector(selector);
const esc = value => String(value).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const btn = (id, text, cls='') => `<button data-act="${id}" class="${cls}">${text}</button>`;
const code = q => `<span class="code ${q[0]}">${esc(q)}</span>`;
let db, page='new', mode='choose', tier='B', picks=[], practice='', nameDraft='', seed='', run, busy=false, timer, pending;
const modes = {choose:'自選考核',random:'隨機考核',practice:'單題練習'};
function notify(text, stay=false) {
  clearTimeout(timer);
  $('#toast').textContent=text;
  $('#toast').hidden=!text;
  if(!stay) timer=setTimeout(()=>$('#toast').hidden=true,3500);
}
async function api(action, args={}) {
  const r = await fetch('/api',{method:'POST',headers:{'Content-Type':'application/json','X-Arena':$('meta[name=key]').content},body:JSON.stringify({action,...args})});
  if(!r.headers.get('Content-Type')?.includes('json')) throw Error('請重新整理頁面，確認遊戲服務仍在執行。');
  const data=await r.json();
  if(!r.ok) throw Error(data.error);
  return data;
}
async function refresh(){
  db=await api('list');
  $('#count').textContent=db.runs.filter(r=>r.current).length;
}
function heading(title, intro) {
  $('#headline').textContent=title;
  $('#intro').textContent=intro;
  document.querySelectorAll('nav button').forEach(b=>b.classList.toggle('on',b.dataset.nav===(page==='run'?(run.current?'live':'past'):page)));
}
function picked(t){return picks.filter(q=>q[0]===t)}
function lineup(){
  return Object.entries(db.slots).map(([t,n])=>{
    const qs=picked(t);
    return `<div class="line"><strong>${db.tiers[t]}</strong>${qs.map(q=>btn('pick:'+q,q+' ×','chip '+t)).join('')}${'<span class="slot">隨機</span>'.repeat(n-qs.length)}</div>`;
  }).join('');
}
function editor(){
  const solo=mode==='practice', random=mode==='random';
  heading('建立場次',solo?'選一道題目，反覆練習，不限交卷次數。':'五個段位，25 道工務難題。挑戰滿分 18 分。');
  const modesHtml=Object.entries(modes).map(([m,title])=>btn('mode:'+m,title,m===mode?'on':'')).join('');
  const tabs=Object.entries(db.slots).map(([t,n])=>btn('tier:'+t,db.tiers[t]+(solo?'':` <small>${picked(t).length}/${n}</small>`),t===tier?'on':'')).join('');
  const questions=Object.entries(db.topics).filter(([q])=>q[0]===tier).map(([q,[title,desc]])=>{
    const on=solo?practice===q:picks.includes(q);
    return `<button data-act="pick:${q}" class="question ${on?'active':''}" aria-pressed="${on}"><span class="box">${on?'✓':''}</span><span>${code(q)}<b>${esc(title)}</b><small>${esc(desc)}</small></span></button>`;
  }).join('');
  const help=solo?'點選一道題目即可開始練習。':`可選 ${db.slots[tier]} 題，依點選順序出題，未選滿的部分隨機補齊。`;
  const left=random?`<hr><h2>隨機組卷</h2><p class="help">每個段位從五題中抽取。想讓多位選手挑戰相同題目，請填入相同的題組數字。</p>
    <label for="seed">題組數字（選填）</label><input id="seed" inputmode="numeric" maxlength="12" placeholder="留空隨機抽題" value="${esc(seed)}"><hr>${lineupRandom()}`:
    `<div class="tabs">${tabs}</div><p class="help">${help}</p>${questions}`;
  const summary=solo?(practice?code(practice)+esc(db.topics[practice][0]):'尚未選題'):random?'由系統隨機抽出 11 題':`<div class="split"><b>已選 ${picks.length} / 11 題</b>${btn('clear','清空選擇','text')}</div>${lineup()}<p class="muted">另有 ${11-picks.length} 題由系統隨機補齊</p>`;
  $('#content').innerHTML=`<div class="layout"><section class="panel"><div class="mode">${modesHtml}</div>${left}</section><aside><section class="panel"><h2>場次設定</h2><label for="name">場次名稱</label><input id="name" value="${esc(nameDraft)}" maxlength="40" autocomplete="off" placeholder="例如　Astra_第一場"><hr>${summary}<div class="actions">${btn('start',solo?'開始練習':'開始考核','primary wide')}</div></section>
    <section class="panel"><h2>${solo?'練習方式':'晉級規則'}</h2><p class="help">${solo?'練習不計分。修復題目資料夾中的程式後，回到這裡交卷。':'前九題取得 10 分可挑戰王者，王者得分後解鎖鑽石。'}</p>${solo?'':'<small>青銅、白銀各 1 次機會，黃金 2 次，王者與鑽石各 3 次。越早通過，得分越高。</small>'}</section></aside></div>`;
  $('#name').oninput=e=>nameDraft=e.target.value;
  if($('#seed')) $('#seed').oninput=e=>seed=e.target.value;
}
function lineupRandom(){
  return Object.entries(db.slots).map(([t,n])=>`<div class="split entry"><b>${db.tiers[t]}</b><span>${n} 題　每題最多 ${db.limits[t]} 分</span></div>`).join('');
}
function list(){
  const live=page==='live';
  const entries=db.runs.map((r,i)=>({...r,i})).filter(r=>!!r.current===live);
  if(!live) entries.sort((a,b)=>b.score-a.score);
  heading(live?'進行中':'歷史戰績',live?'從上次交卷的進度繼續。':'選擇已結束的場次，檢視每次交卷的結果。');
  $('#content').innerHTML=`<section class="panel">${entries.map(r=>`<div class="entry split"><div><b>${esc(r.name)}</b><small>${group(r)}　${r.current?code(r.current)+esc(db.topics[r.current][0]):'已結束'}　交卷紀錄 ${r.history.length} 筆</small></div><div class="line">${r.mode==='考核'?`<strong class="score" style="width:auto">${r.score}<small style="display:inline"> / 18</small></strong>`:''}${btn('open:'+r.i,live?'繼續':'檢視紀錄')}</div></div>`).join('')||'<p class="help">目前沒有符合的場次。</p>'+btn('new','建立場次','primary')}</section>`;
}
function group(r){return r.mode==='練習'?'單題練習':r.custom?'自選考核':'隨機考核 · 題組 '+esc(r.seed)}
function history(r){
  return [...r.history].reverse().map(h=>`<div class="entry">${code(h.q)}<b>${esc(db.topics[h.q][0])}</b><small>第 ${h.attempt} 次　${r.mode==='考核'?h.points+' 分':''}</small><div class="result ${/×|失敗|跳過/.test(h.result)?'bad':''}">${esc(h.result)}</div></div>`).join('')||'<p class="help">尚未交卷。</p>';
}
function detail(){
  const r=run,q=r.current,solo=r.mode==='練習';
  const n=r.history.filter(h=>h.q===q).length;
  heading(r.name,group(r)+'　'+(q?'進行中':'已結束'));
  const task=q?`<section class="panel"><div class="split"><h2>${code(q)}${esc(db.topics[q][0])}</h2><span class="muted">${db.tiers[q[0]]}　${solo?'不限次數':'剩餘 '+(db.limits[q[0]]-n)+' 次機會'}</span></div>
    <p class="desc">${esc(db.topics[q][1])}</p><div class="tags">${db.topics[q][2].split(' ').map(t=>'<span>'+esc(t)+'</span>').join('')}</div>
    <hr><b>題目資料夾</b><p class="help">請在下方資料夾內修復程式，儲存後再交卷。交卷會執行資料夾內的 Python 程式，請確認來源可信。</p>
    <div class="path">${esc(r.path)}</div><div class="actions">${btn('folder','開啟資料夾')}${btn('copy','複製路徑')}</div><hr>
    <div class="actions">${btn('skip','跳過此題')}${btn('submit','交卷驗收','primary')}</div></section><br>`:'';
  let status=solo?'練習不計分':`<div class="score">${r.score} / 18 分</div>`;
  if(!q&&!solo)status+='<p class="help">'+(r.index===9?'基礎題未達 10 分，考核結束。':r.index===10?'王者未得分，考核結束。':'已完成本場所有關卡。')+'</p>';
  const route=r.questions.map((id,i)=>`<div class="line">${code(id)}${esc(db.topics[id][0])}<small style="margin-left:auto">${id===q?'目前':i<r.index?(solo?'結束':r.history.filter(h=>h.q===id).reduce((a,h)=>a+h.points,0)+' 分'):q?'待挑戰':'未解鎖'}</small></div>`).join('');
  $('#content').innerHTML=`<div class="layout"><div style="min-width:0">${task}<section class="panel"><h2>交卷紀錄</h2>${history(r)}</section></div><aside><section class="panel">${status}<hr>${route}<hr>${btn('new','建立新場次','wide')}</section></aside></div>`;
}
function render(){
  if(page==='new')editor();else if(page==='run')detail();else list();
  if(db.invalid.length)notify('無法讀取場次：'+db.invalid.join('、'));
}
function ask(op){
  pending=op;
  const skip=op==='skip';
  $('#confirm h2').textContent=(skip?'跳過':'交卷')+' '+run.current+'？';
  $('#confirm p').textContent=skip?'跳過後不能返回本題。':run.mode==='練習'?'現在開始驗收，練習不限交卷次數。':'本次驗收會使用一次機會，即使程式執行失敗也會計次。';
  $('#yes').textContent=skip?'確定跳過':'確定交卷';
  $('#confirm').showModal();
}
async function handle(id){
  const [op,arg]=id.split(':');
  if(op==='mode')mode=arg;
  else if(op==='tier')tier=arg;
  else if(op==='clear')picks=[];
  else if(op==='pick'){
    if(mode==='practice')practice=arg;
    else if(picks.includes(arg))picks=picks.filter(q=>q!==arg);
    else if(picked(arg[0]).length>=db.slots[arg[0]])return notify('此段位已選滿，請先取消一題。');
    else picks.push(arg);
  }else if(op==='open'){run=db.runs[Number(arg)];page='run'}
  else if(['live','past','new'].includes(op)){await refresh();page=op}
  else if(op==='start'){
    if(!nameDraft.trim()){ $('#name').focus();return notify('請輸入場次名稱。') }
    if(mode==='practice'&&!practice)return notify('請選擇一道題目。');
    run=await api('start',{name:nameDraft, q:mode==='practice'?practice:null, picks:mode==='choose'?picks:[], seed:mode==='random'?seed.trim():''});
    nameDraft='';page='run';await refresh();
  }else if(op==='copy'){await navigator.clipboard.writeText(run.path);return notify('已複製題目路徑。')}
  else if(op==='submit'||op==='skip')return ask(op);
  else if(op==='folder'||op==='confirmed'){
    const action=op==='folder'?op:pending;
    if(action==='submit')notify('驗收中，請稍候…',true);
    run=await api(action,{name:run.name,q:run.current,attempt:run.history.length});
    if(action==='folder')return;
    await refresh();notify(run.history.at(-1).q+'　'+run.history.at(-1).result);
  }
  render();
  if(['open','start','live','past','new','confirmed'].includes(op))window.scrollTo(0,0);
}
async function execute(id){
  if(busy)return;
  busy=true; document.body.classList.add('busy');
  try{await handle(id)}catch(e){notify(e.message==='Failed to fetch'?'連線中斷，請重新啟動遊戲。':e.message)}
  finally{busy=false;document.body.classList.remove('busy')}
}
document.addEventListener('click',e=>{
  const b=e.target.closest('button');
  if(b&&(b.dataset.act||b.dataset.nav))execute(b.dataset.act||b.dataset.nav);
});
$('#cancel').onclick=()=>$('#confirm').close();
$('#yes').onclick=()=>{$('#confirm').close();execute('confirmed')};
execute('new');
