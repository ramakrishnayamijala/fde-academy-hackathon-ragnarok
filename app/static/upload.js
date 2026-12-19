let uploadState={docs:[],failed:[]}
function fileCall(op,data,signal){
  const headers={...uploadState.headers}
  if(op==='upload'){
    headers['X-Name']=data.name.replace(/[^a-zA-Z0-9 _.-]/g,'_')
    headers['Content-Type']=data.type||'application/octet-stream'
  }else headers['Content-Type']='application/json'
  return fetch('/documents/'+op,{method:'POST',headers,body:op==='upload'?data:JSON.stringify(data),signal,cache:'no-store'})
}
function purgeReplies(){
  if(!current)return
  request?.abort()
  request=null
  loading(false)
  current.rows=current.rows.filter(r=>!r.document)
  chats=chats.filter(c=>c.rows.length)
  openChat(current)
}
function discardFiles(){
  const s=uploadState
  if(s.headers)fileCall('clear',{}).catch(()=>{})
  clearTimeout(s.timer)
  if(current)current.rows=current.rows.filter(r=>!r.document)
  chats=chats.filter(c=>c.rows.length)
  uploadState={docs:[],failed:[]}
  $('activeDoc').hidden=true
  $('activeDoc').textContent=''
  $('picker').value=''
  $('drop').disabled=false
  for(const id of ['fileList','fileDetail','fileStatus'])$(id).replaceChildren()
}
function showFiles(){
  if(narrow.matches)sidebar(false)
  stopVoice()
  if(!$('files').open)$('files').showModal()
  paintFiles()
}
function paintFiles(){
  const s=uploadState,list=$('fileList'),detail=$('fileDetail')
  list.replaceChildren()
  detail.replaceChildren()
  $('activeDoc').hidden=!s.selected
  $('activeDoc').textContent=''
  for(const f of s.docs){
    const row=el('div','','docActions')
    const btn=action(f.name+' · '+Math.ceil(f.size/1024)+' KB · Extracted',()=>selectFile(f.id),s.selected===f.id?'chosen':'')
    row.append(btn,action('Remove',async()=>{
      if(s.busy)return
      try{await fileData('remove',{id:f.id})}catch{if(s!==uploadState)return;discardFiles();purgeReplies();return}
      if(s!==uploadState)return
      s.docs=s.docs.filter(x=>x!==f)
      s.selected=null
      purgeReplies()
      paintFiles()
      if(s.docs.length)selectFile(s.docs[0].id)
    }))
    list.append(row)
  }
  for(const f of s.failed){
    const row=el('div','','docActions')
    const remove=()=>{s.failed=s.failed.filter(x=>x!==f);s.reasons?.delete(f);paintFiles()}
    row.append(el('span',f.name+' · '+(s.reasons?.get(f)||'Failed'),'failure'),action('Retry',()=>{remove();addFiles([f])}),action('Remove',remove))
    list.append(row)
  }
  const d=s.docs.find(f=>f.id===s.selected)
  if(!d)return
  $('activeDoc').textContent='Asking about '+d.name+' · Manage'
  const r=d.review
  detail.append(el('h3',d.kind),el('strong',r.status))
  if(!r.linked&&d.scope)detail.append(el('p','An accessible claim number is needed to verify policy terms and estimate payment.'))
  if(r.reason)detail.append(el('p',r.reason))
  const actions=el('div','','docActions')
  const askFile=q=>{$('files').close();sendText(q)}
  actions.append(action('Summarize',()=>askFile('Summarize this document in simple language.')),action('Ask about file',()=>{$('files').close();$('q').focus()}))
  if(d.scope){
    if(r.linked)for(const [label,q] of [['Missing documents','What documents are missing?'],['Coverage','Which clause applies?'],['Record estimate','How much might LaneSure reimburse?'],['Deductions','Explain deductions']])actions.append(action(label,()=>askFile(q)))
    if(r.linked||r.differences.length)actions.append(action('Compare',()=>askFile('Does this match the claim?')))
  }else detail.append(el('p','Only motor insurance evidence can be assessed. Try a motor claim form or garage estimate.'))
  detail.append(actions)
  if(r.checks.length){
    detail.append(el('h3','Claim readiness · F6'))
    for(const [item,status,ref] of r.checks){
      const row=el('div','','docCheck')
      row.append(el('span',item),el('b',status,status==='Available'?'good':status==='Missing'?'missing':status==='Needs verification'?'review':'neutral'),el('small',ref))
      detail.append(row)
    }
    detail.append(el('small',r.rule))
  }
  if(r.differences.length){
    detail.append(el('h3','Comparison · verify differences'))
    const table=el('table')
    for(const cells of [['Field','Selected','Compared with','Finding'],...r.differences.map(([k,a,b,n])=>[k,a,b+' · '+n,a===b?'Match':'Conflicting information'])]){
      const row=table.insertRow()
      for(const v of cells){
        if(row.rowIndex===0){const th=el('th',v);th.scope='col';row.append(th)}
        else row.insertCell().textContent=v
      }
    }
    detail.append(table)
  }
  const preview=el('details')
  preview.append(el('summary','Text preview · '+d.name))
  for(const [loc,line] of d.preview)preview.append(el('p',loc+' · '+line))
  detail.append(preview)
  if(d.scope){
    detail.append(el('h3','Extracted details · edit to correct'))
    for(const [k,v] of Object.entries(d.fields)){
      const row=el('label','','docCheck')
      row.append(el('span',k))
      const field=el('input')
      field.value=d.edits[k]??v
      field.disabled=v==='[masked]'
      field.maxLength=100
      field.onchange=()=>selectFile(d.id,'edit',{field:k,value:field.value===v?'':field.value})
      row.append(field,el('small',(d.edits[k]?'Corrected · original '+v+' · ':'')+d.locations[k]))
      detail.append(row)
    }
    if(r.record)detail.append(el('h3','LaneSure record'),el('p',Object.entries(r.record).map(x=>x.join(' · ')).join(' / ')))
  }
  detail.append(el('small',r.refs.join(' • ')),el('p','Review originals before assessment. Changing chat or identity clears files and document replies.'),action('Return to normal chat',()=>{s.selected=null;paintFiles();$('files').close()}))
}
async function fileData(op,data){
  const res=await fileCall(op,data),out=await res.json()
  if(!res.ok)throw Error(out.detail||'Document unavailable')
  return out
}
async function selectFile(id,op='view',extra={}){
  const s=uploadState
  try{
    const d=await fileData(op,{id,...extra})
    if(s!==uploadState||!s.docs.some(x=>x.id===id))return
    s.docs=s.docs.map(x=>x.id===id?d:x)
    s.selected=id
    paintFiles()
  }catch(e){if(s===uploadState)$('fileStatus').textContent=e.message}
}
async function addFiles(files){
  const s=uploadState
  if(s.busy)return
  if(!s.headers){
    s.headers={'X-Room':crypto.randomUUID(),'X-User':$('uid').value.trim().toUpperCase(),'X-Role':$('role').value}
    s.timer=setTimeout(()=>{if(uploadState===s){discardFiles();purgeReplies();$('fileStatus').textContent='Files expired.'}},900000)
  }
  s.busy=true
  $('drop').disabled=true
  let done=0
  const status=$('fileStatus')
  for(const f of files){
    if(s!==uploadState)return
    if(s.docs.length+s.failed.length>=5){status.textContent='Five files maximum.';break}
    status.textContent='Extracting '+(++done)+' of '+files.length+' · '+f.name+'…'
    try{
      if(f.size>10485760)throw Error('File exceeds 10 MB.')
      const d=await fileData('upload',f)
      if(s!==uploadState)return
      s.docs.push(d)
      s.selected=d.id
      status.textContent='Extracted · '+d.name
    }catch(e){
      if(s!==uploadState)return
      status.textContent=e.message
      s.failed.push(f)
      s.reasons??=new Map()
      s.reasons.set(f,'Failed · '+e.message)
    }
    paintFiles()
  }
  s.busy=false
  $('drop').disabled=false
}
document.addEventListener('DOMContentLoaded',()=>{
  $('documents').onclick=$('attach').onclick=$('activeDoc').onclick=showFiles
  $('closeFiles').onclick=()=>$('files').close()
  $('drop').onclick=()=>$('picker').click()
  $('picker').onchange=e=>{addFiles([...e.target.files]);e.target.value=''}
  $('clearDocs').onclick=()=>{discardFiles();purgeReplies()}
  for(const target of [$('files'),document.querySelector('main')]){
    target.ondragover=e=>{if(e.dataTransfer.types.includes('Files'))e.preventDefault()}
    target.ondrop=e=>{
      if(!e.dataTransfer.files.length)return
      e.preventDefault()
      showFiles()
      addFiles([...e.dataTransfer.files])
    }
  }
})
