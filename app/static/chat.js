const paths={
  moon:'M20 15A9 9 0 0 1 9 4 9 9 0 1 0 20 15Z',
  sun:'M17 12a5 5 0 1 1-10 0 5 5 0 0 1 10 0M12 2v2m0 16v2M2 12h2m16 0h2M5 5l1.5 1.5M17.5 17.5 19 19M5 19l1.5-1.5M17.5 6.5 19 5',
  lines:'M4 5h16M4 12h16M4 19h16',dense:'M4 6h16M4 10h16M4 14h16M4 18h16',
  clip:'M20 11 11 20A6 6 0 0 1 3 12L13 2A4 4 0 0 1 19 8L9 18A2 2 0 0 1 6 15L16 5',
  case:'M3 7h18v13H3zM9 7V4h6v3M3 12h18m-9-2v4',grid:'M3 3h7v7H3zM14 3h7v7h-7zM3 14h7v7H3zM14 14h7v7h-7z',
  panel:'M3 4h18v16H3zM14 4v16',close:'M6 6l12 12M6 18 18 6',
  plus:'M12 5v14M5 12h14',menu:'M3 6h18M3 12h18M3 18h18',
  chat:'M4 4h16v13H9l-5 4z',copy:'M8 8h12v13H8zM4 16V3h11',
  mic:'M9 6a3 3 0 0 1 6 0v6a3 3 0 0 1-6 0zM5 11v1a7 7 0 0 0 14 0v-1M12 19v3',
  sound:'M3 9h4l5-4v14l-5-4H3zM16 8q4 4 0 8M19 5q7 7 0 14',
  mute:'M3 9h4l5-4v14l-5-4H3zM16 10l5 5m-5 0 5-5',
  send:'M12 20V4M5 11l7-7 7 7',arrow:'M5 19 19 5M6 5h13v13',
  adjust:'M3 7h7m4 0h7M3 17h3m4 0h11M10 4h4v6h-4zM6 14h4v6H6z',
  spark:'M10 3Q10 12 2 13Q10 14 10 22Q11 14 19 13Q11 12 10 3ZM19 2v6m-3-3h6',
  book:'M12 6q-5-3-10-1v14q5-2 10 1 5-3 10-1V5q-5-2-10 1v14',
  calc:'M5 2h14v20H5zM8 6h8M9 11h1m4 0h1m-6 4h1m4 0h1m-6 4h1m4 0h1',
  clock:'M21 12a9 9 0 1 1-18 0 9 9 0 0 1 18 0ZM12 7v5l4 2',
  car:'M3 11h18v7H3zM4 11l3-6h10l3 6M6 15h2m8 0h2M5 18v2m14-2v2'
}
function icon(name){
  const svg=document.createElementNS('http://www.w3.org/2000/svg','svg')
  for(const [key,value] of Object.entries({viewBox:'0 0 24 24',class:'icon',fill:'none',stroke:'currentColor','stroke-width':1.8,'stroke-linecap':'round','stroke-linejoin':'round','aria-hidden':true}))svg.setAttribute(key,value)
  const path=document.createElementNS(svg.namespaceURI,'path')
  path.setAttribute('d',paths[name])
  svg.append(path)
  return svg
}
for(const el of document.querySelectorAll('[data-icon]'))el.prepend(icon(el.dataset.icon))
function el(tag,text='',cls=''){
  const x=document.createElement(tag)
  x.textContent=text
  x.className=cls
  return x
}
const users={customer:'CU-12225',claims_manager:'ST-031',claims_executive:'ST-003'}
const currency=new Intl.NumberFormat('en-IN',{style:'currency',currency:'INR',minimumFractionDigits:0})
let chats=[],current,busy=false,request
const narrow=matchMedia('(max-width:930px)')
function sidebar(open){
  document.body.classList.toggle('show',narrow.matches&&open)
  document.body.classList.toggle('collapse',!narrow.matches&&!open)
  $('menu').setAttribute('aria-expanded',open)
}
$('menu').onclick=()=>sidebar($('menu').getAttribute('aria-expanded')!=='true')
$('shade').onclick=()=>sidebar(false)
narrow.onchange=()=>sidebar(!narrow.matches)
narrow.onchange()
document.addEventListener('keydown',e=>{if(e.key==='Escape'){if(narrow.matches)sidebar(false);stopVoice()}})
function historyList(){
  const nav=$('history')
  nav.replaceChildren()
  if(!chats.length)nav.append(el('p','Your conversations will appear here during this session.'))
  for(const c of chats){
    const b=el('button','',c===current?'selected':'')
    b.append(icon('chat'),el('span',c.rows[0].question))
    b.title=c.rows[0].question
    if(c===current)b.setAttribute('aria-current','page')
    b.onclick=()=>openChat(c)
    nav.append(b)
  }
}
const composerFooter=document.querySelector('main footer')
function arrangeDesk(){
  const start=!$('intro').hidden&&!document.body.classList.contains('voiceMode')
  document.body.classList.toggle('start',start)
  if(start)$('starterTitle').before(composerFooter)
  else document.querySelector('main').append(composerFooter)
  $('q').rows=start?2:1
  $('q').style.height=''
}
function openChat(c){
  if(drawer.matches&&!$('context').hidden)showEvidence(false)
  lastCitation=null
  if(current!==c)discardFiles()
  stopVoice()
  exitVoice()
  showContext()
  window.statusLine?.()
  request?.abort()
  request=null
  dictated=false
  loading(false)
  current=c||{id:crypto.randomUUID(),rows:[]}
  $('q').value=''
  $('messages').replaceChildren()
  $('intro').hidden=!!current.rows.length
  arrangeDesk()
  for(const row of current.rows)render(row)
  historyList()
  if(narrow.matches)sidebar(false)
  $('scroll').scrollTop=$('scroll').scrollHeight
}
function reset(){
  chats=[]
  openChat()
  const customer=$('role').value==='customer'
  $('account').textContent=$('role').selectedOptions[0].text
  $('roleLabel').textContent=$('role').selectedOptions[0].text
  const id=customer?'CL-26-0001847':'CL-26-0003895'
  $('welcomeRole').textContent=customer?'Your motor insurance':'Motor claims  /  '+$('account').textContent
  $('introHelp').textContent=customer?'Check your claim, see what could be payable or find the wording behind your cover.':'Trace a motor claim, estimate a payment or check the wording behind an answer.'
  $('samples').replaceChildren()
  for(const [symbol,title,question] of [
    ['clock',customer?'Track my claim':'Claim progress','What is the status of '+id+'?'],
    ['calc','Payment estimate','What is payable on '+id+'?'],
    ['book','Policy coverage','Does Nil Depreciation cover tyres?'],
    ['case','Approval authority','Who can approve '+id+'?'],
    ['car','Cashless garages','Is G-114 a cashless garage today?'],
    ['clip','Compare documents','Review files and compare evidence'],
    ['mic','Ask by voice','Speak in English or Hindi']
  ]){
    const b=el('button'),s=el('span','','symbol'),copy=el('div',title)
    s.append(icon(symbol))
    copy.append(el('small',question))
    b.append(s,copy,icon('arrow'))
    b.onclick=symbol==='clip'?showFiles:symbol==='mic'?enterVoice:()=>{
      if(uploadState.selected){$('notice').textContent='A document is selected. Choose Return to normal chat before using a sample question.';showFiles();return}
      sendText(question)
    }
    $('samples').append(b)
  }
}
$('new').onclick=()=>{openChat();$('q').focus()}
$('uid').oninput=reset
$('role').onchange=()=>{$('uid').value=users[$('role').value];reset()}
function render({question,answer:a,ms}){
  const msg=el('article')
  $('messages').append(el('div',question,'user'),msg)
  if(!a){msg.textContent='Checking evidence…';msg.classList.add('pending');return msg}
  msg.classList.toggle('denied',a.refused)
  msg.append(el('strong',a.refused?'Access restricted':a.value==='not_found'?'Evidence unavailable':a.calculation?'Claim assessment':'LaneSure AI'))
  if(a.claim){
    const tags=el('div','','tags')
    const ref=action(a.claim.number,async()=>{
      try{await navigator.clipboard.writeText(a.claim.number);ref.textContent='Copied';setTimeout(()=>ref.textContent=a.claim.number,1400)}
      catch{ref.textContent=a.claim.number;window.getSelection().selectAllChildren(ref)}
    },'reference')
    ref.title='Copy claim reference'
    ref.setAttribute('aria-label','Copy '+a.claim.number)
    ref.append(icon('copy'))
    tags.append(ref,el('span',a.claim.status),el('span','Wording '+a.claim.wording))
    msg.append(tags)
  }
  const display=a.answer.replace(/₹\s*(\d[\d,]*(?:\.\d+)?)/g,(_,n)=>currency.format(Number(n.replaceAll(',',''))))
  msg.append(el('p',display))
  enrich(msg,a)
  assess(msg,a,ms)
  if(a.calculation){
    const table=el('details')
    table.append(el('summary','Calculation details'))
    table.className='calculation'
    table.open=innerWidth>=930
    const labels={repair_estimate:'Garage estimate (before exclusions)',insured_value:'Insured value',parts:'Covered parts',depreciation:'Depreciation',labour:'Labour',consumables:'Covered consumables',compulsory:'Compulsory deductible',voluntary:'Voluntary deductible',payable:'Estimated payable'}
    for(const [key,label] of Object.entries(labels)){
      const num=a.calculation[key]
      if(num===undefined)continue
      const row=el('div',label,'row'+(key==='payable'?' total':''))
      const sign=['compulsory','voluntary','depreciation'].includes(key)?-1:1
      row.append(el('span',currency.format(num*sign||0)))
      table.append(row)
    }
    const narrative=msg.querySelector('p')
    const full=el('details','','narrative')
    full.append(el('summary','Full answer'),narrative)
    msg.querySelector('.amount').after(table)
    msg.append(full)
  }
  if(a.sources.length){
    const d=el('details'),list=el('ul')
    d.open=!a.evidence?.length
    for(const ref of a.sources)list.append(el('li',ref))
    d.append(el('summary','Sources · '+a.sources.length),list)
    msg.append(d)
  }
  const bar=el('div','','actions'),copy=el('button','Copy'),play=el('button','Replay')
  copy.prepend(icon('copy'))
  play.prepend(icon('sound'))
  copy.onclick=async()=>{
    try{await navigator.clipboard.writeText([a.answer,...a.sources].join('\n'));copy.textContent='Copied'}
    catch{copy.textContent='Select text to copy'}
  }
  play.onclick=()=>{if(!busy){if(muted)$('mute').click();speak(a.answer,false,a.uploaded)}}
  bar.append(copy,play)
  msg.append(bar)
  if(!a.uploaded)followups(msg,a)
  return msg
}
function loading(value){
  busy=value
  for(const id of ['send','mic'])$(id).disabled=busy
}
async function submit(){
  const question=$('q').value.trim()
  const user={id:$('uid').value.trim().toUpperCase(),role:$('role').value}
  if(busy)return
  if(!question||!user.id){
    $('notice').textContent=!user.id?'Enter a valid demo ID in the sidebar.':'Enter a question or select a suggested action.'
    if(!user.id){sidebar(true);$('uid').focus()}else $('q').focus()
    return
  }
  const voice=dictated
  dictated=false
  stopVoice(!voice)
  const controller=request=new AbortController()
  const timeout=setTimeout(()=>controller.abort(),59000)
  loading(true)
  state('Processing')
  $('intro').hidden=true
  arrangeDesk()
  $('q').value=''
  const row={question},msg=render(row)
  $('scroll').scrollTop=$('scroll').scrollHeight
  try{
    const start=performance.now()
    row.document=!!uploadState.selected
    const res=row.document?await fileCall('ask',{id:uploadState.selected,question},controller.signal):await fetch('/ask',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({question,user,previews:true,conversation_id:current.id}),signal:controller.signal})
    if(!res.ok)throw Error()
    row.answer=await res.json()
    if(request!==controller)return
    row.ms=Math.round(performance.now()-start)
    current.rows.push(row)
    chats=[current,...chats.filter(c=>c!==current)].slice(0,25)
    historyList()
    msg.previousElementSibling.remove()
    msg.remove()
    const result=render(row)
    result.previousElementSibling.scrollIntoView({block:'start'})
    if(!voice&&!narrow.matches)$('q').focus({preventScroll:true})
    state('Ready')
    if(voice)speak(row.answer.answer,true)
  }catch{
    if(request!==controller)return
    msg.textContent='No answer received. Your question is back in the composer.'
    msg.append(action('Try again',()=>sendText(question)))
    $('q').value=question
    fail('Check the connection and try again.')
  }finally{
    clearTimeout(timeout)
    if(request===controller)loading(false)
  }
}
$('q').oninput=()=>{
  const field=$('q')
  field.style.height='auto'
  field.style.height=Math.min(132,field.scrollHeight+2)+'px'
}
$('send').onclick=submit
$('q').onkeydown=e=>{if(e.key==='Enter'&&!e.shiftKey&&!e.isComposing){e.preventDefault();submit()}}
document.addEventListener('visibilitychange',()=>{if(document.hidden)stopVoice()})
reset()
