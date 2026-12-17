const $=s=>document.getElementById(s), esc=x=>String(x??'—').replace(/[&<>"']/g,m=>'&#'+m.charCodeAt(0)+';');
const offline=!!config.rows, reduced=matchMedia('(prefers-reduced-motion: reduce)').matches;
let rows=[],selected,tab='Evidence',timer,stamp,loading=false;
$('mode').textContent=({demo:'Replay + rules',rules:'Local rules',qwen:'Local Qwen',snapshot:'Read-only snapshot'})[config.mode];
$('add').hidden=offline;
function notify(msg){$('toast').textContent=msg;$('toast').hidden=false;clearTimeout(timer);timer=setTimeout(()=>$('toast').hidden=true,2500)}
async function post(path,data){
 let r=await fetch(path,{method:'POST',headers:{'X-Local-Key':config.token,'Content-Type':'application/json'},body:JSON.stringify(data)}),v=await r.json();
 if(!r.ok)throw Error(v.error||'Request rejected');return v
}
const score=l=>l.feedback?.corrected||l.score, state=l=>l.feedback?.outcome||l.status;
const contact=l=>l.aliases.map(a=>a.split('=').slice(1).join('=')).join(' · ')||'No linked contact';
function title(l){let t=l.fields.company||contact(l).split(/[ @·]/)[0];return t==='No'||!t?'Lead '+l.id:t.charAt(0).toUpperCase()+t.slice(1)}
const tag=l=>'<span class="tag '+score(l)+'">'+score(l)+'</span>';
function filterBy(t){$('filter').value=t;renderList(true)}
function renderStats(){
 let stats=['All leads','Hot','Warm','Cold','Review'];
 $('stats').innerHTML=stats.map((s,i)=>{
 let count=rows.filter(l=>!i||score(l)===s||state(l)===s).length;
 return '<button class="stat '+s+'" onclick="filterBy(\''+s+'\')">'+(i?'<i></i>':'')+'<b data-value="'+count+'">'+count+'</b>'+s+'</button>'}).join('');
 if(!reduced)document.querySelectorAll('[data-value]').forEach(el=>{
 let start=performance.now();function grow(t){let k=Math.min(1,(t-start)/600);el.textContent=Math.round(el.dataset.value*(1-(1-k)**3));if(k<1)requestAnimationFrame(grow)}requestAnimationFrame(grow)})
}
function renderList(reset=false){
 let q=$('search').value.toLowerCase(),f=$('filter').value;
 let visible=rows.filter(l=>(f==='All leads'||score(l)===f||state(l)===f||f==='Reviewed'&&l.feedback)&&
 [title(l),contact(l),l.fields.need,l.source,l.id].join(' ').toLowerCase().includes(q));
 $('total').textContent=' / '+visible.length;
 if(!visible.some(l=>l.id===selected)||reset){selected=visible[0]?.id;tab='Evidence'}
 $('list').innerHTML=visible.map((l,i)=>`<button class="item ${selected===l.id?'selected':''}" data-id="${l.id}" onclick="choose(${l.id})" style="--i:${Math.min(i,8)};--h:${(l.id*67+212)%360}"><span class="person"><i class="avatar">${esc(title(l).slice(0,2).toUpperCase())}</i><span>${esc(title(l))}<br><span class="dim">${esc(l.fields.need||'Unclassified')}</span></span></span><span class="channel">${esc(l.source==='whatsapp'?'WhatsApp':l.source[0].toUpperCase()+l.source.slice(1))}</span>${tag(l)}<span class="state">${esc(state(l))}</span></button>`).join('')||'<div class="tools">No matching leads</div>';
 if(reset)$('list').scrollTop=0;detail()
}
function choose(id){selected=id;tab='Evidence';document.querySelectorAll('.item').forEach(b=>b.classList.toggle('selected',Number(b.dataset.id)===id));detail();if(innerWidth<=990)$('side').scrollIntoView({behavior:reduced?'instant':'smooth'})}
function switchTab(t){tab=t;detail()}
function bar(n){return '<div class="meter"><i style="width:'+Math.max(0,Math.min(100,n))+'%"></i></div>'}
function note(t,s,v=''){return '<div class="note '+v+'"><small>'+esc(t)+'</small>'+esc(s)+'</div>'}
function detail(){
 let l=rows.find(x=>x.id===selected);
 if(!l){$('side').innerHTML='<h2>No lead selected</h2><p>Choose a lead or capture a new enquiry.</p>';return}
 let h=l.history.at(-1),body='',last=l.history.slice().reverse().find(x=>x.decision);
 let header=`<div class="row"><div><small>Record / ${String(l.id).padStart(3,'0')} · ${esc(state(l))}</small><h2>${esc(title(l))}</h2></div><div class="chip">${tag(l)}</div></div><p style="overflow-wrap:anywhere">${esc(contact(l))}</p><div class="tabs">${['Evidence','Messages','Trace','Review'].map(t=>'<button class="'+(tab===t?'active':'')+'" onclick="switchTab(\''+t+'\')">'+t+'</button>').join('')}</div>`;
 if(tab==='Evidence'){
 body='<div class="row"><span>Model policy · '+l.score+'</span><b>'+Math.round(l.confidence*100)+'% confidence</b></div>'+bar(l.confidence*100)+'<p>'+esc(l.reason)+'</p><div class="fields">'+Object.entries(l.fields).filter(([k])=>k!=='contact').map(([k,v])=>'<div><p>'+k[0].toUpperCase()+k.slice(1)+'</p>'+esc(v)+'</div>').join('')+'</div>';
 if(l.mock_booking)body+=note('Simulation confirmed',l.mock_booking.slot+' · No real meeting created','violet')
 else if(h.action==='unavailable')body+=note('Mock slot unavailable','Remaining choices · '+Object.keys(l.mock_options).join(' / '),'violet')
 else body+=note(h.action+' / '+l.owner,l.preference||({'invite':'Offer a simulated Google Meet slot','review':'Hold for a sales representative','park':'No automated outreach','follow':'Request missing project details','optout':'All automation suppressed','duplicate':'Existing record matched. No repeat message.','feedback':'Sales assessment saved'})[h.action]||state(l),'violet')
 }
 if(tab==='Messages'){
 body=(l.incoming?note('Latest inbound',l.incoming):'')+'<p>'+l.messages.length+' local messages · '+(l.delivery.length?esc(l.delivery.join(', ')):'Local log')+'</p>'+l.messages.map((x,i)=>note('Simulated reply 0'+(i+1),x,'violet')).reverse().join('');
 if(!l.messages.length)body+=note('No outreach',l.reason);if(l.preference)body+=note('Requested time',l.preference)
 }
 if(tab==='Trace'){
 let ms=last?.ms||{},sum=Object.values(ms).reduce((a,b)=>a+b,0);
 body='<div class="row"><small>'+esc(last?.model)+' / '+esc(last?.prompt)+'</small><b>'+sum.toFixed(2)+' ms</b></div><p class="dim">Latest scored event · local processing</p>'+Object.entries(ms).map(([k,t])=>'<div class="row">'+esc(k)+'<span class="dim">'+t+' ms</span></div>'+bar(100*t/(sum||1))).join('');
 body+=l.history.slice().reverse().map(x=>note(x.action+' · '+x.at.slice(11,19)+' UTC',x.path?.join(' → ')||x.outcome||x.skipped)).join('')
 }
 if(tab==='Review'){
 body='<p>Model score · '+l.score+' / Owner · '+l.owner+'</p>';
 if(l.feedback)body+=note('Sales assessment',l.feedback.corrected+' · '+l.feedback.outcome,'violet');
 if(l.status==='OptedOut')body+=note('Suppressed','Opt-out is terminal.');
 else if(offline)body+=note('Read-only','Run python server.py --mode demo to record feedback.');
 else body+='<label>Reviewed score<select id="label">'+['Hot','Warm','Cold'].map(v=>'<option '+(score(l)===v?'selected':'')+'>'+v+'</option>').join('')+'</select></label><label>Outcome<select id="outcome">'+['Accepted','Booked','Won','Lost','Resolved'].map(v=>'<option '+(l.feedback?.outcome===v?'selected':'')+'>'+v+'</option>').join('')+'</select></label><button class="primary" onclick="review()">Save review</button><p class="dim" style="margin-top:10px">Updates future confidence. No message will be sent.</p>'
 }
 $('side').innerHTML=header+'<div class="content">'+body+'</div>'
}
async function refresh(force=false){
 if(loading&&!force)return;
 try{let data=offline?config.rows:await (await fetch('/api')).json(),key=JSON.stringify(data);
 if(key===stamp&&!force)return;stamp=key;rows=data;renderStats();renderList()}
 catch(e){notify('Could not refresh the inbox')}
}
async function review(){
 let l=rows.find(x=>x.id===selected);
 try{await post('/review',{id:l.id,label:$('label').value,outcome:$('outcome').value,updated:l.updated});
 $('filter').value='All leads';await refresh(true);notify('Review saved · sales owns this record')}catch(e){notify(e.message)}
}
$('filter').onchange=$('search').oninput=()=>renderList(true);
$('add').onclick=()=>{$('err').textContent='';$('modal').showModal()};
$('closeModal').onclick=()=>$('modal').close();
$('channel').onchange=()=>{let ch=$('channel').value;$('contactLabel').firstElementChild.textContent=ch==='WhatsApp'?'Phone with country code':ch==='Instagram'?'Email or @handle':'Email';$('contact').placeholder=ch==='WhatsApp'?'+15550100201':'name@example.test'};
$('entry').onsubmit=async e=>{
 e.preventDefault();let c=$('contact').value.trim(),channel=$('channel').value,m=$('msg').value.trim(),id=crypto.randomUUID();
 let who=channel==='WhatsApp'?{phone:c}:c.startsWith('@')&&channel==='Instagram'?{username:c.slice(1)}:{email:c};
 if(!(who.phone&&/^\+?\d{10,15}$/.test(c)||who.username&&/^@[\w.]{1,40}$/.test(c)||who.email&&/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(c))||!m){$('err').textContent='Check contact and message.';return}
 let p=channel==='Instagram'?{mid:id,sender:who,text:m}:{submission:id,...who,channel:channel.toLowerCase(),message:m};
 loading=true;$('submitLead').disabled=true;$('submitLead').textContent='Qualifying…';
 try{let v=await post('/ingest',p);selected=v.id;tab='Evidence';$('search').value='';$('filter').value='All leads';$('modal').close();$('msg').value='';await refresh(true);$('list').scrollTop=0;notify('Event processed · '+v.action)}
 catch(x){$('err').textContent=x.message}finally{loading=false;$('submitLead').disabled=false;$('submitLead').textContent='Qualify lead →'}
};
refresh();if(!offline)setInterval(()=>{if(!$('modal').open&&tab!=='Review')refresh()},6000);
