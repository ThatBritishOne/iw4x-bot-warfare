'use strict';
const $ = id => document.getElementById(id);
const cohorts = ['human','baseline','learned'];
const labels = {human:'Human',baseline:'Before',learned:'After'};
const number = new Intl.NumberFormat('en-GB');
const fmt = v => v == null ? '—' : number.format(v);
const pct = v => v == null ? '—' : v.toFixed(1)+'%';
const timefmt = v => new Date(v*1000).toLocaleString();
const bytes = v => v == null ? '—' : v >= 1073741824 ? (v/1073741824).toFixed(1)+' GiB' : (v/1048576).toFixed(1)+' MiB';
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
  for(const c of cohorts){
    const s=sources[c];
    $(c+'-count').textContent=s?fmt(s.samples):'—';
    $(c+'-archives').textContent=s?fmt(s.archives)+' archives indexed':'Waiting for archive index';
  }
  const learned=records.filter(r=>r.samples.learned>0).length;
  const baselineKeys=records.filter(r=>r.samples.baseline>0);
  const covered=baselineKeys.filter(r=>r.samples.learned>0).length;
  $('map-count').textContent=covered+' / '+baselineKeys.length;
  $('coverage-count').textContent=learned+' / '+records.length;
  const sel=$('map-select');
  const current=selection;
  sel.replaceChildren();
  const list=$('map-list');list.replaceChildren();
  records.forEach(r=>{
    const key=keyOf(r);
    const option=element('option',r.map+' / '+r.mode);option.value=key;sel.append(option);
    const btn=element('button',null,'map-item');
    btn.append(element('span',r.map+' · '+r.mode),element('small',r.samples.learned?fmt(r.samples.learned):'—',r.samples.learned?'available':''));
    btn.title=r.map+' / '+r.mode+' — '+fmt(r.samples.learned)+' learned samples';
    btn.dataset.key=key;
    btn.addEventListener('click',()=>choose(key,true));
    list.append(btn);
  });
  if(!records.length){
    const option=element('option','Waiting for telemetry…');option.value='';sel.append(option);
    selection=''; data=null; image=null; renderMap();loadClip();
  }else{
    selection=records.some(r=>keyOf(r)===current)?current:keyOf(records.find(r=>r.samples.learned>0)||records[0]);
  }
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
  renderDiagnostics();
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
  selection=key;syncSelection();stop();await updateMap(resetClip);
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
  for(const c of cohorts){
    const v=d?.cohorts[c],canvas=$(c+'-map'),{ctx,matrix}=scene(canvas,d,image);
    const cells=v?.cells||[],total=cells.reduce((s,r)=>s+r[2],0);
    if($('heat').checked&&total&&peak){
      const [a,b,k,e,f,g]=matrix;ctx.setTransform(a,e,b,f,k,g);
      ctx.fillStyle='#ffc04e';
      for(const [x,y,ms] of cells){ctx.globalAlpha=Math.sqrt(ms/total/peak)*Number($('opacity').value)/100;ctx.fillRect(x*128,y*128,128,128);}
      ctx.globalAlpha=1;ctx.resetTransform();
    }
    ctx.restore();
    $(c+'-map-samples').textContent=v?fmt(v.samples)+' samples':'—';
    $(c+'-map-foot').textContent=v?(fmt(v.seconds)+' observed s · '+fmt(v.matches)+' match groups'):c==='learned'?'Waiting for learned telemetry on this map':'No recorded data';
  }
  const body=$('behaviour');body.replaceChildren();
  for(const [name,key,format] of [['Samples','samples',fmt],['Valid transitions','transitions',fmt],['Observed seconds','seconds',fmt],['Match groups','matches',fmt],['Stationary time','stationary',pct],['Mean speed (units/s)','speed',fmt],['Crouch time','crouch',pct],['Prone time','prone',pct],['ADS ≥ 50%','ads',pct],['Recent firing','firing',pct]]){
    row(body,[name,...cohorts.map(c=>format(d?.cohorts[c]?.[key]))]);
  }
  const scores=$('similarity');scores.replaceChildren();
  for(const [name,k] of [['Occupancy','coverage'],['Speed','speed'],['Stance','stance'],['Stationary','stationary'],['ADS','ads'],['Recent firing','firing']]){
    const a=d?.scores.baseline[k],b=d?.scores.learned[k],delta=a==null||b==null?null:b-a;
    row(scores,[name,a==null?'—':a.toFixed(1),b==null?'—':b.toFixed(1),delta==null?'—':(delta>0?'+':'')+delta.toFixed(1)],[null,null,null,delta>0?'positive':delta<0?'negative':null]);
  }
}
function clock(ms){const sec=Math.max(0,Math.floor(ms/1000));return Math.floor(sec/60)+':'+String(sec%60).padStart(2,'0');}
function stop(){playing=false;cancelAnimationFrame(frame);$('play').textContent='Play';}
function loadClip(){
  stop();const c=$('replay-cohort').value;
  const rows=data?.cohorts[c]?.replay||[];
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
function renderDiagnostics(){
  const o=overview||{},model=o.model,r=o.resources||{};
  const c=$('loss-chart'),ctx=c.getContext('2d');ctx.clearRect(0,0,c.width,c.height);
  $('model-info').textContent=model?model.label+' · Validation '+(model.validation_loss?.toFixed(4)??'—')+' · Test '+(model.test_loss?.toFixed(4)??'—'):'Provide --model-dir with metrics.json to display training history.';
  if(model){
    const vals=model.history,lo=Math.min(...vals),hi=Math.max(...vals),span=hi-lo||1;
    const x=i=>42+i*(c.width-60)/Math.max(1,vals.length-1),y=v=>20+(hi-v)*(c.height-54)/span;
    ctx.strokeStyle='#364553';ctx.fillStyle='#a9b6c3';ctx.font='12px system-ui';
    for(let j=0;j<=4;j++){const v=lo+span*j/4,yy=y(v);ctx.beginPath();ctx.moveTo(42,yy);ctx.lineTo(c.width-18,yy);ctx.stroke();ctx.fillText(v.toFixed(3),4,yy+3);}
    ctx.strokeStyle='#84aee0';ctx.lineWidth=2;ctx.beginPath();vals.forEach((v,i)=>i?ctx.lineTo(x(i),y(v)):ctx.moveTo(x(i),y(v)));ctx.stroke();
    ctx.fillStyle='#a9b6c3';ctx.fillText('Epoch 1',42,c.height-10);ctx.fillText('Epoch '+vals.length,c.width-85,c.height-10);
  }
  const candidateBox=$('candidate'), candidate=o.candidate;
  candidateBox.replaceChildren();
  if(!candidate)candidateBox.append(element('p','Provide --candidate-dir with comparison.json to see the offline comparison.'));
  else{
    candidateBox.append(element('h3',candidate.label));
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
  const t=$('source-table');t.replaceChildren();
  for(const c of cohorts){
    const s=o.cohorts?.[c];row(t,[labels[c],s?fmt(s.archives)+' / '+fmt(s.total_archives):'—',bytes(s?.indexed_bytes),s?.latest?timefmt(s.latest):'—',s?fmt(s.invalid)+' / '+fmt(s.excluded):'—']);
  }
}
document.querySelectorAll('.nav').forEach(b=>b.addEventListener('click',()=>{
  view=b.dataset.view;stop();
  document.querySelectorAll('.nav').forEach(n=>n.classList.toggle('active',n===b));
  document.querySelectorAll('.view').forEach(v=>v.hidden=v.id!==view);
  $('heading').textContent=b.textContent;
  if(view==='replay')loadClip();
}));
$('map-select').addEventListener('change',e=>choose(e.target.value,true));
$('refresh').addEventListener('click',()=>refresh(true));
$('heat').addEventListener('change',renderMap);$('opacity').addEventListener('input',renderMap);
$('replay-cohort').addEventListener('change',loadClip);$('play').addEventListener('click',play);
$('scrub').addEventListener('input',e=>{stop();clipTime=Number(e.target.value);drawReplay();});
refresh();
setInterval(()=>{if(!document.hidden)refresh();},15000);
document.addEventListener('visibilitychange',()=>{if(!document.hidden)refresh();});
