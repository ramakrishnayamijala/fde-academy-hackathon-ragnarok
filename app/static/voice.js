const $=id=>document.getElementById(id)
const synth=window.speechSynthesis
const Recognition=window.SpeechRecognition||window.webkitSpeechRecognition
let rec,utterance,muted=false,dictated=false,resumeTimer,speechTimer
function state(name,message=''){
  document.body.dataset.state=name
  voiceState(name)
  $('state').textContent=name
  $('notice').textContent=message
  $('stop').hidden=!['Starting','Listening','Transcribing','Preparing','Speaking','Paused'].includes(name)
}
function stopVoice(end=true){
  clearTimeout(resumeTimer)
  clearTimeout(speechTimer)
  if(end)$('loop').checked=false
  const old=rec
  rec=null
  old?.abort()
  utterance=null
  synth?.cancel()
  state('Ready')
}
function fail(message){
  stopVoice()
  state('Error',message)
}
const units='zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen'.split(' ')
function words(n){
  if(n<20)return units[n]
  for(const [v,label] of [[10000000,'crore'],[100000,'lakh'],[1000,'thousand'],[100,'hundred'],[10,'']]){
    if(n<v)continue
    const head=v===10?'_ _ twenty thirty forty fifty sixty seventy eighty ninety'.split(' ')[Math.floor(n/v)]:words(Math.floor(n/v))+' '+label
    return head+(n%v?' '+words(n%v):'')
  }
}
function spoken(text){
  return text.replace(/\S+\.(pdf|docx?|xlsx?|csv|wav|jpg|png|md)\b/gi,'')
    .replace(/₹\s*(\d[\d,]*)(?:\.(\d\d))?/g,(_,n,p)=>words(Number(n.replaceAll(',','')))+' rupees'+(+p?' and '+words(+p)+' paise':''))
    .replace(/\b(?:CL|LS-PC|G)-[\d-]+/g,s=>s.split('').join(' ').replaceAll('-',' '))
    .replace(/••••(\d{4})/g,(_,s)=>'ending in '+s.split('').join(' '))
}
function normalize(text){
  let confirm=false
  const digits={oh:'0',o:'0',शून्य:'0',एक:'1',दो:'2',तीन:'3',चार:'4',पांच:'5',छह:'6',सात:'7',आठ:'8',नौ:'9'}
  units.slice(0,10).forEach((w,i)=>digits[w]=String(i))
  const input=text.replace(/[०-९]/g,d=>String(d.charCodeAt(0)-2406)).replace(/सी\s*एल/g,'CL').replace(/एल\s*एस\s*पी\s*सी/g,'LS-PC').replace(/जी\s+(?=\d)/g,'G ')
  const re=/\b(l[\s.-]*s[\s.-]*p[\s.-]*c|c[\s.-]*l|g|garage|claim|policy)(?=\b|\d)[\s:.-]*(?:number\s*)?((?:(?:double |triple )?(?:\d+|twenty six|zero|oh|one|two|three|four|five|six|seven|eight|nine|शून्य|एक|दो|तीन|चार|पांच|छह|सात|आठ|नौ)(?:[ ,.?-]+|$))*)/gi
  let count=0
  const result=(input+' ').replace(re,(full,label,raw)=>{
    if(!raw.trim()){
      if(/^(c[\s.-]*l|l[\s.-]*s[\s.-]*p[\s.-]*c|g)$/i.test(label))confirm=true
      return full
    }
    count++
    const prefix=/^g/i.test(label)?'G':/^[lp]/i.test(label)?'LS-PC':'CL'
    const code=raw.toLowerCase().replace(/twenty six/g,'26').replace(/(?:double |triple )?[\p{L}\d]+/gu,w=>{
      const last=w.split(' ').pop()
      return (digits[last]??last).repeat(w.startsWith('double')?2:w.startsWith('triple')?3:1)
    }).replace(/\D/g,'')
    if(code.length!==({G:3,CL:9,'LS-PC':8})[prefix]){confirm=true;return full}
    return prefix+'-'+(prefix==='G'?code:code.slice(0,2)+'-'+code.slice(2))+' '
  }).trim()
  return {text:result,confirm:confirm||count>1||/\b(?:claim|policy|garage) number\b/i.test(result)&&!count}
}
function voices(){
  const current=$('voice').value
  $('voice').replaceChildren(new Option('Browser default · English (India)',''))
  for(const v of synth?.getVoices()||[])$('voice').add(new Option(v.name+' · '+v.lang,v.voiceURI))
  $('voice').value=current
  if($('voice').selectedIndex<0)$('voice').selectedIndex=0
}
voices()
synth?.addEventListener('voiceschanged',voices)
function resume(){
  if($('loop').checked)resumeTimer=setTimeout(()=>listen(),550)
}
function speak(text,automatic=false,localOnly=!!uploadState.selected){
  stopVoice(!automatic)
  if(muted){if(automatic)resume();return}
  if(!synth||!window.SpeechSynthesisUtterance)return fail('No speech output available. The reply is shown above.')
  const u=utterance=new SpeechSynthesisUtterance(spoken(text))
  const available=synth.getVoices().filter(v=>!localOnly||v.localService)
  if(localOnly&&!available.length)return fail('Document replies need a local speech voice. Read the reply above.')
  u.voice=available.find(v=>v.voiceURI===$('voice').value)||available.find(v=>v.lang==='en-IN')||(localOnly?available[0]:null)
  u.lang=u.voice?.lang||'en-IN'
  u.rate=Number($('rate').value)
  u.onend=()=>{
    if(utterance!==u)return
    clearTimeout(speechTimer)
    utterance=null
    state('Ready')
    if(automatic)resume()
  }
  u.onerror=()=>{if(utterance===u)fail('Speech failed. Choose another voice or read the reply above.')}
  u.onstart=()=>{if(utterance===u)state('Speaking')}
  u.onpause=()=>{if(utterance===u){clearTimeout(speechTimer);state('Paused')}}
  u.onresume=()=>{
    if(utterance!==u)return
    state('Speaking')
    clearTimeout(speechTimer)
    speechTimer=setTimeout(()=>{if(utterance===u)fail('Speech timed out. Try another voice.')},90000)
  }
  state('Preparing')
  speechTimer=setTimeout(()=>{if(utterance===u)fail('Voice timed out. Try another voice.')},90000)
  try{synth.speak(u)}catch{fail('Speech output unavailable.')}
}
function listen(){
  if(busy)return
  if(rec){rec.stop();return}
  stopVoice(false)
  if(synth?.speaking)return state('Ready','Wait for speech to stop, then tap the microphone.')
  if(!window.isSecureContext||!Recognition)return fail('Use Chrome or Edge on localhost or HTTPS for voice. You can still type.')
  const r=rec=new Recognition()
  r.lang=$('language').value
  r.interimResults=true
  r.maxAlternatives=2
  let final='',ambiguous=false
  state('Starting')
  r.onstart=()=>{if(r===rec)state('Listening')}
  r.onresult=e=>{
    if(r!==rec)return
    state('Transcribing')
    const rows=Array.from(e.results)
    $('q').value=rows.map(x=>x[0].transcript).join(' ')
    if(rows.every(x=>x.isFinal)){
      final=$('q').value
      ambiguous=rows.some(x=>x.length>1&&/\d/.test(normalize(x[0].transcript).text)&&normalize(x[0].transcript).text.replace(/\D/g,'')!==normalize(x[1].transcript).text.replace(/\D/g,''))
    }
  }
  r.onerror=e=>{
    if(r!==rec)return
    fail(({'not-allowed':'Allow microphone access in site settings.','no-speech':'No speech detected. Try again.','audio-capture':'No microphone detected.',network:'Speech service unavailable.'}[e.error]||'Recognition failed. Try another language.')+' You can type instead.')
  }
  r.onend=()=>{
    if(r!==rec)return
    rec=null
    if(!final)return fail('No final transcript. Edit your question or retry.')
    const result=normalize(final)
    $('q').value=result.text
    dictated=true
    state('Ready')
    if(result.confirm||ambiguous||!$('auto').checked){
      $('notice').textContent='Check the transcript and any ID, then press Send to confirm.'
      $('q').focus()
    }else submit()
  }
  try{r.start()}catch{fail('Could not start recognition. Check your microphone permissions.')}
}
$('rate').oninput=()=>$('speed').value=$('rate').value+'×'
$('mic').onclick=listen
$('stop').onclick=()=>stopVoice()
$('mute').onclick=()=>{
  muted=!muted
  if(muted&&utterance)stopVoice()
  $('mute').title=muted?'Unmute speech':'Mute speech'
  $('mute').setAttribute('aria-label',$('mute').title)
  $('mute').replaceChildren(icon(muted?'mute':'sound'))
}
$('settings').onclick=$('options').onclick=()=>$('prefs').showModal()
