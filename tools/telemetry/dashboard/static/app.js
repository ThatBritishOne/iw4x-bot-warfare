'use strict';
const $ = id => document.getElementById(id);
let cohorts = ['human','baseline','learned'];
let labels = {human:'Human',baseline:'Baseline',learned:'After'};
let learnedCohorts = ['learned'], model = 'learned', reference = 'baseline';
let configured = false, mapCardsKey = '';
const profiles=['Balanced','Aggressive','Defensive','Tactical','Objective','Support','Opportunist'];
const metrics = [['Occupancy','coverage'],['Speed','speed'],['Stance','stance'],['Stationary','stationary'],['ADS','ads'],['Recent firing','firing']];
const visibleCohorts = () => [...new Set(['human','baseline',reference,model])];
const scoreCohorts = () => [...new Set(['baseline',reference,model])];
const label = c => labels[c] || c;
const score = v => v == null ? '—' : v.toFixed(2);
const change = v => v == null ? '—' : Math.abs(v)<0.005 ? '0.00' : (v > 0 ? '+' : '') + v.toFixed(2);
const changeClass = v => v > 0.005 ? 'positive' : v < -0.005 ? 'negative' : null;
const number = new Intl.NumberFormat('en-GB');
const fmt = v => v == null ? '—' : number.format(v);
const pct = v => v == null ? '—' : v.toFixed(1)+'%';
const timefmt = v => new Date(v*1000).toLocaleString();
const bytes = v => v == null ? '—' : v >= 1073741824 ? (v/1073741824).toFixed(1)+' GiB' : v >= 1048576 ? (v/1048576).toFixed(1)+' MiB' : (v/1024).toFixed(1)+' KiB';
let overview = null, data = null, image = null, selection = '', view = 'overview';
let lastMapUpdate = null;
let inFlight = false, mapVersion = 0, clip = null, clipTime = 0, playing = false, frame = 0;
const keyOf = r => JSON.stringify([r.map,r.mode]);
const element = (tag, text, cls) => {const e=document.createElement(tag);if(text!=null)e.textContent=text;if(cls)e.className=cls;return e;};
function row(root, values, classes=[]) {
  const tr=element('tr');
  values.forEach((v,i)=>tr.append(element('td',v,classes[i])));
  root.append(tr);
}
function head(root, values) {
  const tr=element('tr');
  values.forEach(v=>tr.append(element('th',v)));
  root.replaceChildren(tr);
}
function fillSelect(el, keys, value){
  const signature=JSON.stringify(keys.map(k=>[k,label(k)]));
  if(el.dataset.signature!==signature){
    el.replaceChildren();
    keys.forEach(k=>{const option=element('option',label(k));option.value=k;el.append(option);});
    el.dataset.signature=signature;
  }
  el.value=value;
}
function syncCohorts(){
  const nextLabels=overview.cohort_labels||labels;
  const nextLearned=overview.learned_cohorts||['learned'];
  labels=nextLabels;
  learnedCohorts=nextLearned;
  cohorts=['human','baseline',...learnedCohorts];
  if(!configured||!learnedCohorts.includes(model)){
    model=learnedCohorts[learnedCohorts.length-1]||'learned';
    reference=learnedCohorts.length>1?learnedCohorts[learnedCohorts.length-2]:'baseline';
  }
  if(reference===model||!cohorts.includes(reference)||reference==='human')reference='baseline';
  fillSelect($('model-select'),learnedCohorts,model);
  fillSelect($('reference-select'),['baseline',...learnedCohorts.filter(c=>c!==model)],reference);
  const replay=$('replay-cohort');
  const replayChoice=configured&&cohorts.includes(replay.value)?replay.value:model;
  fillSelect(replay,cohorts,replayChoice);
  configured=true;
}
function ensureCards(){
  const visible=visibleCohorts(),key=JSON.stringify(visible.map(c=>[c,label(c)]));
  if(key===mapCardsKey)return;
  mapCardsKey=key;
  const grid=$('map-grid');grid.replaceChildren();grid.dataset.count=visible.length;
  for(const c of visible){
    const card=element('article',null,'map-card');
    const top=element('div',null,'card-head'),title=element('h3');
    title.append(element('span',null,'cohort-dot '+(c==='human'?'human':c==='baseline'?'baseline':c===model?'learned':'reference')),element('span',label(c)));
    const samples=element('span','—');samples.id='occupancy-'+c+'-samples';
    top.append(title,samples);
    const canvas=element('canvas');canvas.id='occupancy-'+c+'-map';canvas.width=500;canvas.height=440;
    canvas.setAttribute('aria-label',label(c)+' occupancy map');
    const foot=element('div','No recorded data','map-foot');foot.id='occupancy-'+c+'-foot';
    card.append(top,canvas,foot);grid.append(card);
  }
}
function renderStats(){
  const sources=overview.cohorts||{},root=$('stats');root.replaceChildren();
  for(const c of visibleCohorts()){
    const s=sources[c],card=element('article');
    if(c===model)card.classList.add('selected-stat');
    card.append(element('span',label(c)+' samples'),element('strong',s?fmt(s.samples):'—'),
      element('small',s?fmt(s.archives)+' / '+fmt(s.total_archives)+' archives indexed':'Waiting for archive index'));
    root.append(card);
  }
}
async function json(url) {
  const response=await fetch(url,{cache:'no-store',signal:AbortSignal.timeout(15000)});
  if(!response.ok)throw Error('HTTP '+response.status);
  return response.json();
}
function warnings(messages) {
  $('warning').hidden=!messages.length;
  $('warning').textContent=messages.join(' · ');
}
function setStatus(text, good) {
  $('status').textContent=text;
  $('status-dot').className='dot '+(good?'good':'bad');
}
function renderOverview() {
  const records=overview.maps||[];
  const sources=overview.cohorts||{};
  syncCohorts();renderStats();ensureCards();
  const covered=records.filter(r=>r.samples[model]>0).length;
  $('coverage-count').textContent=covered+' / '+records.length;
  const live=overview.live_policy;
  $('live-policy').textContent=live?'Last seen: '+live.id+' · '+live.influence+'%':'';
  $('live-policy').title=live?'Latest policy diagnostic: '+live.map+' / '+live.mode:'';
  const sel=$('map-select');
  const current=selection;
  sel.replaceChildren();
  const list=$('map-list');list.replaceChildren();
  records.forEach(r=>{
    const key=keyOf(r);
    const option=element('option',r.map+' / '+r.mode);option.value=key;sel.append(option);
    const btn=element('button',null,'map-item');
    btn.append(element('span',r.map+' · '+r.mode),element('small',r.samples[model]?fmt(r.samples[model]):'—',r.samples[model]?'available':''));
    btn.title=r.map+' / '+r.mode+' — '+fmt(r.samples[model])+' '+label(model)+' samples';
    btn.dataset.key=key;
    btn.addEventListener('click',()=>choose(key,true));
    list.append(btn);
  });
  if(!records.length){
    const option=element('option','Waiting for telemetry…');option.value='';sel.append(option);
    selection=''; data=null; image=null; mapVersion++;renderMap();loadClip();
  }else{
    selection=records.some(r=>keyOf(r)===current)?current:keyOf(records.find(r=>r.samples[model]>0)||records[0]);
  }
  if(current!==selection&&data&&keyOf(data)!==selection){data=null;image=null;lastMapUpdate=null;renderMap();loadClip();}
  syncSelection();
  const messages=[...(overview.warnings||[])];
  if(overview.error)messages.push(overview.error);
  for(const c of cohorts){
    const s=sources[c];if(!s)continue;
    if(!s.present)messages.push(labels[c]+' archive directory not found yet.');
    if(s.truncated)messages.push(labels[c]+': viewing latest '+fmt(s.archives)+' of '+fmt(s.total_archives)+' archives.');
    if(s.unreadable||s.invalid||s.excluded)messages.push(labels[c]+': '+fmt(s.unreadable)+' unreadable archives, '+fmt(s.invalid)+' invalid and '+fmt(s.excluded)+' excluded rows.');
  }
  warnings(messages);
  $('last-update').textContent=overview.updated?'Indexed '+timefmt(overview.updated)+' · '+overview.interval+'s refresh':'Indexing archives…';
  setStatus(overview.error?'Stale snapshot':overview.ready?'Connected · auto refresh':'Indexing archives',overview.ready&&!overview.error);
  renderDiagnostics();renderProgress();
}
function syncSelection(){
  $('map-select').value=selection;
  document.querySelectorAll('.map-item').forEach(b=>b.classList.toggle('active',b.dataset.key===selection));
}
async function updateMap(resetClip=false){
  if(!selection)return;
  const token=++mapVersion;
  const [m,mode]=JSON.parse(selection);
  try{
    const next=await json('/api/map?'+new URLSearchParams({map:m,mode}));
    if(token!==mapVersion)return;
    const previous=data;
    const retained=previous && previous.map===next.map && JSON.stringify(previous.asset)===JSON.stringify(next.asset)?image:null;
    data=next;image=retained;
    if(next.asset&&!image){
      const img=new Image();
      img.onload=()=>{if(token===mapVersion&&img.naturalWidth===next.asset.width&&img.naturalHeight===next.asset.height){
        image=img;renderMap();if(view==='replay'&&clip&&clip.key===selection)updateReplayBackground();
      }};
      img.src='/api/minimap?'+new URLSearchParams({map:m});
    }
    renderMap();lastMapUpdate=overview?.updated;
    if(resetClip||!clip||!previous||keyOf(previous)!==selection)loadClip();
    else if(view==='replay'&&!playing&&!clip.rows.length)loadClip();
  }catch(e){if(token===mapVersion){lastMapUpdate=null;setStatus('Map refresh failed',false);warnings(['Could not refresh selected map. Retry or check the dashboard service.']);}}
}
async function choose(key,resetClip){
  if(!key)return;
  if(key!==selection){data=null;image=null;lastMapUpdate=null;}
  selection=key;syncSelection();stop();renderMap();if(view==='replay')loadClip();await updateMap(resetClip);
}
async function refresh(resetClip=false){
  if(inFlight)return;
  inFlight=true;$('refresh').disabled=true;
  try{
    overview=await json('/api/overview');
    const prior=selection;
    renderOverview();
    if(selection&&(resetClip||prior!==selection||!data||overview.updated!==lastMapUpdate)){await updateMap(resetClip||prior!==selection);}
  }catch(e){setStatus('Connection lost',false);warnings(['Dashboard service unavailable. Retrying automatically; last displayed data may be stale.']);}
  finally{inFlight=false;$('refresh').disabled=false;}
}
function bounds(d, extraRows=[]){
  let minX=Infinity,minY=Infinity,maxX=-Infinity,maxY=-Infinity;
  const add=(x,y)=>{minX=Math.min(minX,x);minY=Math.min(minY,y);maxX=Math.max(maxX,x);maxY=Math.max(maxY,y);};
  for(const c of cohorts){
    const v=d?.cohorts[c];if(!v)continue;
    for(const [x,y] of v.cells){add(x*128,y*128);add((x+1)*128,(y+1)*128);}
    for(const r of v.replay)add(r[2],r[3]);
  }
  for(const r of extraRows)add(r[2],r[3]);
  if(!Number.isFinite(minX))return [-512,-512,512,512];
  return [minX-64,minY-64,maxX+64,maxY+64];
}
function scene(canvas,d,img,extraRows=[]){
  const ctx=canvas.getContext('2d'),w=canvas.width,h=canvas.height;
  ctx.resetTransform();ctx.fillStyle='#0d1115';ctx.fillRect(0,0,w,h);
  let a,b,c,e,f,g;
  if(d?.asset&&img){
    const asset=d.asset;
    const s=Math.min((w-24)/asset.width,(h-24)/asset.height),dx=(w-asset.width*s)/2,dy=(h-asset.height*s)/2;
    ctx.drawImage(img,dx,dy,asset.width*s,asset.height*s);
    [a,b,c,e,f,g]=asset.matrix;
    a*=s;b*=s;c=c*s+dx;e*=s;f*=s;g=g*s+dy;
    ctx.beginPath();ctx.rect(dx,dy,asset.width*s,asset.height*s);ctx.save();ctx.clip();
  }else{
    const [x1,y1,x2,y2]=bounds(d,extraRows);
    const s=Math.min((w-30)/(x2-x1),(h-30)/(y2-y1));
    a=s;b=0;c=(w-(x2-x1)*s)/2-x1*s;e=0;f=-s;g=(h+(y2-y1)*s)/2+y1*s;
    ctx.save();
    ctx.strokeStyle='#26313a';ctx.lineWidth=1;
    const step=Math.max(128,128*Math.ceil(25/(128*s)));
    for(let x=Math.ceil(x1/step)*step;x<=x2;x+=step){ctx.beginPath();ctx.moveTo(a*x+c,15);ctx.lineTo(a*x+c,h-15);ctx.stroke();}
    for(let y=Math.ceil(y1/step)*step;y<=y2;y+=step){ctx.beginPath();ctx.moveTo(15,f*y+g);ctx.lineTo(w-15,f*y+g);ctx.stroke();}
  }
  return {ctx,matrix:[a,b,c,e,f,g],point:(x,y)=>[a*x+b*y+c,e*x+f*y+g]};
}
function renderMap(){
  const d=data;
  $('map-title').textContent=d?d.map+' / '+d.mode:'Occupancy';
  $('asset-status').textContent=d?.asset&&image?(d.asset.validated?'Calibrated minimap':'Provisional calibration — verify waypoint alignment'):'World-coordinate grid · calibrated minimap unavailable';
  let peak=0;
  for(const c of cohorts){
    const cells=d?.cohorts[c]?.cells||[], total=cells.reduce((s,r)=>s+r[2],0);
    if(total)for(const r of cells)peak=Math.max(peak,r[2]/total);
  }
  ensureCards();
  for(const c of visibleCohorts()){
    const v=d?.cohorts[c],canvas=$('occupancy-'+c+'-map'),{ctx,matrix}=scene(canvas,d,image);
    const cells=v?.cells||[],total=cells.reduce((s,r)=>s+r[2],0);
    if($('heat').checked&&total&&peak){
      const [a,b,k,e,f,g]=matrix;ctx.setTransform(a,e,b,f,k,g);
      ctx.fillStyle='#ffc04e';
      for(const [x,y,ms] of cells){ctx.globalAlpha=Math.sqrt(ms/total/peak)*Number($('opacity').value)/100;ctx.fillRect(x*128,y*128,128,128);}
      ctx.globalAlpha=1;ctx.resetTransform();
    }
    ctx.restore();
    $('occupancy-'+c+'-samples').textContent=v?fmt(v.samples)+' samples':'—';
    $('occupancy-'+c+'-foot').textContent=v?(fmt(v.seconds)+' observed s · '+fmt(v.matches)+' match groups'):learnedCohorts.includes(c)?'Waiting for '+label(c)+' telemetry on this map':'No recorded data';
  }
  const visible=visibleCohorts(),scoreKeys=scoreCohorts();
  head($('behaviour-head'),['Metric',...visible.map(label)]);
  const body=$('behaviour');body.replaceChildren();
  for(const [name,key,format] of [['Samples','samples',fmt],['Valid transitions','transitions',fmt],['Observed seconds','seconds',fmt],['Match groups','matches',fmt],['Stationary time','stationary',pct],['Mean speed (units/s)','speed',fmt],['Crouch time','crouch',pct],['Prone time','prone',pct],['ADS ≥ 50%','ads',pct],['Recent firing','firing',pct]]){
    row(body,[name,...visible.map(c=>format(d?.cohorts[c]?.[key]))]);
  }
  const profileBody=$('profile-body');profileBody.replaceChildren();
  for(const c of visible)for(const p of d?.cohorts[c]?.personalities||[]){
    row(profileBody,[label(c),profiles[p.profile]||'Unknown',fmt(p.skill),fmt(p.seconds),fmt(p.speed),pct(p.stationary),pct(p.crouch),pct(p.firing)]);
  }
  if(!profileBody.children.length)row(profileBody,['No classified bot transitions','—','—','—','—','—','—','—']);
  const scores=$('similarity');scores.replaceChildren();
  head($('similarity-head'),['Metric',...scoreKeys.map(label),label(model)+' − '+label(reference)]);
  for(const [name,k] of metrics){
    const a=d?.scores?.[reference]?.[k],b=d?.scores?.[model]?.[k],delta=a==null||b==null?null:b-a;
    row(scores,[name,...scoreKeys.map(c=>score(d?.scores?.[c]?.[k])),change(delta)],
      [null,...scoreKeys.map(()=>null),changeClass(delta)]);
  }
}
function renderProgress(){
  const rows=overview?.maps||[],body=$('progress');body.replaceChildren();
  head($('progress-head'),['Map / mode',label(reference),label(model),'Change (pts)','Paired metrics']);
  let comparable=0,improved=0,worse=0,unchanged=0;
  for(const r of rows){
    const pairs=metrics.map(([,k])=>[r.scores?.[reference]?.[k],r.scores?.[model]?.[k]])
      .filter(([a,b])=>a!=null&&b!=null);
    const a=pairs.length?pairs.reduce((s,p)=>s+p[0],0)/pairs.length:null;
    const b=pairs.length?pairs.reduce((s,p)=>s+p[1],0)/pairs.length:null;
    const delta=a==null||b==null?null:b-a;
    if(delta!=null){comparable++;if(delta>0.005)improved++;else if(delta<-.005)worse++;else unchanged++;}
    row(body,[r.map+' / '+r.mode,score(a),score(b),change(delta),pairs.length+' / '+metrics.length],
      [null,null,null,changeClass(delta),null]);
  }
  $('progress-summary').textContent=comparable?
    comparable+' / '+rows.length+' comparable map/mode pairs · '+improved+' improved · '+worse+' regressed · '+unchanged+' unchanged':
    'No paired map scores yet; each metric needs at least two match groups and 30 observed seconds per cohort.';
}
function clock(ms){const sec=Math.max(0,Math.floor(ms/1000));return Math.floor(sec/60)+':'+String(sec%60).padStart(2,'0');}
function stop(){playing=false;cancelAnimationFrame(frame);$('play').textContent='Play';}
function loadClip(){
  stop();const c=$('replay-cohort').value;
  const rows=data?.cohorts[c]?.replay||[];
  const select=$('replay-player'),prior=select.value,ids=[...new Set(rows.map(r=>r[1]))].sort((a,b)=>a-b);
  select.replaceChildren();const all=element('option','All');all.value='all';select.append(all);
  for(const id of ids){const opt=element('option','ID '+id);opt.value=String(id);select.append(opt);}
  select.value=ids.map(String).includes(prior)?prior:'all';
  const end=rows.length?rows[rows.length-1][0]:0, start=rows.length?rows[0][0]:0;
  clip={rows,start,end,data,image,key:selection};clipTime=0;
  $('scrub').max=Math.max(0,end-start);$('scrub').value=0;$('play').disabled=!rows.length||end===start;
  $('replay-info').textContent=rows.length?fmt(rows.length)+' observations · '+labels[c]+' · latest match clip':'No recorded clip for this cohort';
  drawReplay();
}
function updateReplayBackground(){
  if(clip&&clip.key===selection){clip.image=image;clip.data=data;drawReplay();}
}
function drawReplay(){
  const canvas=$('replay-map'),{ctx,point}=scene(canvas,clip?.data,clip?.image,clip?.rows||[]);
  if(!clip||!clip.rows.length){ctx.restore();$('time').textContent='0:00 / 0:00';return;}
  const t=clip.start+clipTime,players=new Map();
  for(const r of clip.rows){
    if(r[0]>t)break;
    if($('replay-player').value!=='all'&&String(r[1])!==$('replay-player').value)continue;
    if(r[0]<t-10000)continue;
    if(!players.has(r[1]))players.set(r[1],[]);
    players.get(r[1]).push(r);
  }
  for(const [id,track] of players){
    const p=track[track.length-1];if(t-p[0]>1500)continue;
    const color='hsl('+((id*137.508)%360)+' 78% 68%)';
    ctx.strokeStyle=color;ctx.globalAlpha=.6;ctx.lineWidth=1.5;
    for(let i=1;i<track.length;i++){
      const a=track[i-1],b=track[i];
      if(a[6]==null||a[6]!==b[6]||b[0]-a[0]>1500||Math.hypot(b[2]-a[2],b[3]-a[3],b[4]-a[4])>b[0]-a[0])continue;
      ctx.beginPath();ctx.moveTo(...point(a[2],a[3]));ctx.lineTo(...point(b[2],b[3]));ctx.stroke();
    }
    ctx.globalAlpha=1;const [x,y]=point(p[2],p[3]);ctx.fillStyle=color;ctx.beginPath();ctx.arc(x,y,5,0,Math.PI*2);ctx.fill();
    if(p[7]!=null){const a=p[7]*Math.PI/18000;const q=point(p[2]+Math.cos(a)*128,p[3]+Math.sin(a)*128);const dx=q[0]-x,dy=q[1]-y,len=Math.hypot(dx,dy)||1;ctx.strokeStyle=color;ctx.beginPath();ctx.moveTo(x,y);ctx.lineTo(x+12*dx/len,y+12*dy/len);ctx.stroke();}
  }
  ctx.restore();$('scrub').value=clipTime;$('time').textContent=clock(clipTime)+' / '+clock(clip.end-clip.start);
}
function play(){
  if(playing){stop();return;}
  if(!clip||clip.end===clip.start)return;
  if(clipTime>=clip.end-clip.start)clipTime=0;
  playing=true;$('play').textContent='Pause';let last=performance.now();
  function step(now){
    if(!playing)return;
    clipTime=Math.min(clip.end-clip.start,clipTime+(now-last)*Number($('speed').value));last=now;
    drawReplay();
    if(clipTime>=clip.end-clip.start){stop();return;}
    frame=requestAnimationFrame(step);
  }
  frame=requestAnimationFrame(step);
}
function renderHistory(){
  const o=overview||{},runs=o.model_histories||(o.model?[o.model]:[]);
  const select=$('history-select'),prior=select.value,signature=JSON.stringify(runs.map(a=>a.label));
  if(select.dataset.signature!==signature){
    select.replaceChildren();runs.forEach((run,i)=>{const option=element('option',run.label);option.value=String(i);select.append(option);});
    select.dataset.signature=signature;
  }
  select.value=runs[Number(prior)]&&prior!==''?prior:String(Math.max(0,runs.length-1));
  select.disabled=!runs.length;
  const model=runs[Number(select.value)],c=$('loss-chart'),ctx=c.getContext('2d');
  ctx.clearRect(0,0,c.width,c.height);
  $('model-info').textContent=model?model.selection+' by epoch · Final checkpoint validation '+(model.validation_loss?.toFixed(4)??'—')+' · Test '+(model.test_loss?.toFixed(4)??'—'):'Provide --model-dir or candidate metrics.json to display training history.';
  if(model){
    const vals=model.history,lo=Math.min(...vals),hi=Math.max(...vals),span=hi-lo||1;
    const x=i=>42+i*(c.width-60)/Math.max(1,vals.length-1),y=v=>20+(hi-v)*(c.height-54)/span;
    ctx.strokeStyle='#364553';ctx.fillStyle='#a9b6c3';ctx.font='12px system-ui';
    for(let j=0;j<=4;j++){const v=lo+span*j/4,yy=y(v);ctx.beginPath();ctx.moveTo(42,yy);ctx.lineTo(c.width-18,yy);ctx.stroke();ctx.fillText(v.toFixed(3),4,yy+3);}
    ctx.strokeStyle='#84aee0';ctx.lineWidth=2;ctx.beginPath();vals.forEach((v,i)=>i?ctx.lineTo(x(i),y(v)):ctx.moveTo(x(i),y(v)));ctx.stroke();
    ctx.fillStyle='#a9b6c3';ctx.fillText('Epoch 1',42,c.height-10);ctx.fillText('Epoch '+vals.length,c.width-85,c.height-10);
  }
}
function renderDiagnostics(){
  const o=overview||{},r=o.resources||{};
  renderHistory();
  const candidateBox=$('candidate'), candidate=o.candidate;
  candidateBox.replaceChildren();
  if(!candidate)candidateBox.append(element('p','Provide --candidate-dir with comparison.json to see the offline comparison.'));
  else{
    candidateBox.append(element('h3',candidate.label));
    if(candidate.reference_sha256&&candidate.candidate_sha256)
      candidateBox.append(element('p',candidate.reference_sha256+' → '+candidate.candidate_sha256+' · lower is better','note'));
    const max=Math.max(candidate.reference_loss,candidate.candidate_loss,0.000001);
    for(const [name,value,color] of [['Reference',candidate.reference_loss,'reference-loss'],['Candidate',candidate.candidate_loss,'candidate-loss']]){
      const line=element('div',null,'loss-row');
      const canvas=element('canvas');canvas.width=320;canvas.height=14;
      canvas.setAttribute('aria-label',name+' loss '+value.toFixed(6));
      const ctx=canvas.getContext('2d');ctx.fillStyle='#303942';ctx.fillRect(0,0,320,14);
      ctx.fillStyle=color==='candidate-loss'?'#72c9a4':'#84aee0';ctx.fillRect(0,0,320*value/max,14);
      line.append(element('span',name),canvas,element('strong',value.toFixed(4)));candidateBox.append(line);
    }
    for(const [k,v] of [['Reference loss',candidate.reference_loss.toFixed(4)],['Candidate loss',candidate.candidate_loss.toFixed(4)],['Groups improved',candidate.wins+' / '+candidate.groups],['Review',candidate.recommended_for_live_trial?'Eligible for a manual live trial':'Keep the reference policy']]){
      const d=element('div',null,'resource-row');d.append(element('span',k),element('strong',v));candidateBox.append(d);
    }
  }
  const resources=$('resources');resources.replaceChildren();
  for(const [k,v] of [['Disk free',bytes(r.disk_free)],['Disk capacity',bytes(r.disk_total)],['Host 1-minute load',fmt(r.host_load_1m)],['Host available RAM',bytes(r.host_memory_available)],['Host total RAM',bytes(r.host_memory_total)]]){
    const d=element('div',null,'resource-row');d.append(element('span',k),element('strong',v));resources.append(d);
  }
  const policy=$('policy');policy.replaceChildren();
  if(!o.policy?.groups?.length)policy.append(element('p',o.policy?'No policy diagnostic records in recent log.':'No diagnostic source configured or parser unavailable.'));
  else{
    for(const group of o.policy.groups.slice(-20)){
      const item=element('div',null,'policy-group');
      item.append(element('h3',group.id+' · '+group.map+' / '+group.mode+' · '+group.influence+'%'));
      item.append(element('p',fmt(group.minutes)+' minute reports · '+fmt(group.loads)+' load records'));
      if(group.last_load)item.append(element('p','Global: '+group.last_load.global+' · Mode: '+group.last_load.mode_rows+' · Map: '+group.last_load.map_rows));
      const wrap=element('div',null,'table-wrap'),table=element('table'),head=element('thead'),tr=element('tr');
      ['Action','Hits','Misses','Changed'].forEach(v=>tr.append(element('th',v)));head.append(tr);table.append(head);
      const body=element('tbody');
      for(const [k,v] of Object.entries(group.actions))row(body,[k,fmt(v.hits),fmt(v.misses),fmt(v.changed)]);
      table.append(body);wrap.append(table);item.append(wrap);policy.append(item);
    }
  }
  renderPerformance(o.performance||{});
  const events=$('event-body');events.replaceChildren();
  for(const [map,report] of Object.entries(o.behaviour_events||{}))
    for(const [kind,count] of Object.entries(report.counts))
      row(events,[map,fmt(report.windows),kind.replaceAll('_',' '),fmt(count)]);
  if(!events.children.length)row(events,['No summary records','—','—','—']);
  const t=$('source-table');t.replaceChildren();
  for(const c of cohorts){
    const s=o.cohorts?.[c];row(t,[labels[c],s?fmt(s.archives)+' / '+fmt(s.total_archives):'—',fmt(s?.samples),bytes(s?.indexed_bytes),s?.latest?timefmt(s.latest):'—',s?fmt(s.invalid)+' / '+fmt(s.excluded):'—']);
  }
}
function renderPerformance(performance){
  const names=Object.keys(performance),body=$('perf-body');body.replaceChildren();
  head($('perf-head'),['Diagnostic',...names]);
  const p=v=>v==null?'—':fmt(Math.round(v*100)/100);
  const astar=(s,k)=>s.astar?.reports?p(s.astar[k]):'—';
  const tactical=(s,k)=>s.tactical?.reports?p(s.tactical[k]):'—';
  for(const [name,value] of [
    ['Observed policy IDs',s=>s.policy_ids?.join(', ')||'Not reported'],
    ['Last log write',s=>s.modified?timefmt(s.modified):'—'],
    ['A* reports',s=>p(s.astar?.reports)],
    ['A* calls / report',s=>astar(s,'calls_per_report')],
    ['A* nodes / call',s=>astar(s,'nodes_per_call')],
    ['Peak nodes',s=>astar(s,'peak_nodes')],
    ['Empty paths',s=>astar(s,'empty')],
    ['Tactical reports',s=>p(s.tactical?.reports)],
    ['Tactical allowed',s=>tactical(s,'allowed')],
    ['Tactical dropped',s=>tactical(s,'dropped')],
    ['Stall markers',s=>p(s.stalls)],
    ['Script error markers',s=>p(s.script_error_markers)],
    ['Invalid BWPERF records',s=>p(s.rejected)]
  ]){
    if(names.length)row(body,[name,...names.map(n=>value(performance[n]))]);
  }
  $('perf-note').textContent=names.length?
    'Windows may contain different numbers of reports or multiple policy IDs. Do not interpret totals as a controlled performance comparison.':
    'No diagnostic log supplied yet. Use --log for the live server and optionally --performance-log NAME=PATH for a preserved log.';
}
document.querySelectorAll('.nav').forEach(b=>b.addEventListener('click',()=>{
  view=b.dataset.view;stop();
  document.querySelectorAll('.nav').forEach(n=>n.classList.toggle('active',n===b));
  document.querySelectorAll('.view').forEach(v=>v.hidden=v.id!==view);
  $('heading').textContent=b.textContent;
  document.querySelectorAll('.comparison-filter').forEach(el=>el.hidden=view!=='overview');
  if(view==='replay')loadClip();
}));
$('map-select').addEventListener('change',e=>choose(e.target.value,true));
$('model-select').addEventListener('change',e=>{
  model=e.target.value;
  if(reference===model)reference='baseline';
  renderOverview();renderMap();
});
$('reference-select').addEventListener('change',e=>{
  reference=e.target.value;renderOverview();renderMap();
});
$('refresh').addEventListener('click',()=>refresh(true));
$('heat').addEventListener('change',renderMap);$('opacity').addEventListener('input',renderMap);
$('history-select').addEventListener('change',renderHistory);
$('replay-player').addEventListener('change',drawReplay);$('replay-cohort').addEventListener('change',loadClip);$('play').addEventListener('click',play);
$('scrub').addEventListener('input',e=>{stop();clipTime=Number(e.target.value);drawReplay();});
refresh();
setInterval(()=>{if(!document.hidden)refresh();},15000);
document.addEventListener('visibilitychange',()=>{if(!document.hidden)refresh();});
