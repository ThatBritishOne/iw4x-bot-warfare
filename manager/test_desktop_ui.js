/* Node-only navigation and state rendering smoke test; no GUI dependencies. */
'use strict';
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict'),path=require('node:path');
class Element{
    constructor(tag){this.tag=tag;this.children=[];this.dataset={};this.hidden=false;this.value='';this.lastChild={textContent:''};this.classList={toggle(){},add(){},remove(){}};}
    append(...children){this.children.push(...children);}
    replaceChildren(...children){this.children=children;}
    insertRow(){const e=new Element('tr');this.append(e);return e;}
    insertCell(){const e=new Element('td');this.append(e);return e;}
    get options(){return this.children;}
    get selectedOptions(){return this.children.filter(c=>c.selected);}
    add(e){this.append(e);}
    addEventListener(){}
    setAttribute(k,v){this[k]=v;}
    removeAttribute(k){delete this[k];}
}
class Option extends Element{constructor(text,value){super('option');this.textContent=text;this.value=value;}}
const html=fs.readFileSync(path.join(__dirname,'static','desktop.html'),'utf8');
const all=[];
for(const match of html.matchAll(/<([a-z]+)(\s[^<>]*?)?>/g)){
    const el=new Element(match[1]), attrs=match[2]||'';
    for(const attr of attrs.matchAll(/([\w-]+)="([^"]*)"/g)){if(attr[1].startsWith('data-'))el.dataset[attr[1].slice(5)]=attr[2];else el[attr[1]]=attr[2];}
    all.push(el);
}
const document={body:new Element('body'),getElementById:id=>all.find(e=>e.id===id),createElement:tag=>new Element(tag),addEventListener(){},
    querySelectorAll:selector=>selector==='.page'?all.filter(e=>e.class==='page'):selector==='.nav[data-page]'?all.filter(e=>e.dataset.page):
        selector==='[data-requires]'?all.filter(e=>e.dataset.requires):all.filter(e=>e.dataset.action||e.dataset.scope)};
const $=document.getElementById;
let sample={kind:'none',workspace:'C:/private/bw',active:null};
const context=vm.createContext({document,Node:Element,Option,location:{hash:'#test',pathname:'/'},sessionStorage:{getItem(){},setItem(){}},history:{replaceState(){}},innerWidth:1280,window:{scrollTo(){}},setInterval(){},console,
 fetch:async()=>({ok:true,json:async()=>sample})});
vm.runInContext(fs.readFileSync(path.join(__dirname,'static','desktop.js'),'utf8'),context);
(async()=>{
    await new Promise(resolve=>setImmediate(resolve));
    assert.equal($('welcome').hidden,false);
    assert.equal($('summary').hidden,true);
    for(const page of ['overview','game','learning','analytics','servers','setup','activity']){
        vm.runInContext('nav('+JSON.stringify(page)+')',context);
        assert.equal($(page).hidden,false);
        assert.equal(document.querySelectorAll('.page').filter(e=>!e.hidden).length,1);
    }
    sample={kind:'offline',workspace:'C:/private/bw',active:null,overview:{status:{totals:{accepted:123},cohorts:{'learned-v4':{archives:2,bytes:1024}}},history:{legacy:{human:3},jobs:[],transactions:[]}}};
    await vm.runInContext('refresh()',context);
    assert.equal($('summary').hidden,false);
    assert.equal($('samples').textContent,'123');
    assert.equal($('archives').textContent,'5');
    assert.equal($('learned-cohorts').options[0].value,'learned-v4');
    assert.equal(all.find(e=>e.dataset.action==='configure').disabled,true);
    assert.equal(all.find(e=>e.dataset.action==='train').disabled,false);
    console.log('Manager navigation and state smoke test passed.');
})().catch(error=>{console.error(error);process.exitCode=1;});
