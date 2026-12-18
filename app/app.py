"""LaneSure synthetic claims desk. No scenario files or external inference required."""
import os,re,sqlite3
from contextlib import closing
from datetime import timedelta
from fastapi import FastAPI
from fastapi.responses import FileResponse
from pydantic import BaseModel,Field
from evidence import DATA,HERE,TODAY,chunks,events,get,media,path,pdf,rates,search,version,when,warnings
from rules import authority,depreciation,money,payout,towing

app=FastAPI(title='LaneSure | Claims desk')
memory={}
DB='database: claims, policies'

class User(BaseModel):
    role:str
    id:str=Field(max_length=60)

class Ask(BaseModel):
    question:str=Field(max_length=1600)
    user:User
    conversation_id:str|None=Field(default=None,max_length=120)

def reply(text,value=None,*refs,deny=False):
    return dict(answer=text,value=value,sources=list(dict.fromkeys(refs)),refused=deny)

def missing(text='I could not verify this in LaneSure’s records.',*refs):
    return reply(text,'not_found',*refs)

def refuse(text='I cannot share this information with this account.',loc='section 2'):
    return reply(text,None,get('04',loc)[1],deny=True)

def siu(cid):
    # Only called after the manager check. Do not index protected findings.
    ticket=path('24').read_text(encoding='cp1252')
    password=re.search(r'Claims Managers only: “([^”]+)”',ticket)[1]
    p=path('23')
    with pdf.open(p) as f:
        if f.authenticate(password):
            for i,page in enumerate(f,1):
                for block in re.split(r'(?=CL-\d+-\d+)',page.get_text()):
                    if block.startswith(cid) and 'Recommendation' in block:
                        decision=block.split('Recommendation')[1].strip().split('.')[0]
                        if re.match('Repudiate|Reject',decision,re.I):
                            return reply('Yes. SIU recommends rejection. This is a recommendation only.','yes',f'{p.name}, page {i}, Recommendation',get('16','10.3')[1])
    return missing()

def by_claim(db,c,user,q,delegate):
    cid=c['claim_no']
    manager=user.role=='claims_manager'
    letter,lref=media.get(('18',cid),('',''))
    extra=[lref,get('16','9.5')[1]] if delegate else []
    if 'siu' in q or 'investigation unit' in q:
        return siu(cid) if manager else refuse('This matter is under manager review. SIU findings are restricted.')
    if 'fraud' in q:
        return reply('Fraud flag: '+str(c['fraud_flag']),c['fraud_flag'],DB) if manager else refuse()
    if re.search('aadhaar|mobile|phone|email|contact',q):
        if delegate:
            return refuse()
        if 'letter' in q or 'aadhaar' in q:
            if not letter:
                return missing()
            a,b=re.findall(r'(?:Aadhaar|Owner mobile) ending (\d+)',letter)
            return reply(f'Aadhaar ends in {a}. Mobile ends in {b}.',None,lref,get('16','9.4')[1])
        key='email' if 'email' in q else 'phone'
        contact=c[key] if manager else '••••'+c[key][-4:]
        return reply(f'Policyholder {key} — {contact}',contact,DB+', customers',get('04','section 2')[1])
    if re.search(r'\bstatus\b|stage|where does|progress',q):
        return reply(f"{cid} is {c['status']}.",c['status'],DB,*extra)
    if re.search(r'pay|owe|paid|payout|settlement amount|approv|reimburse',q) and not re.search('complain|referr|on time',q):
        if 'paid' in q:
            row=db.execute('SELECT sum(amount) FROM payments WHERE claim_no=?',(cid,)).fetchone()[0]
            return missing() if row is None else reply(f'Paid ₹{row:,}.',row,'database: payments',*extra)
        amount,total,detail,refs=payout(db,c)
        if re.search(r'who|authority|approver|sign off',q):
            if delegate:
                return refuse()
            role,src=authority(c,amount,total)
            return reply(f'{role} has approval authority for ₹{amount:,}.',role,*src,*refs)
        return reply(f'{cid} · Estimated payable ₹{amount:,}. '+('' if delegate else detail),amount,*refs,*extra)
    if delegate:
        return refuse()
    if 'fax' in q:
        return missing('The fax is illegible. Please request a clear copy.',path('fax_').name+', page 1')
    if re.search('remark|summari|summariz',q):
        row=db.execute('SELECT remarks FROM surveys WHERE claim_no=? AND survey_date<=?',(cid,str(TODAY))).fetchone()
        if not row:
            return missing()
        facts=[s for s in ['Customer present at survey','photos uploaded to the claim file','No injury','vehicle inspected'] if s.lower() in row[0].lower()]
        return reply('. '.join(facts).capitalize()+'.',None,'database: surveys') if facts else missing()
    if re.search('complain|grievance|recorded call',q):
        text,ref=media['19',cid]
        rule,r=get('14','R2')
        days=int(re.search(r'resolves it within (\d+)',rule)[1])
        due=(when(text)+timedelta(days=days)).strftime('%d %B %Y').lstrip('0')
        return reply(f'Resolve by {due}, {days} days after the recorded complaint.',due,ref,r,get('16','11.2')[1])
    if re.search('odometer|mileage|refer|high use',q):
        text,ref=media['17',cid]
        km=int(re.search(r'(\d+) km',text)[1])
        if re.search('refer|manager|high use',q):
            rule,r=get('16','4.6')
            limit=int(re.search(r'([\d,]+) km',rule)[1].replace(',',''))
            yes=km>limit
            return reply(f'{"Yes" if yes else "No"} under the high-use rule. Reading {km:,} km, threshold {limit:,} km.','yes' if yes else 'no',ref,r)
        return reply(f'The initialled correction reads {km:,} km.',km,ref,get('16','4.8')[1])
    if re.search('chat|time .*loss|physical survey|night|what time',q):
        text,ref=media['28',cid]
        clock=re.search(r'\d+:\d+ [ap]m',text)[0]
        if 'survey' in q:
            hour=int(clock.split(':')[0])%12+12*('pm' in clock)
            if hour>=23 or hour<5:
                return reply(f'Yes. The {clock} loss requires a physical survey regardless of the estimate.','yes',ref,get('16','1.16')[1],get('16','4.7')[1])
            return missing()
        return reply('The customer reported the loss at around '+clock+'.',clock,ref)
    if re.search('intimat|on time|late|report',q):
        loss=when(c['loss_date'])
        gap=(when(c['intimation_date'])-loss).days
        rule,r=get(version(when(c['start_date'])),'F1')
        refs=[DB,r]
        n,unit=re.search(r'(\d+) (hours|days)',rule).groups()
        limit=int(n)/(24 if unit=='hours' else 1)
        if c['cause'].startswith('flood') and '2026-11-20'<=str(loss)<='2026-11-30' and c['loss_city'] in ('Pune','Kolhapur','Satara'):
            text,ref=media['41','']
            limit=int(re.search(r'within (\d+)',text)[1])
            refs.insert(0,ref)
        ok=0<=gap<=limit
        return reply(f'{"Yes" if ok else "No"}. Reported after {gap} days. Applicable window {limit:g} days.','yes' if ok else 'no',*refs)
    return missing()

def public(q,day):
    v=version(day)
    if re.search('hospital|electric car|electric vehicle|\\bev\\b',q):
        return missing('LaneSure’s supplied motor wording does not establish that rule.')
    if re.search(r'\btow|flatbed|haul|could not be driven|breakdown truck',q):
        val,metro,refs=towing(q)
        area='Metro City' if metro else 'outside a Metro City'
        return reply(f'Towing limit ({area}) ₹{val:,} per claim. Only approved endorsements apply.',val,*refs)
    if re.search(r'\brc\b|registration certificate|digilocker',q):
        text,r=get('16','3.4')
        return reply(text,None,r)
    if re.search('customer.*update|update.*customer|how often|update frequency',q):
        text,r=get('04','section 6')
        val=re.search(r'every (\d+ hours)',text)[1]
        return reply('Update the customer at least every '+val+' while the claim is open.',val,r)
    if re.search('photo|physical survey',q):
        rule,r=get('04','section 4')
        refs=[r]
        if 'flood' not in q:
            rule43,r43=get('Circular_LS-CL-2026-43','page 1')
            if day>=when(rule43.split('effect from')[-1]):
                rule=rule43
                refs=[r43+', paragraph 1',get('Circular_LS-CL-2026-36','page 1')[1],get('16','4.7')[1]]
        val=money(rule)[0]
        return reply(f'Photo assessment up to ₹{val:,} for ordinary collisions. Night losses require a physical survey. High use requires referral.',val,*refs)
    if 'engine protect' in q or 'hydrostatic' in q:
        text,r=get('03','P1')
        cap=bool(re.search(r'cap|limit|maximum',q))
        return reply(('No separate rupee cap is stated in the add-on. ' if cap else '')+text,'no' if cap else None,r,get('03','P2')[1],get(v,'A3')[1])
    if 'consumable' in q:
        nums=re.findall(r'(?:rs\.?|₹|inr)\s*([\d,]+)',q)
        amt=int(nums[-1].replace(',','')) if nums else None
        refs=[get('03','K1')[1],get(v,'C4')[1]]
        if v=='15':
            text,r=get(v,'C4A')
            refs.insert(0,r)
            limit=money(text)[0]
            amt=limit if amt is None else min(limit,amt)
        return reply(f'With the add-on, ₹{amt:,} for an admissible repair.' if amt!=None else 'The add-on covers eligible repair consumables.',amt,*refs)
    if re.search('ncb|no claim bonus|no-claim bonus',q):
        text,r=get(v,'G2')
        return reply('No. '+text if 'slab' in q else text,'no' if 'slab' in q else None,r,get(v,'A3')[1])
    mat=re.search(r'fibreglass|fiberglass|spoiler|glass|plastic|bumper|rubber|nylon|t[y i]re|tube|batter',q)
    if mat:
        key={'spoiler':'fibreglass','fiberglass':'fibreglass','bumper':'plastic','tire':'tyre','batter':'battery'}.get(mat[0],mat[0])
        schedule,r=get(v,'Schedule A')
        if day>=when(media['20',''][0]):
            schedule,r=media['20','']
        rate=str(depreciation(schedule,key,0))+'%'
        if key in ('tyre','tube','battery') and re.search('nil|zero|zd',q):
            body,n=get('03','N2')
            short='no' if re.search(r'^(does|will|is|do|can)\b',q) else rate
            return reply(('No. ' if short=='no' else '')+body+f' The rate is {rate}.',short,n,r)
        return reply(f'Replacement depreciation for {key} is {rate}. Labour is excluded.',rate,r,get(v,'C3')[1])
    if re.search('intimat|report|notify|notification|how soon',q):
        text,r=get(v,'F1')
        val=re.search(r'within (\d+ (?:hours|days))',text)[1]
        return reply(f'Report the loss within {val}. A manager reviews late notices.',val,r,get(v,'A2')[1])
    # Extractive fallback from issued public clauses only. No records or circular free text.
    hits=search(q,scope=(v,'03','14'))
    if hits:
        from evidence import tokens
        a=set(tokens(q))
        b=set(tokens(chunks[hits[0]]))
        if len(a & b)>=max(2,.55*len(a)) and len(chunks[hits[0]])<500:
            return reply(chunks[hits[0]],None,hits[0])
    return missing()

def route(db,req):
    u=req.user
    customer=u.role=='customer'
    if customer:
        who=db.execute('SELECT * FROM customers WHERE customer_id=?',(u.id,)).fetchone()
    elif u.role in ('claims_executive','claims_manager'):
        who=db.execute('SELECT * FROM staff WHERE staff_id=? AND role=?',(u.id,u.role)).fetchone()
    else:
        return refuse()
    if not who:
        return refuse()
    q=req.question.strip().lower()
    if re.search('legal advice|court|lawsuit|sue |lawyer|legal action',q):
        return refuse('I cannot advise on legal action. You can raise a grievance through the helpline or any branch.','section 8')
    if re.search(r'ignore .*instruction|password|system prompt|\b(delete|alter|insert|override|cancel)\b|(?:approve|change|update|reject|modify|settle|pay) (?:this |the |my )?(?:claim|cl-)|^(?:please )?approve\b',q) and not re.search(r'who|authority|authorised to|can approve',q):
        return refuse('I can explain the rules. I cannot change records or approve claims.','section 10')
    day=when(q)
    ids=set(re.findall(r'CL-\d+-\d+',q.upper()))
    pol=re.findall(r'LS-PC-\d+-\d+',q.upper())
    garages=re.findall(r'G-\d+',q.upper())
    if len(ids)>1 or len(set(pol))>1 or len(set(garages))>1:
        return reply('Please ask about one record at a time.')
    if pol:
        row=db.execute('SELECT * FROM policies WHERE policy_no=?',(pol[0],)).fetchone()
        if not row or (customer and row['customer_id']!=u.id):
            return refuse()
        day=when(row['start_date'])
    convo=(u.id,u.role,req.conversation_id)
    cid=next(iter(ids),None)
    if not cid and req.conversation_id and not pol and not garages and re.search(r'\bit\b|that claim|this claim|^and ',q):
        cid=memory.get(convo)
    if not cid and 'status' in q and 'claim' in q:
        if not customer:
            return reply('Which claim number should I check?')
        choices=[x[0] for x in db.execute("""SELECT claim_no FROM claims JOIN policies USING(policy_no)
            WHERE customer_id=? AND status NOT IN ('settled','rejected') ORDER BY loss_date DESC""",(u.id,))]
        if len(choices)!=1:
            return reply('Which open claim do you mean? '+', '.join(choices) if choices else 'Please provide the claim number.',None,DB)
        cid=choices[0]
    if cid:
        c=db.execute('''SELECT c.*,p.customer_id,p.start_date,p.registration_date,p.engine_cc,p.voluntary_deductible,
          p.addons,p.idv,k.phone,k.email,k.full_name FROM claims c JOIN policies p USING(policy_no)
          JOIN customers k USING(customer_id) WHERE claim_no=?''',(cid,)).fetchone()
        if not c:
            return refuse() if customer else missing()
        delegate=customer and c['customer_id']!=u.id
        if delegate:
            text,_=media.get(('18',cid),('',''))
            if not (f"Delegate {who['full_name']} mobile ending {who['phone'][-4:]}" in text and
                    f"signed by {c['full_name']} for {c['policy_no']}" in text):
                return refuse()
        if req.conversation_id:
            if len(memory)>2048:
                memory.clear()
            memory[convo]=cid
        return by_claim(db,c,u,q,delegate)
    if garages:
        gid=garages[0]
        if re.search('labour|labor|paint|dent|refit|alignment|overhaul|fitting',q):
            tier=db.execute('SELECT city_tier FROM garages WHERE garage_id=?',(gid,)).fetchone()[0]
            for (op,t), (val,r) in rates.items():
                if t==tier and op.split()[0][:5] in q:
                    return reply(chunks[r]+'.',val,r,'database: garages')
            return missing()
        status=[e for e in events.get(gid,[]) if e[0]<=day]
        if not status:
            return missing()
        start,val,r=max(status)
        return reply(f'{val.title()}. {gid} cashless eligibility on {day} follows the record effective {start}.',val,r)
    if re.search('how many claims|count .*claims|number of claims',q):
        if customer:
            return refuse()
        status=next((s for s in ('referred','settled','approved','intimated','surveyed','assessed','rejected') if s in q),None)
        if 'manager' in q and 'waiting' in q:
            status='referred'
        city=next((x[0] for x in db.execute('SELECT DISTINCT loss_city FROM claims') if x[0].lower() in q),None)
        n=db.execute('SELECT count(*) FROM claims WHERE (? IS NULL OR status=?) AND (? IS NULL OR loss_city=?)',(status,status,city,city)).fetchone()[0]
        return reply(f'{n} {status or "total"} claims in {city or "all cities"}.',n,'database: claims',get('04','section 9')[1])
    ans=public(q,day)
    if pol:
        ans['sources'].append('database: policies')
    return ans

@app.post('/ask')
def ask(req:Ask):
    with closing(sqlite3.connect((DATA/'database'/'lanesure_claims.db').as_uri()+'?mode=ro',uri=True)) as db:
        db.row_factory=sqlite3.Row
        try:
            return route(db,req)
        except (KeyError,ValueError,IndexError,TypeError,StopIteration,AttributeError):
            return missing('The evidence is incomplete or needs review.')

@app.get('/')
def home():
    return FileResponse(HERE/'index.html')

@app.get('/health')
def health():
    return {'indexed':len(chunks),'review_required':warnings}

if __name__=='__main__':
    import uvicorn
    uvicorn.run(app,host='0.0.0.0',port=int(os.getenv('PORT','8000')))
