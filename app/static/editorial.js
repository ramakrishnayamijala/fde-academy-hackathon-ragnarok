const systemTheme=matchMedia('(prefers-color-scheme: dark)')
let accent='rose'
function preferences(){
  document.body.dataset.accent=accent
  for(const a of ['rose','teal'])$(a).setAttribute('aria-pressed',a===accent)
  const t=$('palette').value,d=$('density').value
  document.body.classList.toggle('dark',t==='Dark'||t==='System'&&systemTheme.matches)
  document.body.classList.toggle('compact',d==='Compact')
  try{localStorage.setItem('deskAccent',accent);localStorage.setItem('deskTheme',t);localStorage.setItem('deskDensity',d)}catch{}
}
try{
  const saved=localStorage.getItem('deskTheme')
  $('palette').value=['Light','Dark','System'].includes(saved)?saved:'Light'
  $('density').value=localStorage.getItem('deskDensity')==='Compact'?'Compact':'Comfort'
  accent=localStorage.getItem('deskAccent')==='teal'?'teal':'rose'
}catch{}
for(const a of ['rose','teal'])$(a).onclick=()=>{accent=a;preferences()}
preferences()
systemTheme.onchange=$('palette').onchange=$('density').onchange=preferences
$('theme').onclick=()=>{$('palette').value=document.body.classList.contains('dark')?'Light':'Dark';preferences()}
$('preferences').append(icon('adjust'))
$('preferences').onclick=()=>$('prefs').showModal()
$('present').onclick=()=>{$('present').textContent=document.body.classList.toggle('present')?'Exit presentation':'Present'}
document.addEventListener('keydown',e=>{
  if(e.altKey&&e.code==='KeyP')$('present').click()
  if(e.altKey&&e.code==='KeyN')$('new').click()
  if(e.key==='Escape'&&document.body.classList.contains('present'))$('present').click()
})
for(const [id,side,min] of [['side','left',220],['context','right',270]]){
  const panel=$(id),grip=el('div','','drag')
  grip.tabIndex=0
  grip.title='Resize '+side+' panel with drag or arrow keys'
  grip.setAttribute('role','separator')
  grip.setAttribute('aria-orientation','vertical')
  function resize(w){
    const width=Math.min(Math.max(w,min),Math.floor(innerWidth*.29))
    document.body.style.setProperty('--'+side,width+'px')
    grip.setAttribute('aria-valuenow',width)
  }
  grip.onpointerdown=e=>grip.setPointerCapture(e.pointerId)
  grip.onpointermove=e=>{if(grip.hasPointerCapture(e.pointerId))resize(id==='side'?e.clientX:innerWidth-e.clientX)}
  grip.onkeydown=e=>{if(['ArrowLeft','ArrowRight'].includes(e.key))resize(panel.offsetWidth+((e.key==='ArrowRight')===(id==='side')?12:-12))}
  panel.append(grip)
}
async function health(){
  let ok=false
  try{const r=await fetch('/health',{cache:'no-store',signal:AbortSignal.timeout(5000)});ok=r.ok&&(await r.json()).indexed>0}catch{}
  $('connection').textContent=ok?'Connected':'Unavailable'
  $('connection').classList.toggle('off',!ok)
}
health()
setInterval(health,30000)
function statusLine(a,ms){
  $('duration').textContent=ms==null?'':ms+' ms'
  $('topic').textContent=a?.claim?.number||(!a?'New conversation':a.refused?'Restricted':a.value==='not_found'?'Review needed':'Claims desk')
}
async function requestDesk(view,data={}){
  const r=await fetch('/desk/'+view,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({user:{role:$('role').value,id:$('uid').value.toUpperCase().trim()},...data})})
  if(!r.ok)throw Error()
  return r.json()
}
async function compareVersions(){
  const target=$('results')
  $('pager').replaceChildren()
  target.textContent='Loading…'
  let records
  try{records=await requestDesk('versions')}catch{target.textContent='Check your demo account.';return}
  const grid=el('div','','compare')
  target.replaceChildren(grid)
  for(const value of ['v4','v5']){
    const select=el('select'),column=el('section'),body=el('div')
    select.setAttribute('aria-label','Compare wording '+(grid.children.length+1))
    for(const v in records)select.add(new Option(v,v))
    select.value=value
    select.onchange=()=>{
      body.replaceChildren()
      const recordsForVersion=records[select.value]
      for(const key of ['F1','Schedule A','Schedule B','C4','C4A']){
        const i=recordsForVersion.findIndex(r=>r.locator===key)
        if(i<0){body.append(el('p',key+' absent'));continue}
        const card=sourceCard(recordsForVersion[i],i)
        card.open=true
        body.append(card)
      }
    }
    select.onchange()
    column.append(select,body)
    grid.append(column)
  }
}
function assess(msg,a,ms){
  statusLine(a,ms)
  const c=a.claim,x=a.calculation
  if(c){
    msg.querySelector('.tags').append(el('span','Policy start '+c.start))
    if(a.value===c.status)msg.append(el('small',Object.entries(c.dates).map(([k,v])=>k+' · '+v).join('   /   ')))
  }
  for(const conflict of a.conflicts||[]){
    const box=el('div','','conflict')
    box.append(el('strong','Document conflict'),el('div',conflict))
    msg.append(box)
  }
  if(!x)return
  const plain=el('details')
  plain.append(el('summary','Explain in simple terms'),el('p',(x.insured_value?'Repairs crossed the total loss threshold, so the starting amount is the insured value.':'Wear and tear reduces eligible parts by '+currency.format(x.depreciation)+'. Labour is included without wear deductions.')+' Your fixed and chosen shares total '+currency.format(x.compulsory+x.voluntary)+'. The resulting estimate is '+currency.format(x.payable)+'. Human approval is still required.'))
  msg.append(plain)
  if($('role').value!=='customer'){
    const d=el('details'),input=el('input'),out=el('output')
    input.type='number';input.min=0;input.value=x.voluntary
    input.setAttribute('aria-label','Hypothetical voluntary deductible')
    d.append(el('summary','What if my deductible changed?'),el('p','Hypothetical voluntary deductible in rupees. No change to records or coverage.'),input,action('Compare',async()=>{
      if(!input.value||!input.checkValidity())return out.textContent='Enter a whole non-negative amount.'
      try{
        const data=await requestDesk('simulate',{claim:c.number,deductible:Number(input.value)})
        if(!Number.isFinite(data.hypothetical))throw Error()
        out.textContent='Original '+currency.format(data.original)+' · Hypothetical '+currency.format(data.hypothetical)
      }catch{out.textContent='Simulation unavailable.'}
    }),out)
    msg.append(d)
  }
  msg.append(action('Print assessment',()=>{
    msg.classList.add('printable')
    const note=el('p','Generated '+new Date().toLocaleString('en-IN')+' · Estimate only. Human approval required.')
    msg.append(note)
    const opened=[...msg.querySelectorAll('details')].filter(d=>/^(Calculation|Sources)/.test(d.innerText)&&!d.open)
    opened.forEach(d=>d.open=true)
    window.print()
    opened.forEach(d=>d.open=false)
    note.remove();msg.classList.remove('printable')
  }))
}
const pause=action('Pause',()=>{
  if(synth.paused){synth.resume();pause.textContent='Pause'}
  else{synth.pause();pause.textContent='Resume'}
})
$('stop').after(pause)
pause.hidden=true
new MutationObserver(()=>{pause.hidden=document.body.dataset.state!=='Speaking';if(pause.hidden)pause.textContent='Pause'}).observe(document.body,{attributes:true,attributeFilter:['data-state']})
