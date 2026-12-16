var SP='football',DB={},LIST=[],CUR=null,UPDATED='';
var SP_NAME={football:'축구 (5대리그·K리그·챔스·유로파·국제대회)',basketball:'농구 (NBA·KBL·WKBL·올림픽)',baseball:'야구 (KBO·MLB·올림픽)',volleyball:'배구 (V-리그 남녀·올림픽)'};

function msg(t,e){var m=document.getElementById('msg');m.style.display='block';m.className=e?'msg err':'msg';m.innerText=t;}
function el(t,c,x){var e=document.createElement(t);if(c)e.className=c;if(x!==undefined)e.innerText=x;return e;}

function getProtoStatus(rawDate){
  var start=new Date(rawDate).getTime(),now=Date.now();
  if(isNaN(start))return{code:'OPEN',short:'[구매가능]',label:'🟢 구매 가능 (일정 확인)',color:'#34d399'};
  var closeTime=start-(10*60*1000),openTime=start-(72*60*60*1000);
  if(now>=closeTime)return{code:'CLOSED',short:'[마감]',label:'🔴 발매 마감 (10분 전 종료)',color:'#fb7185'};
  if(now<openTime){var h=Math.ceil((openTime-now)/3600000);return{code:'WAIT',short:'[발매예정]',label:'⏳ 발매 예정 (오픈 '+h+'시간 전)',color:'#fbbf24'};}
  var dm=Math.floor((closeTime-now)/60000),hh=Math.floor(dm/60),mm=dm%60;
  return{code:'OPEN',short:'[구매가능]',label:'🟢 구매 가능 (마감 '+(hh>0?hh+'시간 ':'')+mm+'분 전)',color:'#34d399'};
}

function showEmpty(reason){
  CUR=null;document.getElementById('l-badge').innerText=SP_NAME[SP];document.getElementById('m-title').innerText='예정된 경기가 없습니다';
  document.getElementById('m-time').innerText=UPDATED||'기준 시각';document.getElementById('m-ven').innerText='-';
  document.getElementById('h-logo').innerText='-';document.getElementById('h-name').innerText='경기 없음';
  document.getElementById('a-logo').innerText='-';document.getElementById('a-name').innerText='경기 없음';
  document.getElementById('h-form').innerHTML='';document.getElementById('a-form').innerHTML='';
  document.getElementById('h2h-s').innerText='-';document.getElementById('h2h-g').innerHTML='';
  document.getElementById('h-inj').innerText='해당 사항 없음';document.getElementById('a-inj').innerText='해당 사항 없음';
  document.getElementById('h-pl').innerText='해당 사항 없음';document.getElementById('a-pl').innerText='해당 사항 없음';
  document.getElementById('st-box').innerHTML='<div style="font-size:12px;color:#94a3b8;text-align:center;padding:10px 0">표시할 전력 지표가 없습니다.</div>';
  var ul=document.getElementById('ai-ul');ul.innerHTML='';ul.appendChild(el('li','',reason));
  var s=document.getElementById('sel');s.innerHTML='';s.appendChild(el('option','','예정된 주요 리그 경기가 없습니다'));
}

function draw(d){
  CUR=d;var ps=getProtoStatus(d.rawDate);
  document.getElementById('l-badge').innerText=d.l;document.getElementById('m-title').innerText=d.t;document.getElementById('m-time').innerText=d.tm;
  var pill=document.querySelector('#m-time').nextElementSibling;
  if(pill){pill.innerText=ps.label;pill.style.color=ps.color;pill.style.fontWeight='700';}
  document.getElementById('m-ven').innerText=d.v;document.getElementById('h-logo').innerText=d.h.s;document.getElementById('h-name').innerText=d.h.n;
  document.getElementById('a-logo').innerText=d.a.s;document.getElementById('a-name').innerText=d.a.n;
  var hf=document.getElementById('h-form');hf.innerHTML='';d.h.f.forEach(function(x){hf.appendChild(el('span','fb '+(x==='승'?'fw':x==='패'?'fl':'fd'),x));});
  var af=document.getElementById('a-form');af.innerHTML='';d.a.f.forEach(function(x){af.appendChild(el('span','fb '+(x==='승'?'fw':x==='패'?'fl':'fd'),x));});
  document.getElementById('h2h-s').innerText=d.hs;var hg=document.getElementById('h2h-g');hg.innerHTML='';d.h2.forEach(function(x){hg.appendChild(el('div','hi '+(x.w==='h'?'hh':x.w==='a'?'ha':''),x.t));});
  document.getElementById('h-inj').innerText=d.h.n+'\n'+d.hi;document.getElementById('a-inj').innerText=d.a.n+'\n'+d.ai;
  document.getElementById('h-pl').innerText=d.h.n+'\n'+d.hp;document.getElementById('a-pl').innerText=d.a.n+'\n'+d.ap;
  var sb=document.getElementById('st-box');sb.innerHTML='';
  d.st.forEach(function(s){
    var r=el('div','row');r.style.fontSize='12px';r.style.fontWeight='700';
    var s1=el('span','',s[1]);s1.style.color='#fb7185';var s2=el('span','',s[0]);s2.style.color='#94a3b8';var s3=el('span','',s[2]);s3.style.color='#34d399';
    r.append(s1,s2,s3);sb.appendChild(r);
    var b=el('div','bar');var b1=el('div');b1.style.width=s[3]+'%';b1.style.background='#f43f5e';var b2=el('div');b2.style.width=s[4]+'%';b2.style.background='#10b981';
    b.append(b1,b2);sb.appendChild(b);
  });
  var ul=document.getElementById('ai-ul');ul.innerHTML='';d.sm.forEach(function(x){ul.appendChild(el('li','',x));});
}

function renderSport(){
  LIST=(DB[SP]||[]).slice();
  if(!LIST.length){showEmpty('📅 현재 예정된 '+SP_NAME[SP]+' 일정이 없습니다.');return;}
  LIST.sort(function(a,b){var ca=getProtoStatus(a.rawDate).code==='OPEN'?0:1,cb=getProtoStatus(b.rawDate).code==='OPEN'?0:1;return ca-cb||new Date(a.rawDate)-new Date(b.rawDate);});
  var s=document.getElementById('sel');s.innerHTML='';
  LIST.forEach(function(m,i){var ps=getProtoStatus(m.rawDate);var o=el('option','',ps.short+' ['+m.l+'] '+m.t+' ('+m.tm+')');o.value=i;s.appendChild(o);});
  var openCnt=LIST.filter(function(x){return getProtoStatus(x.rawDate).code==='OPEN';}).length;
  msg('✅ 업데이트: '+UPDATED+' | 구매 가능 '+openCnt+'경기 / 전체 '+LIST.length+'경기',0);
  draw(LIST[0]);
}

async function loadData(){
  msg('🔄 최신 통합 스포츠 데이터를 불러오는 중...',0);
  var base=window.location.href.split('?')[0].split('#')[0];
  if(base.endsWith('index.html'))base=base.replace('index.html','');
  if(!base.endsWith('/'))base+='/';
  try{
    var r=await fetch(base+'data.json?t='+Date.now());
    if(!r.ok)throw new Error('HTTP '+r.status);
    var j=await r.json();
    UPDATED=j.updatedAt||'';
    DB=j.sports||{};
    renderSport();
  }catch(e){showEmpty('❌ 데이터 로드 오류('+e.message+'): 1분 뒤 [동기화] 버튼을 다시 눌러주세요.');}
}

document.getElementById('sel').onchange=function(){if(LIST[this.value])draw(LIST[this.value]);};
document.getElementById('nav-sync').onclick=loadData;
document.getElementById('nav-today').onclick=function(){SP='football';renderSport();};
document.querySelectorAll('.tab').forEach(function(b){b.onclick=function(){document.querySelectorAll('.tab').forEach(function(x){x.className='tab';});this.className='tab on';SP=this.getAttribute('data-sp');renderSport();};});
loadData();
