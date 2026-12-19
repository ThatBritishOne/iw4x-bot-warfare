/* Optional Node-only UI logic smoke test. The dashboard runtime needs no Node. */
'use strict';
const fs = require('node:fs');
const vm = require('node:vm');
const assert = require('node:assert/strict');
const path = require('node:path');

class Element {
  constructor(tag) {
    this.tagName = tag; this.children = []; this.dataset = {}; this.handlers = {};
    this.textContent = ''; this.value = ''; this.className = '';
    this.id = ''; this.hidden = false; this.disabled = false; this.checked = true;
    this.width = 640; this.height = 440;
    this.classList = {add: c=>{this.className+=' '+c;},toggle:()=>{}};
  }
  append(...children){this.children.push(...children);}
  replaceChildren(...children){this.children=[...children];}
  addEventListener(event, fn){this.handlers[event]=fn;}
  setAttribute(key,value){this[key]=value;}
  getContext(){return new Proxy({}, {get:(target,key)=>target[key]||(()=>{})});}
}
const html=fs.readFileSync(path.join(__dirname,'static','index.html'),'utf8');
const roots=[...html.matchAll(/<([a-z]+)[^>]*?\bid="([^"]+)"/g)].map(m=>{
  const el=new Element(m[1]);el.id=m[2];return el;
});
const controls=['overview','replay','diagnostics'].map(id=>{
  const el=new Element('button');el.dataset.view=id;el.className='nav';el.textContent=id;return el;
});
roots.push(...controls);
function elements(){
  const all=[],visit=e=>{all.push(e);e.children.forEach(visit);};
  roots.forEach(visit);return all;
}
const document={
  hidden:false,createElement:tag=>new Element(tag),
  getElementById:id=>elements().find(e=>e.id===id)||null,
  querySelectorAll:selector=>selector==='.nav'?controls:selector==='.view'?roots.filter(e=>['overview','replay','diagnostics'].includes(e.id)):
    selector==='.comparison-filter'?[]:elements().filter(e=>e.className.split(' ').includes(selector.slice(1))),
  addEventListener:()=>{}
};
const $=id=>document.getElementById(id);
$('opacity').value='85';$('speed').value='1';
const score=coverage=>({coverage,speed:coverage,stance:coverage,stationary:coverage,ads:coverage,firing:coverage});
const overview={
  ready:true,updated:123,interval:60,
  cohort_labels:{human:'Human',baseline:'Baseline',learned:'V2',V3:'V3'},
  learned_cohorts:['learned','V3'],cohorts:{},maps:[],
  live_policy:{id:'v3-test',influence:10,map:'mp_test',mode:'war'},performance:{},
  model_histories:[{label:'v2',history:[.3,.2],selection:'Validation loss',validation_loss:.2}],
};
const obs={samples:3,transitions:2,seconds:2,matches:1,cells:[[0,0,1000]],replay:[[0,1,0,0,0,'stand',1,0],[1000,1,10,0,0,'stand',1,0]]};
const map={map:'mp_test',mode:'war',asset:null,cohorts:{human:obs,baseline:obs,learned:obs,V3:null},scores:{baseline:score(60),learned:score(70),V3:score(null)}};
for(const key of Object.keys(map.cohorts))overview.cohorts[key]={samples:map.cohorts[key]?.samples||0,archives:1,total_archives:1,present:true};
overview.maps=[{map:'mp_test',mode:'war',samples:{human:3,baseline:3,learned:3,V3:0},scores:map.scores}];
const logs=[];
const context=vm.createContext({
  document,console,Intl,URLSearchParams,AbortSignal,performance,Image:class {},
  fetch:async url=>({ok:true,json:async()=>url.startsWith('/api/overview')?overview:map}),
  requestAnimationFrame:()=>0,cancelAnimationFrame:()=>{},setInterval:()=>{}
});
vm.runInContext(fs.readFileSync(path.join(__dirname,'static','app.js'),'utf8'),context);
function content(el){return [el.textContent,...el.children.map(content)].join(' ');}
async function run(){
  await new Promise(resolve=>setImmediate(resolve));
  assert.equal($('model-select').value,'V3');
  assert.equal($('reference-select').value,'learned');
  assert.equal($('map-grid').children.length,4);
  assert.match(content($('map-grid')),/Waiting for V3 telemetry/);
  assert.match($('progress-summary').textContent,/No paired map scores/);
  assert.equal($('similarity').children[0].children.at(-1).textContent,'—');
  assert.match($('live-policy').textContent,/v3-test/);
  // Newly arrived V3 samples must remain distinct from V2 after refresh.
  map.cohorts.V3={...obs,samples:9};
  map.scores.V3=score(75);overview.maps[0].samples.V3=9;overview.cohorts.V3.samples=9;
  overview.updated++;
  await vm.runInContext('refresh()',context);
  assert.match(content($('occupancy-V3-samples')),/9 samples/);
  assert.equal($('similarity').children[0].children.at(-1).textContent,'+5.00');
  assert.match($('progress-summary').textContent,/1 improved/);
  // Switching comparisons uses the data already received, not a different cohort root.
  $('reference-select').handlers.change({target:{value:'baseline'}});
  assert.equal($('map-grid').children.length,3);
  assert.equal($('similarity').children[0].children.at(-1).textContent,'+15.00');
  $('model-select').handlers.change({target:{value:'learned'}});
  assert.equal($('similarity').children[0].children.at(-1).textContent,'+10.00');
  controls[1].handlers.click();
  $('replay-cohort').value='V3';$('replay-cohort').handlers.change();
  assert.match($('replay-info').textContent,/V3/);
  controls[2].handlers.click();
  assert.match($('model-info').textContent,/Validation loss/);
  assert.notEqual($('status').textContent,'Connection lost');
  console.log('UI logic smoke test passed.');
}
run().catch(e=>{console.error(e);process.exitCode=1;});
