'use strict';
let token='', busy=false, timer;
const byId=id=>document.getElementById(id);
function rows(id, values, cols){
    const body=byId(id); body.replaceChildren();
    if(!values.length){const tr=body.insertRow(); const td=tr.insertCell();td.colSpan=cols;td.textContent='No records';return;}
    for(const row of values){const tr=body.insertRow();for(const v of row)tr.insertCell().textContent=v??'—';}
}
function metric(label,value){
    const box=document.createElement('div');box.className='metric';
    const name=document.createElement('small');name.textContent=label;
    const val=document.createElement('strong');val.textContent=value??'—';box.append(name,val);return box;
}
async function get(path){
    const r=await fetch(path,{headers:{Authorization:'Bearer '+token},cache:'no-store'});
    if(!r.ok)throw Error(r.status===401?'Invalid access token':'Unable to retrieve status');
    return r.json();
}
async function refresh(){
    if(busy)return;busy=true;
    try{
        const [s,h]=await Promise.all([get('/api/v1/status'),get('/api/v1/history')]);
        byId('metrics').replaceChildren(metric('Runtime files',s.runtime_present?'Present':'Not detected'),metric('Observed policy',s.observed_policy?.id),metric('Accepted samples',s.totals.accepted??0),metric('Log age',s.log_age_seconds==null?'—':s.log_age_seconds+' s'));
        const names=[...new Set([...Object.keys(s.cohorts),...Object.keys(h.legacy)])].sort();
        rows('cohorts',names.map(n=>[n,s.cohorts[n]?.archives??0,h.legacy[n]??0,((s.cohorts[n]?.bytes??0)/1048576).toFixed(2)+' MiB']),4);
        rows('jobs',h.jobs.map(j=>[j.name,j.state,j.stage,j.comparison.candidate_loss?.toFixed(6),j.comparison.recommended_for_live_trial==null?'—':j.comparison.recommended_for_live_trial?'Yes':'No']),5);
        byId('releases').textContent=h.releases.join(', ')||'No release bundles';
        rows('transactions',h.transactions.map(t=>[t.id,t.action,t.status]),3);
        byId('content').hidden=false;byId('notice').textContent='Updated '+new Date().toLocaleTimeString();
    }catch(e){byId('notice').textContent=e.message;byId('content').hidden=true;}
    finally{busy=false;}
}
byId('login').addEventListener('submit',e=>{e.preventDefault();token=byId('token').value;byId('token').value='';clearInterval(timer);refresh();timer=setInterval(refresh,15000);});
