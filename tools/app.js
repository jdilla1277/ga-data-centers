{
const list=document.getElementById('jlist'),cards=[...list.children],q=document.getElementById('q'),sort=document.getElementById('sort'),reg=document.getElementById('reg'),vid=document.getElementById('vid'),exp=document.getElementById('exp'),cnt=document.getElementById('count'),empty=document.getElementById('empty');
let st='all';
function apply(){const t=q.value.trim().toLowerCase();let n=0;
 for(const c of cards){const ok=(st==='all'||c.dataset.st===st)&&(reg.value==='all'||c.dataset.region===reg.value)&&(!t||c.dataset.name.includes(t)||c.dataset.county.includes(t))&&(vid.getAttribute('aria-pressed')!=='true'||c.dataset.video==='1');c.hidden=!ok;if(ok)n++;}
 cnt.textContent=n+' of '+cards.length+' shown';empty.style.display=n?'none':'block';}
function order(){const k=sort.value;[...cards].sort((a,b)=>k==='az'?a.dataset.name.localeCompare(b.dataset.name):k==='county'?a.dataset.county.localeCompare(b.dataset.county)||a.dataset.name.localeCompare(b.dataset.name):a.dataset.ends.localeCompare(b.dataset.ends)||a.dataset.name.localeCompare(b.dataset.name)).forEach(c=>list.appendChild(c));}
document.querySelectorAll('#sch button').forEach(b=>b.addEventListener('click',()=>{st=b.dataset.s;document.querySelectorAll('#sch button').forEach(x=>x.setAttribute('aria-pressed',x===b));apply();}));
q.addEventListener('input',apply);reg.addEventListener('change',apply);sort.addEventListener('change',order);
vid.addEventListener('click',()=>{vid.setAttribute('aria-pressed',vid.getAttribute('aria-pressed')!=='true');apply();});
exp.addEventListener('click',()=>{const on=exp.getAttribute('aria-pressed')!=='true';exp.setAttribute('aria-pressed',on);exp.textContent=on?'Collapse all':'Expand all';cards.forEach(c=>{if(!c.hidden)c.open=on;});});
function hash(){const id=location.hash.slice(1);let el=id&&document.getElementById(id);if(!el)return;const d=el.closest('details');if(d){d.hidden=false;d.open=true;}if(el.tagName==='DETAILS'||el.tagName==='FIGURE')el.scrollIntoView({block:'start'});}
window.addEventListener('hashchange',hash);
document.addEventListener('play',e=>{for(const v of document.querySelectorAll('video'))if(v!==e.target)v.pause();},true);
const tb=document.querySelector('#ptab tbody');let dir=1;
document.querySelectorAll('#ptab th button').forEach(b=>b.addEventListener('click',()=>{const k=b.dataset.k;dir=-dir;[...tb.rows].sort((x,y)=>dir*x.dataset[k].localeCompare(y.dataset[k])).forEach(r=>tb.appendChild(r));}));
order();apply();hash();
}
{
const R=__REEL__;
const fv=document.getElementById('fv'),fc=document.getElementById('fc'),reel=document.getElementById('reel'),auto=document.getElementById('auto'),btns=[...reel.querySelectorAll('button')];
const esc=s=>String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'})[c]);
let cur=0;
function cap(r){return '<div class="fh"><span class="pill '+r.st+'">'+esc(r.sl)+'</span><b>'+esc(r.name)+'</b><span class="du">'+r.du+' s</span></div><span class="t">'+esc(r.l2)+'</span><q>'+esc(r.q)+'</q><div class="fl"><a href="#'+r.pid+'">More from '+esc(r.place)+' ↓</a>'+(r.hr?'<a href="'+esc(r.hr)+'">On HeyRecap ↗</a>':'')+(r.full?'<a href="'+esc(r.full)+'">Full meeting at this point ↗</a>':'')+'</div>';}
function show(i,play){cur=i;const r=R[i];fv.poster='clips/'+r.id+'.jpg';fv.src='clips/'+r.id+'.mp4';fc.innerHTML=cap(r);
 btns.forEach((b,k)=>{if(k===i)b.setAttribute('aria-current','true');else b.removeAttribute('aria-current');});
 const b=btns[i],lr=reel.getBoundingClientRect(),br=b.getBoundingClientRect();
 if(br.top<lr.top||br.bottom>lr.bottom)reel.scrollTop+=br.top-lr.top-6;if(br.left<lr.left||br.right>lr.right)reel.scrollLeft+=br.left-lr.left-6;
 if(play)fv.play().catch(()=>{});}
btns.forEach((b,i)=>b.addEventListener('click',()=>show(i,true)));
fv.addEventListener('ended',()=>{if(!auto.checked)return;for(let k=cur+1;k<btns.length;k++)if(!btns[k].parentNode.hidden){show(k,true);return;}});
document.querySelectorAll('.rf button').forEach(b=>b.addEventListener('click',()=>{const g=b.dataset.g;document.querySelectorAll('.rf button').forEach(x=>x.setAttribute('aria-pressed',x===b));
 btns.forEach(x=>x.parentNode.hidden=!(g==='all'||x.dataset.g===g));const f=btns.findIndex(x=>!x.parentNode.hidden);if(f>=0&&btns[cur].parentNode.hidden)show(f,false);reel.scrollTo(0,0);}));
}
