'use strict';
const $=id=>document.getElementById(id);
const val=id=>$(id).value.trim();
const num=id=>Number($(id).value);
const token=location.hash.slice(1)||sessionStorage.getItem('bw-session')||'';
if(location.hash){sessionStorage.setItem('bw-session',token);history.replaceState(null,'',location.pathname);}
let state={kind:'none',active:null}, pending=false, stopped=false, lastKey='', log=[], pickerTarget=null,pickerKind='directory',pickerData=null;
let current='overview';
const names={overview:'Dashboard',game:'Game settings',learning:'Training',analytics:'Analytics',servers:'Servers',setup:'Workspace',activity:'Activity'};
const scopes={always:['none','game','offline','remote'],connected:['game','offline','remote'],game:['game','remote'],local:['game','offline'],offline:['offline'],localgame:['game'],remote:['remote']};
function allowed(scope){return (scopes[scope]||[]).includes(state.kind);}
function nav(page){
    if(!names[page])return;
    current=page;
    document.querySelectorAll('.page').forEach(el=>el.hidden=el.id!==page);
    document.querySelectorAll('.nav[data-page]').forEach(el=>{const active=el.dataset.page===page;el.classList.toggle('active',active);if(active)el.setAttribute('aria-current','page');else el.removeAttribute('aria-current');});
    $('crumb').textContent=names[page];window.scrollTo(0,0);
    if(innerWidth<=700)document.body.classList.add('sidebar-hidden');
}
function notice(message,type=''){
    $('notice').textContent=message;$('notice').className='notice '+type;$('notice').hidden=!message;
}
function controls(){
    document.querySelectorAll('[data-action],[data-scope]').forEach(el=>el.disabled=stopped||pending||!!state.active||(el.dataset.scope&&!allowed(el.dataset.scope)));
    document.querySelectorAll('[data-requires]').forEach(el=>el.hidden=allowed(el.dataset.requires));
}
async function api(path,body){
    const options={headers:{Authorization:'Bearer '+token},cache:'no-store'};
    if(body!==undefined){options.method='POST';options.headers['Content-Type']='application/json';options.body=JSON.stringify(body);}
    const response=await fetch('/api/desktop/'+path,options);
    const data=await response.json();
    if(!response.ok)throw Error(data.error||'Request failed');
    return data;
}
function rows(id,values,empty,cols){
    const tbody=$(id);tbody.replaceChildren();
    if(!values.length){const td=tbody.insertRow().insertCell();td.colSpan=cols;td.textContent=empty;return;}
    for(const row of values){const tr=tbody.insertRow();for(const value of row){const td=tr.insertCell();if(value instanceof Node)td.append(value);else td.textContent=value??'—';}}
}
function rowButton(text,action,value,scope){
    const btn=document.createElement('button');btn.textContent=text;btn.dataset.action=action;btn.dataset.value=value;btn.dataset.scope=scope;return btn;
}
function render(){
    const connected=state.kind!=='none';
    $('status').classList.toggle('connected',connected);
    $('status').lastChild.textContent={none:'Not connected',game:'Local game',offline:'Learning workspace',remote:'Remote server'}[state.kind];
    $('welcome').hidden=connected;$('summary').hidden=!connected;
    if(!$('workspace').value)$('workspace').value=state.workspace||'';
    const s=state.overview?.status||{},h=state.overview?.history||{};
    $('runtime').textContent=state.kind==='offline'?'Not applicable':s.runtime_present?'Installed':'Not detected';
    $('policy').textContent=state.kind==='offline'?'Not applicable':s.observed_policy?.id||'Not observed';
    $('samples').textContent=(s.totals?.accepted||0).toLocaleString();
    $('target').textContent=state.target||'';
    const cohorts=[...new Set([...Object.keys(s.cohorts||{}),...Object.keys(h.legacy||{})])].sort();
    $('archives').textContent=cohorts.reduce((n,c)=>n+(s.cohorts?.[c]?.archives||0)+(h.legacy?.[c]||0),0).toLocaleString();
    rows('cohorts',cohorts.map(c=>[c,s.cohorts?.[c]?.archives||0,h.legacy?.[c]||0,((s.cohorts?.[c]?.bytes||0)/1048576).toFixed(2)+' MiB']),'No archives collected or imported.',4);
    rows('transactions',(h.transactions||[]).map(t=>[t.id,t.action,t.status,rowButton('Roll back','rollback',t.id,'game')]),'No changes recorded.',4);
    rows('jobs',(h.jobs||[]).map(j=>[j.name,j.state,j.stage,j.comparison?.candidate_loss?.toFixed(6),j.comparison?.recommended_for_live_trial===true?'Yes':j.comparison?.recommended_for_live_trial===false?'No':'—',j.state==='complete'?rowButton('Package','release',j.name,'local'):'—']),'No training jobs.',6);
    const select=$('learned-cohorts'), learned=cohorts.filter(c=>c.startsWith('learned-'));
    if(JSON.stringify([...select.options].map(o=>o.value))!==JSON.stringify(learned)){
        const selected=new Set([...select.selectedOptions].map(o=>o.value));select.replaceChildren();
        for(const name of learned){const option=new Option(name,name);option.selected=selected.has(name);select.add(option);}
    }
    $('analytics-link').hidden=!state.analytics;
    if(state.analytics)$('analytics-link').href=state.analytics;
    const cfg=state.schedule?.settings;
    $('schedule').textContent=cfg?(cfg.enabled?'Enabled · every '+cfg.hours+' hours · '+cfg.minimum+' new archives':'Disabled'):'Check status to view the current schedule.';
    rows('fleet-table',(state.servers||[]).map(e=>[e.name,e.available?'Available':'Unavailable',e.observed_policy?.id||'—',e.available?Object.values(e.cohorts||{}).reduce((n,c)=>n+(c.archives||0),0):'—']),'No servers loaded.',4);
    if(state.active){notice('Working: '+state.active.replaceAll('_',' ')+'…');}
    if(state.last){
        const key=JSON.stringify(state.last);
        if(key!==lastKey){lastKey=key;const text=state.last.ok?state.last.action.replaceAll('_',' ')+' completed':state.last.error;
            notice(text,state.last.ok?'ok':'error');
            log.unshift(new Date().toLocaleTimeString()+' · '+state.last.action+'\n'+JSON.stringify(state.last.ok?state.last.result:state.last.error,null,2));
            log=log.slice(0,30);$('activity-log').textContent=log.join('\n\n');
            if(state.last.ok&&['open','register','offline','remote'].includes(state.last.action))nav('overview');
        }
    }else if(state.active)lastKey='';
    controls();
}
let reading=false;
async function refresh(){
    if(stopped||reading)return;
    reading=true;
    try{state=await api('state');render();}
    catch(e){notice(e.message,'error');}
    finally{reading=false;}
}
function argsFor(action,value){
    const a={};
    if(['open','register','offline'].includes(action)){
        a.workspace=val('workspace');
        if(action==='register')a.game=val('game-path');
    }
    if(action==='remote'){a.port=num('remote-port');a.token=val('remote-token');$('remote-token').value='';}
    if(['install','deploy','configure','rollback'].includes(action)){
        if(!confirm('Confirm the game is stopped and this operation is authorised. Remote changes also need a host-local maintenance grant.'))return null;
        a.game_stopped=true;
        if(action==='install')a.package=val('runtime-zip');
        if(action==='deploy'){a.package=val('policy-zip');a.influence=num('influence');}
        if(action==='rollback')a.transaction=value;
        if(action==='configure'){
            a.preset=val('preset');a.telemetry=$('telemetry').checked;
            if(a.telemetry){if(!confirm('Confirm players have been informed and telemetry collection is authorised.'))return null;a.players_informed=true;}
        }
    }
    if(action==='import'){if(!confirm('Confirm these are frozen historical archives with correct provenance.'))return null;a.path=val('import-path');a.cohort=val('cohort');a.frozen=true;}
    if(action==='collect'){if(!confirm('Confirm no other collector reads the same live console.'))return null;a.exclusive_collector=true;}
    if(['train','schedule_configure'].includes(action)){
        if(!confirm('Confirm this is an offline training workspace. Models are never deployed automatically.'))return null;
        a.offline=true;a.reference=val('reference');a.dataset=val('dataset');
        if(action==='train')a.name=val('model-name');else{a.hours=num('hours');a.minimum=num('minimum');}
    }
    if(action==='release')a.name=value;
    if(action==='analytics_start'){a.maps=val('maps');a.port=num('analytics-port');a.cohorts=[...$('learned-cohorts').selectedOptions].map(o=>o.value);}
    if(action==='download'){if(!confirm('Save private human telemetry to the selected directory?'))return null;a.private_destination=true;a.path=val('download-path');}
    if(action==='fleet')a.path=val('fleet-path');
    if(['scheduler_install','scheduler_remove'].includes(action)&&!confirm('Change the current workspace scheduler? This will not deploy models.'))return null;
    return a;
}
async function run(action,value){
    if(pending||state.active||stopped)return;
    const args=argsFor(action,value);if(args===null)return;
    pending=true;controls();
    try{await api('action',{action,args});lastKey='';notice('Operation started…');await refresh();}
    catch(e){notice(e.message,'error');}
    finally{pending=false;controls();}
}
async function browse(path){
    $('picker-error').textContent='';
    try{
        pickerData=await api('browse',{kind:pickerKind,path});
        $('picker-path').value=pickerData.path;$('picker-up').disabled=!pickerData.parent;
        $('picker-select').disabled=pickerKind!=='directory'||pickerData.path==='@drives';
        const list=$('picker-list');list.replaceChildren();
        for(const entry of pickerData.entries){const b=document.createElement('button');b.textContent=(entry.directory?'▸  ':'·  ')+entry.name;
            b.addEventListener('click',()=>entry.directory?browse(entry.path):choose(entry.path));list.append(b);}
    }catch(e){$('picker-error').textContent=e.message;}
}
function choose(path){$(pickerTarget).value=path;$('picker').close();}
document.addEventListener('click',e=>{
    const b=e.target.closest('button');if(!b||b.disabled)return;
    if(b.dataset.page||b.dataset.nav)nav(b.dataset.page||b.dataset.nav);
    if(b.dataset.setup){nav('setup');$(b.dataset.setup==='register'?'register-card':'offline-card').scrollIntoView({block:'center'});}
    if(b.dataset.action)run(b.dataset.action,b.dataset.value);
    if(b.dataset.browse){pickerTarget=b.dataset.browse;pickerKind=b.dataset.kind;pickerData=null;$('picker-list').replaceChildren();$('picker').showModal();browse(val(pickerTarget)||null);}
});
$('picker-close').onclick=$('picker-cancel').onclick=()=>$('picker').close();
$('picker-go').onclick=()=>browse(val('picker-path'));
$('picker-up').onclick=()=>pickerData?.parent&&browse(pickerData.parent);
$('picker-select').onclick=()=>pickerData&&choose(pickerData.path);
$('picker-path').addEventListener('keydown',e=>{if(e.key==='Enter'){e.preventDefault();browse(val('picker-path'));}});
$('menu').onclick=()=>document.body.classList.toggle('sidebar-hidden');
$('exit').onclick=async()=>{
    if(!confirm('Stop the local manager?'))return;
    try{await api('stop',{});stopped=true;sessionStorage.removeItem('bw-session');notice('Manager stopped. You can close this browser tab.','ok');controls();}
    catch(e){notice(e.message,'error');}
};
if(innerWidth<=700)document.body.classList.add('sidebar-hidden');
nav('overview');controls();refresh();setInterval(refresh,1000);
