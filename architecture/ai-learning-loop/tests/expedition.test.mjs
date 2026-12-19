import test from 'node:test';
import assert from 'node:assert/strict';
import { loadShellWorldSpec } from '../flow/shell-binder.mjs';
import { fieldBrief, readInvitations, routeFor, availableSites, sideTripFor, openingFor } from '../course/expedition.mjs';
import { correctOutline, prepareTopic } from '../course/topic-material.mjs';
import { practiceFor, starterTutor, tutorReply } from '../../../world-design-app/lib/ai-course/tutor.js';
import { invitationFor } from '../../../world-design-app/lib/ai-course/invitations.js';
import { localVisit, travelUrl } from '../../../world-design-app/public/world-visits.js';
import { selectApproach } from '../course/lesson-planning.mjs';

const routes = [
  ['云为什么会变成雨？','explanation','explanation-cause',21,'气象员·云'],
  ['史料互证','evidence','evidence-sources',25,'馆长·简'],
  ['用英语问路','conversation','conversation-directions',28,'港口管理员·渡'],
  ['摆长与单摆周期','experiment','experiment-trend',10,'物理导师·砺'],
  ['二分查找的边界','debugging','debugging-boundary',15,'工程导师·械'],
  ['火山岩石','explanation','explanation-cause',32,'地质学家·岩'],
  ['项目预算','project','project-budget',27,'店主·禾'],
];
test('“史料互相证明”走史料互证，数学证明和指定交付物仍各有路线',()=>{
  const pick=courseName=>selectApproach({courseName}).path.id;
  assert.equal(pick('怎样判断两份史料能不能互相证明？'),'evidence-sources');
  assert.equal(pick('两份证词能否互相印证？'),'evidence-sources');
  assert.equal(pick('初中数学勾股定理证明'),'reasoning-proof');
  assert.equal(pick('判断证词能否互相证明，再设计一张海报'),'creation-poster');
});

test('阿禾只介绍可以实际进入的路线，不附加答案和进度',()=>{
  const world=loadShellWorldSpec();
  const worldId=world.worldId='world.test-tour';
  const npcId='npc.anchor.history.curator', lessonId='lesson.generated';
  const stop={npcId,lessonId,teacher:'馆长·简',start:'展馆',question:'看见了什么？',facilityId:'facility.25.archive',answer:'隐藏答案'};
  world.extensions.teaching={lessons:[{lessonId,npcId}],studio:{itinerary:[stop]}};
  const entry=invitationFor({worldId,worldSpec:world});
  assert.equal(entry.teacher,stop.teacher);
  assert.deepEqual(entry.lessonIds,[lessonId]);
  assert.equal(entry.answer,undefined);
  assert.equal(invitationFor({worldId:'world.mismatch',worldSpec:world}),null);
  stop.npcId='unknown';
  assert.equal(invitationFor({worldId,worldSpec:world}),null);
  stop.npcId=npcId;
  world.extensions.shell.facilities.find(s=>s.facilityId===stop.facilityId).unlock.state='locked';
  assert.equal(invitationFor({worldId,worldSpec:world}),null);
});

test('回访只读取同一浏览器的当前世界进度，继续游戏不强制传送',()=>{
  const worldId='world.demo',entry={worldId,lessonIds:['a','b']};
  const lessons={a:{applicationDone:true,completed:false}};
  const record={worldId,saveId:'save-world.demo-guest',learning:{summary:{lessons}}};
  const storage={getItem:key=>key==='river-guest-v1'?'guest':key==='godot-save-world.demo'?JSON.stringify(record):null};
  assert.equal(localVisit(entry,storage),'待回访');
  lessons.a.completed=true;
  assert.equal(localVisit(entry,storage),'接着探索');
  lessons.b={completed:true};
  assert.equal(localVisit(entry,storage),'已回访');
  record.saveId='save-world.demo-other';
  assert.equal(localVisit(entry,storage),'');
  assert.equal(localVisit(entry,{getItem(){throw new Error('no storage');}}),'');
  assert.equal(travelUrl(worldId),'/play/index.html?world=world.demo');
  assert.equal(travelUrl(worldId,true),'/play/index.html?world=world.demo&meet=1');
  assert.equal(travelUrl('world.demo&meet=1'),'');
});

test('常驻导师使用自身场景、提问和资料，不能读其他世界的题目或任意文件',async()=>{
  const world=loadShellWorldSpec();
  for(const [id,teacher] of [['lesson.shell.chemistry-bonds','化学导师·溶'],['lesson.shell.world-modern-history','馆长·简']]){
    const context=await starterTutor(world,id);
    assert.equal(context.itinerary[0].teacher,teacher);
    assert.ok(context.facts.length>=3);
    assert.match(context.itinerary[0].question,/？/);
    assert.doesNotMatch(JSON.stringify(context),/"answer"|"correct"|"validator"/);
  }
  assert.equal(await starterTutor(world,'../other'),null);
  assert.equal(await starterTutor({worldId:'world.other'},'lesson.shell.chemistry-bonds'),null);
});

test('导师只知道可用操作，越出当前场景的器材指令回退到本地提示',async()=>{
  const lesson=await starterTutor(loadShellWorldSpec(),'lesson.shell.chemistry-bonds');
  assert.match(lesson.practice.action,/分组/);
  assert.deepEqual(practiceFor({stationBinding:{lessonActivityId:'slot'},activities:[
    {activityId:'slot',interaction:{validator:'choice',params:{prompt:'选一项',answer:1}}}
  ]}),{action:'在给定选项中作判断',prompt:'选一项'});
  const reply=await tutorReply(lesson,{mode:'ask',lessonId:lesson.itinerary[0].lessonId,question:'我可以试什么？'},async req=>{
    assert.match(req.user,/availablePractice/);
    return {data:{reply:'请拿两支电极，接上电池和小灯泡。'}};
  });
  assert.equal(reply,null);
});

test('学科校对不可用时仍保留原提纲，明确标记校对状态',async()=>{
  let calls=0;
  const r=await prepareTopic('史料能否互证',{useLlm:true,expedition:true,call:async()=>{
    if(++calls>1) throw Error('offline');
    return {data:{subject:'历史',concepts:[
      {title:'来源',explanation:'两份记录可能来自同一位观察者，需要核对作者和传播渠道。'},
      {title:'时间',explanation:'作品的创作日期和作品中描述的事件发生时间可能不同。'},
      {title:'范围',explanation:'证据只对直接涉及的特定对象有效，推广之前需要额外的调查。'},
    ]}};
  }});
  assert.equal(r.review.status,'unavailable');
  assert.match(r.text,/两份记录可能来自同一位观察者/);
});
test('探索任务根据问题和练法选择不同设施，候选人物不重复',()=>{
  for(const [courseName,kind,id,index,name] of routes) {
    const b=fieldBrief({courseName},kind,{id});
    assert.equal(b.start,index,courseName);
    assert.equal(b.options[0].mentor,name);
    assert.equal(new Set(b.options.map(o=>o.mentor)).size,b.options.length);
  }
});

test('向导返回陌生地点、重复编号、外链和答案时仅保留有效线索',()=>{
  const q={site:25,question:'两封信都出自一个人吗？',clue:'先看看两份材料的题签。'};
  const brief={options:[{site:25},{site:23}]};
  assert.deepEqual(readInvitations({encounters:[{...q,site:333},q,q,
    {...q,site:23,clue:'正确答案是第二项。'}, {...q,site:23,question:'https://invalid.test'}]},brief),[q]);
  assert.equal(readInvitations({encounters:'not an array'},brief),null);
});

test('封锁设施、断开的交互、未注册的角色均不可指派，源地图保持原样',()=>{
  const w=loadShellWorldSpec(), course={courseName:'史料互证'};
  const before=structuredClone(w);
  const studio={plan:{kind:'evidence',path:{id:'evidence-sources'}},encounters:[
    {site:33,question:'带我去未知地点看看？',clue:'前往地图未开放的地点。'}]};
  const route=routeFor(w,course,studio,3);
  assert.equal(route[0].index,25);
  assert.equal(new Set(route.map(s=>s.npc.npcId)).size,3);
  assert.ok(route.every(s=>!s.lead && s.index!==33));
  assert.equal(sideTripFor(w,course).index,25);
  assert.deepEqual(w,before);
  const f=w.extensions.shell.facilities.find(f=>f.index===25);
  f.unlock.state='locked';
  w.interactables=w.interactables.filter(i=>i.interactableId!==route[1].interactableId);
  w.npcs=w.npcs.filter(n=>n.npcId!==route[0].npc.npcId);
  assert.equal(sideTripFor(w,course),null);
  assert.ok(availableSites(w).every(s=>s.index!==25 && s.interactableId!==route[1].interactableId && s.npc.npcId!==route[0].npc.npcId));
  assert.ok(!routeFor(w,course,studio,2).some(s=>s.index===25));
});

test('规则模式能在相遇时提出具体问题，原生支线与主目标分离',()=>{
  const w=loadShellWorldSpec(), course={courseName:'单摆周期'};
  const site=sideTripFor(w,course);
  assert.equal(site.index,10);
  assert.equal(site.label,'校准钟摆');
  assert.equal(site.evidenceId,undefined);
  assert.equal(sideTripFor(w,{courseName:'现代诗歌赏析'}),null);
  const text=openingFor({}, {lab:{model:'pendulum-period'}},{title:'单摆'},true);
  assert.match(text,/加长.*？/);
  assert.doesNotMatch(text,/这一课|学习台/);
});

test('生成材料先校对，只能修订原文中确实存在的一处片段，不改变教师原稿',async()=>{
  const points=[
    ['档案','两份文献的字迹不同，来源必然互相独立。'],
    ['核对','要先找出写作者和写作时间，再核对转述关系。'],
    ['界限','只对材料能够支持的部分作判断，保留限定条件。'],
  ];
  const patch={index:0,before:'必然',after:'未必',reason:'不同抄本可能同源'};
  assert.deepEqual(correctOutline(points,[{...patch,before:'未出现的词'},{...patch,index:9},{...patch,after:'<script>'}]),points);
  let calls=0;
  const result=await prepareTopic('史料能否互相证明？',{useLlm:true,expedition:true,call:async()=>{
    if(calls++===0) return {data:{subject:'历史',concepts:points.map(([title,explanation])=>({title,explanation}))}};
    return {data:{corrections:[patch]}};
  }});
  assert.equal(result.review.corrected,1);
  assert.match(result.text,/未必互相独立/);
  assert.match(points[0][1],/必然/);
});

test('追问只带当前人物与最近线索，模型返回不能写进度',async()=>{
  const lesson={facts:[{id:'a',title:'抄本'},{id:'b',title:'日期'}],itinerary:[
    {lessonId:'a',teacher:'甲',knowledgePointIds:['a']},
    {lessonId:'b',teacher:'乙',knowledgePointIds:['b'],start:'展馆',location:'档案馆',mission:'核对年代'}]};
  const before=structuredClone(lesson);
  const response=await tutorReply(lesson,{mode:'ask',question:'看什么？',lessonId:'b',observation:'我比较了题签。'}, async req=>{
    assert.match(req.user,/"mentor":"乙"/);
    assert.match(req.user,/我比较了题签/);
    assert.ok(req.user.indexOf('"id":"b"')<req.user.indexOf('"id":"a"'));
    return {data:{reply:'请分别看一看两张题签的落款年份。',completed:true}};
  });
  assert.deepEqual(response,{reply:'请分别看一看两张题签的落款年份。'});
  assert.deepEqual(lesson,before);
});
