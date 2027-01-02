/* node tests/QA_rarita.cjs  — no real browser, network, storage, clock or random state */
'use strict';
const {readFileSync} = require('node:fs');
const assert = require('node:assert/strict');
const src = readFileSync(require('node:path').join(__dirname, '../dist/corti.js'),'utf8');
const run = new Function('window','document','localStorage','Date','Math','Image','IntersectionObserver',
  'matchMedia','innerHeight','innerWidth','setInterval','clearInterval','setTimeout','clearTimeout','sessionStorage',src);
const LAST='dubbio:ultima-visita', QUIET='dubbio:riposo', PEN='dubbio:matita';
const D=86_400_000,H=D/24,NOW=Date.UTC(2026,11,31,8), WIN=.09,PAW=.105,TICKET='dubbio:matita-in-attesa';
function known(){return new Map([[LAST,String(NOW-D)]])}
function visit({chance=WIN,rest=.5,now=NOW,data=known(),reduce=false,hidden=false,blocked=false,
                standalone=false,count=3,margini=0,width=390,session=new Map(),story='natale',sessionOff=false,link=true}={}){
  const doc=new EventTarget(),win=new EventTarget(),motion=new EventTarget();motion.matches=reduce;
  const poses=[], marks=[], obs=new Set(),jobs=new Set(),randoms=[];
  const node=(top,id)=> {
    const classes=new Set();
    const el={id,top,dataset:{graffio:'Testo '+id},src:'gatto.svg',hidden:false,isConnected:true,
      getBoundingClientRect(){return {top:this.top,bottom:this.top+40,left:18,right:270,width:252,height:40}},
      classList:{contains:c=>classes.has(c),add(c){if(c==='annotato')marks.push([id,now]);classes.add(c)},remove(c){classes.delete(c)}},
      getAttribute(k){return this[k]??null},setAttribute(k,v){this[k]=v},removeAttribute(k){delete this[k]},
      querySelector(){return this},closest(){return this}
    };el.note={textContent:'',getBoundingClientRect(){return {top:el.top+40,bottom:el.top+66}}};
    el.parentElement={querySelector:sel=>sel==='.postilla'?el.note:null};return el;
  };
  const targets=Array.from({length:count},(_,i)=>node(1200,'riga-'+i));
  const cat=node(1300,'cat'),logo=node(8,'logo'),viewer=Object.assign(new EventTarget(),{open:false});
  const door=Object.assign(node(5000,'secondo'),{href:'secondo-dubbio.html',textContent:'Secondo Dubbio'});
  const els={'#viewer':viewer,'.farewell img':standalone?null:cat,'header .logo img':logo,
    '#elio .speaker a':link&&!standalone?door:null};
  doc.body={dataset:{story,margini}};doc.documentElement={clientWidth:width};doc.hidden=hidden;
  doc.querySelector=sel=>els[sel]??null;
  doc.querySelectorAll=sel=>sel==='.prose [data-graffio]'?targets:[];
  function timer(cb,ms,loop=false){
    assert(Number.isFinite(ms)&&ms>=0);const j={cb,ms,next:now+ms,loop};jobs.add(j);return j;
  }
  const clear=j=>jobs.delete(j);
  function tick(ms){
    const end=now+ms;
    for(let i=0;;i++){
      assert(i<10000,'runaway timer');
      const task=[...jobs].sort((a,b)=>a.next-b.next)[0];if(!task||task.next>end) break;
      now=task.next;if(task.loop)task.next+=task.ms;else clear(task);task.cb();
    }
    now=end;
  }
  class IO{
    constructor(cb,options){this.cb=cb;this.targets=new Set();this.options=options}
    observe(el){this.targets.add(el);obs.add(this)}
    unobserve(el){this.targets.delete(el);if(!this.targets.size)this.disconnect()}
    disconnect(){this.targets.clear();obs.delete(this)}
  }
  function see(ratio=1){
    for(const el of targets)el.top=ratio===1?250:844-40*ratio;
    for(const ob of [...obs]){
      const entries=[...ob.targets].filter(t=>targets.includes(t)).map(target=>({
        target,intersectionRatio:ratio,isIntersecting:ratio>0,boundingClientRect:target.getBoundingClientRect()
      }));
      if(entries.length)ob.cb(entries,ob);
    }
  }
  const storage={getItem(k){if(blocked)throw Error('disabled');return data.get(k)??null},
    setItem(k,v){if(blocked)throw Error('disabled');data.set(k,String(v))}};
  class Image{
    set src(n){poses.push(n);this._src=n;this.onload?.()}get src(){return this._src}
    complete=true;naturalWidth=72;
  }
  const math=Object.create(Math);
  math.random=()=>{const v=randoms.length?rest:chance;randoms.push(v);return v};
  const sessionStorage={
    getItem(k){if(sessionOff)throw Error('disabled');return session.get(k)??null},
    setItem(k,v){if(sessionOff)throw Error('disabled');session.set(k,String(v))},
    removeItem(k){if(sessionOff)throw Error('disabled');session.delete(k)}
  };
  run(win,doc,storage,{now:()=>now},math,Image,IO,()=>motion,844,width,(f,t)=>timer(f,t,true),clear,timer,clear,sessionStorage);
  return {obs,jobs,data,poses,marks,randoms,viewer,targets,see,tick,session,cat,door,get now(){return now},
    get paw(){return door.classList.contains('impronta')},
    scroll(){doc.dispatchEvent(new Event('scroll'))},
    seeCat(){
      cat.top=700;
      for(const ob of [...obs]) if(ob.targets.has(cat))ob.cb([{target:cat,intersectionRatio:1}]);
    },
    storageOff(){blocked=true},hide(h=true){doc.hidden=h;doc.dispatchEvent(new Event('visibilitychange'))},
    reduce(){motion.matches=true;motion.dispatchEvent(new Event('change'))},
    close(){win.dispatchEvent(new Event('pagehide'))},
    restore(){win.dispatchEvent(Object.assign(new Event('pageshow'),{persisted:true}))}
  };
}
function none(v,label){
  assert.equal(v.marks.length,0,label);assert.equal(v.poses.length,0,label);assert(!v.paw,label);
}
function show(v){
  v.see(1);none(v,'no instant marks');v.tick(20_000);return v;
}
for(const opts of [{data:new Map()},{hidden:true},{blocked:true},{reduce:true},{standalone:true},{count:0},
                   {data:new Map([[LAST,NOW-1]])},{data:new Map([[LAST,NOW-1799999]])},
                   {data:new Map([[LAST,NOW-D],[PEN,NOW+D]])},{data:new Map([[LAST,NOW-D],[QUIET,NOW+D]])}]){
  const v=show(visit(opts));none(v,'ineligible visit');assert(!v.obs.size&&!v.jobs.size);
}
console.log('OK: first visit, disabled storage, hidden tab, reduced motion, absent targets, recent visit and cooldowns');
const hits=new Set();
for(const rest of [0,.1,.4,.5,.65,.9,.999999]){
  const v=visit({rest});v.tick(1000);none(v);
  v.see(.50);v.tick(20000);none(v,'partially visible');
  show(v);assert.equal(v.marks.length,1);assert(!v.poses.length);
  const [id,t]=v.marks[0];hits.add(id);
  assert.equal(v.targets.filter(t=>t.note.textContent).length,1);
  const selected=v.targets.find(t=>t.id===id);
  assert.equal(selected.note.textContent, selected.dataset.graffio);
  assert(!v.session.has(TICKET),'stale ticket after mark');
  const pen=Number(v.data.get(PEN)), shared=Number(v.data.get(QUIET));
  assert(pen>=t+21*D&&pen<=t+45*D,'pen cooldown');
  assert(shared>=t+3*D&&shared<=t+7*D,'shared cooldown');
  assert(!v.obs.size,'observer left after mark');
  v.see(0);v.see(1);v.tick(20_000);assert.equal(v.marks.length,1);
  v.close();v.restore();v.see(1);v.tick(20_000);assert.equal(v.marks.length,1);
  const copy=opts=>visit({data:new Map(v.data),...opts});
  none(show(copy({now:shared-1,chance:.01})));
  assert.deepEqual(copy({now:shared+1,chance:.01}).poses,['occhiolino.svg']);
  none(show(copy({now:pen-1})));assert.equal(show(copy({now:pen+1})).marks.length,1);
}
assert.equal(hits.size,3,'all targets reachable');
console.log('OK: every target reachable, at most one visible mark, 21–45 days for the pen independently of 3–7 days for other gestures');
for(const what of ['hidden','reduce','dialog','exit','scrolled','another gesture','another mark','storage disabled']){
  const v=visit();v.see();v.tick(50);none(v);
  if(what==='hidden')v.hide();
  if(what==='reduce')v.reduce();
  if(what==='dialog')v.viewer.open=true;
  if(what==='exit')v.close();
  if(what==='scrolled')v.see(0);
  if(what==='another gesture')v.data.set(QUIET,v.now+3*D);
  if(what==='another mark')v.data.set(PEN,v.now+21*D);
  if(what==='storage disabled')v.storageOff();
  v.tick(20_000);none(v,what);
  if(what!=='another mark')assert(!v.data.has(PEN),what+' consumed pen');
}
console.log('OK: no hidden, off-screen or obscured marks; second-tab and post-selection storage failures handled');
const d=known();visit({chance:.6,data:d});
for(let i=1;i<=100;i++){
  const v=show(visit({data:d,now:NOW+i*22000}));none(v);assert.equal(v.randoms.length,0);
}
assert.equal(show(visit({data:d,now:NOW+100*22000+H/2})).marks.length,1);
console.log('OK: 100 fast navigations do not roll again; a new visit is eligible after 30 minutes');
{
  const story='verifica-eta';
  const home=visit({story,rest:.85,count:0,margini:3}), {data,session}=home;
  const ticket=JSON.parse(session.get(TICKET));
  assert.deepEqual(ticket,{story,index:2,expires:NOW+H/2});
  home.see(1);home.tick(500);home.close();home.tick(10_000);
  none(home,'no mark after leaving the home page');
  const follow=(now,opts={})=>visit({story,data,session,now,chance:.01,rest:.1,...opts});
  const wrong=show(follow(NOW+2000,{story:'natale'}));none(wrong);
  assert.equal(wrong.randoms.length,0);assert.deepEqual(JSON.parse(session.get(TICKET)),ticket);
  const reader=follow(NOW+30000);
  assert.equal(reader.randoms.length,0,'must not draw a new annotation on navigation');
  for(let i=0;i<5;i++){
    reader.see();reader.tick(500);reader.see(0);reader.tick(3000);
    none(reader,'just scrolled past, no writing');
  }
  reader.see();reader.tick(1599);none(reader);
  reader.tick(1);assert.equal(reader.marks.length,1);
  assert.equal(reader.marks[0][0],'riga-2');
  assert(!session.has(TICKET));
  none(show(follow(reader.now+500)), 'reload after mark');
}
{
  const home=visit(),{data,session}=home;
  const expired=JSON.parse(session.get(TICKET)).expires;
  home.close();
  const late=visit({session,data,now:expired-500});
  late.see();late.tick(3000);none(late,'ticket expired while waiting');
  none(show(visit({session,data,now:expired+4000})), 'expired ticket');
  session.set(TICKET,'bad json');
  none(show(visit({session,data,now:expired+35000})), 'corrupt storage');
  const blockedSession=show(visit({sessionOff:true}));assert.equal(blockedSession.marks.length,1);
  const fresh=visit({session,data,now:expired+2*H,chance:.8});
  none(show(fresh));assert(!session.has(TICKET));
}
{
  // Duplicate tabs can inherit the same sessionStorage ticket.
  const home=visit(),{data,session}=home;home.close();
  const one=visit({session,data,now:NOW+1000}),two=visit({session:new Map(session),data,now:NOW+1000});
  one.see();two.see();one.tick(2500);two.tick(2500);
  assert.equal(one.marks.length+two.marks.length,1);
}
console.log('OK: home → story, no re-roll, correct text, rapid scroll, expiration, broken session, duplicate tabs');
{
  const v=visit();
  assert.equal(v.targets.filter(t=>t.classList.contains('a-margine')).length,1);
  v.see(.90);v.tick(5000);none(v,'waiting at the edge');
  assert(v.obs.size===1 && v.session.has(TICKET));
  v.see(1);v.tick(5000);assert.equal(v.marks.length,1);
  const next=visit();next.see(1);next.viewer.open=true;next.tick(3400);
  next.viewer.open=false;next.viewer.dispatchEvent(new Event('close'));
  next.tick(3500);assert.equal(next.marks.length,1);
}
{
  const yawn='dubbio:sbadiglio-in-attesa';
  const v=visit({chance:.06,rest:.5});
  v.tick(62000);v.close();
  const {session,data}=v;
  assert.deepEqual(JSON.parse(session.get(yawn)),{target:180,seconds:62,expires:NOW+H/2});
  const follow=visit({session,data,now:v.now+600,story:'verifica-eta'});
  assert.equal(follow.randoms.length,0);assert.deepEqual(follow.poses,['sbadiglio.svg']);
  follow.tick(60000);follow.scroll();follow.tick(57000);assert.equal(follow.obs.size,0);
  follow.tick(1000);assert.equal(follow.obs.size,1);follow.close();
  const tail=visit({session,data,now:follow.now+500});
  assert.equal(tail.obs.size,1);tail.seeCat();tail.tick(1500);
  assert.equal(tail.cat.src,'sbadiglio.svg');assert(!session.has(yawn));
  tail.tick(2500);assert.equal(tail.cat.src,'gatto.svg');
  none(visit({session,data,now:tail.now+500}));
  const off=visit({chance:.06,sessionOff:true});off.close();
  const late=visit({chance:.06});late.tick(65000);late.close();
  none(visit({session:late.session,data:late.data,now:NOW+H/2+500}),'expired yawn');
}
console.log('OK: clipped note, dialog close, reading clock and single yawn across page changes');
function doorUnchanged(v) {
  assert.equal(v.door.href,'secondo-dubbio.html');
  assert.equal(v.door.textContent,'Secondo Dubbio');
  assert.equal(v.door.hidden,false);
}
for(const chance of [0,WIN,PAW])none(show(visit({data:new Map(),chance})),'return-only gesture');
assert.deepEqual(visit({data:new Map(),chance:.06}).poses,['sbadiglio.svg'],'first-visit yawn still possible');
for(const opts of [{data:new Map()},{hidden:true},{blocked:true},{reduce:true},{standalone:true},{link:false},
                   {data:new Map([[LAST,NOW-1]])},{data:new Map([[LAST,NOW-D],[QUIET,NOW+D]])}]){
  const before=opts.data?.get(QUIET);
  const v=visit({chance:PAW,...opts});
  none(v,'ineligible paw');doorUnchanged(v);
  assert(!v.data.has(PEN));
  assert.equal(v.data.get(QUIET),before,'ineligible paw must not change rest period');
}
{
  const v=visit({chance:PAW,count:0,hidden:true});
  assert(!v.paw);v.hide(false);assert(v.paw,'appears even on stories without pen targets');
  const {data,session}=v, quiet=Number(data.get(QUIET));
  assert(quiet>=NOW+3*D&&quiet<=NOW+7*D);assert(!data.has(PEN));
  assert(v.session.size>0);doorUnchanged(v);
  v.tick(1500);v.close();
  const follow=(now,opts={})=>visit({chance:WIN,data,session,now,story:'verifica-eta',...opts});
  for(const t of [2000,45000,H/2-1]){
    const reader=follow(NOW+t);
    assert(reader.paw,'same visit, same hint');assert.equal(reader.randoms.length,0);
    assert.equal(Number(data.get(QUIET)),quiet,'rest period must not be extended');
    doorUnchanged(reader);reader.close();
  }
  const expired=follow(NOW+H/2);
  none(expired,'hint expires without a new draw');assert.equal(expired.randoms.length,0);
  none(follow(NOW+H),'no second gesture in the rest period');
  none(follow(quiet-1,{chance:PAW}),'shared cooldown');
  assert(follow(quiet+H,{chance:PAW}).paw);
}
{
  const v=visit({chance:PAW});
  assert(v.paw);v.close();v.restore();assert(v.paw,'restored hint');
  v.tick(H/2);assert(!v.paw,'no permanent hint in an open tab');doorUnchanged(v);
  const off=visit({chance:PAW,sessionOff:true});doorUnchanged(off);
  off.tick(H/2);none(off,'no permanent hint if the session store is blocked');
  const original=visit({chance:PAW});
  const {data,session}=original;original.close();
  none(visit({data,chance:PAW,now:NOW+1000}),'independent tab');
  for(const key of session.keys())session.set(key,'invalid');
  none(visit({data,session,chance:PAW,now:NOW+3000}),'broken session');
}
console.log('OK: secret link unchanged, paw survives navigation without reroll, expires and respects cooldowns');
function eventAt(chance) {
  const v=visit({chance});
  v.see(); v.tick(20000);
  doorUnchanged(v);
  assert(v.marks.length+v.poses.length+Number(v.paw)<=1);
  return v.poses[0]||(v.marks.length?'pen':v.paw?'paw':'none');
}
for(const [chance,tag] of [[0,'occhiolino.svg'],[.04,'sbadiglio.svg'],[.08,'pen'],[.10,'paw'],[.11,'none']])
  assert.equal(eventAt(chance),tag);
const n={};
for(let i=0;i<10000;i++){
  const tag=eventAt((i+.5)/10000);
  n[tag]=(n[tag]||0)+1;
}
assert.deepEqual(n,{'occhiolino.svg':400,'sbadiglio.svg':400,pen:200,paw:100,none:8900});
console.log('OK: 10,000 uniformly spaced inputs on eligible return with all target lines visible',n);
