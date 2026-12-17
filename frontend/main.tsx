import React, {useEffect, useState} from 'react'
import {createRoot} from 'react-dom/client'
import Hero from '@/components/ui/animated-shader-hero'

import {IncidentForm} from './incident-form'
const live=!!document.querySelector('meta[name="ops-live"]')
const publicDemo=!!document.querySelector('meta[name="ops-public-demo"]')
type Ticket={id:string,time:string,incident:string,evidence:string[],advice:string,record?:string,outcome?:string}
type Snapshot={mode:string,records:Ticket[]}
const snapshot=document.getElementById('snapshot')?.textContent
const initial:Snapshot=snapshot?JSON.parse(snapshot):{mode:publicDemo?'Public demo · offline matching':'Local preview',records:[]}
function go(id:string){
  document.getElementById(id)?.scrollIntoView({block:'start'})
}
function Prose({text}:{text:string}){
  return <>{text.split('\n').map((line,i)=>{
    if (!line.trim()) return null
    const Tag=/^#+ /.test(line)?'h3':'p'
    return <Tag key={i}>{line.replace(/^#+ /,'').replace(/^[-*] /,'• ').split(/(\*\*[^*]+\*\*|\*[^*]+\*)/).map((v,j)=>
      v.startsWith('**')?<strong key={j}>{v.slice(2,-2)}</strong>:v.startsWith('*')&&v.endsWith('*')?<em key={j}>{v.slice(1,-1)}</em>:v)}</Tag>
  })}</>
}

function App(){
  const [data,setData]=useState(initial)
  const [selected,select]=useState(data.records.length-1)
  const [filter,setFilter]=useState('All')
  const [query,setQuery]=useState('')
  const [error,setError]=useState('')
  const {records,mode}=data
  const current=records[selected]
  useEffect(()=>{
    if(!publicDemo) return
    fetch('/api/records').then(async response=>{
      const result=await response.json()
      if(!response.ok) throw Error(result.error||'Unable to load public demo history.')
      if(!Array.isArray(result.records)) throw Error('The public demo returned an invalid history.')
      setData({mode:'Public demo · offline matching',records:result.records})
      select(result.records.length-1)
    }).catch(error=>setError(error instanceof Error?error.message:'Unable to load public demo history.'))
  },[])
  const visible=records.map((r,i)=>({r,i})).reverse().filter(({r})=>
    (filter==='All'||(r.outcome||'open')===filter)&&(r.id+' '+r.incident).toLowerCase().includes(query.toLowerCase()))
  function choose(i:number,section:string){
    setFilter('All');setQuery('');select(i)
    requestAnimationFrame(()=>go(section))
  }
  function done(result:{records:Ticket[],id:string}){
    setData({mode,records:result.records})
    choose(result.records.findIndex(r=>r.id===result.id),'detail')
  }
  async function load(file?:File){
    if(!file) return
    try{
      const rows=JSON.parse(await file.text())
      if(!Array.isArray(rows)||!rows.every(r=>r&&['id','time','incident','advice'].every(k=>typeof r[k]==='string')&&
        Array.isArray(r.evidence)&&r.evidence.every((v:unknown)=>typeof v==='string')&&
        [r.record,r.outcome].every(v=>v===undefined||typeof v==='string'))) throw Error()
      setData({records:rows,mode:'Imported snapshot'})
      setFilter('All');setQuery('');select(rows.length-1);setError('');go('review')
    }catch{setError('Choose a valid cloud.json or offline.json from the solo folder.')}
  }
  const latest=records.map(r=>r.evidence.length>0).lastIndexOf(true)
  return <>
    <header><a href="#home" className="brand"><svg width="34" height="34" viewBox="0 0 36 36" fill="none" stroke="currentColor" strokeWidth="3"><path d="M18 3 33 11 18 19 3 11Z M3 18l15 8 15-8M3 25l15 8 15-8"/></svg>OpsMemory AI</a>
    <button onClick={()=>go('review')}>Incident history ↘</button></header>
    <div id="home"><Hero trustBadge={{text:mode+'  ·  Synthetic incidents',icons:['✦']}}
      headline={{line1:'Incident response',line2:'with memory'}}
      subtitle="Review what failed, find earlier fixes and see which checks the AI suggests for the next incident."
      buttons={{primary:{text:'Review incidents ↓',onClick:()=>go('review')},
        secondary:live&&latest<0?{text:'New incident',onClick:()=>document.querySelector<HTMLButtonElement>('main .action')?.click()}:latest>=0?{text:'View recalled evidence',onClick:()=>choose(latest,'evidence')}:
        {text:'Load report',onClick:()=>document.getElementById('file')?.click()}}}/></div>
    <main id="review">
      <div className="row"><div><small>OPSMEMORY / {mode}</small><h2>Incident review</h2></div>
        {live?<IncidentForm cloud={mode==='Hindsight Cloud'} publicDemo={publicDemo} done={done}/>:<label className="upload">Load report<input type="file" id="file" accept=".json" onChange={e=>load(e.target.files?.[0])}/></label>}
      </div>
      {error&&<p role="alert">{error}</p>}
      <div className="controls">
        {['All','open','resolved','failed','partial'].map(f=>{
          const n=f==='All'?records.length:records.filter(r=>(r.outcome||'open')===f).length
          return (n||f==='All')?<button key={f} aria-pressed={filter===f} onClick={()=>setFilter(f)}>{f} · {n}</button>:null})}
        <input type="search" placeholder="Search by ID or symptom" aria-label="Search incidents" value={query} onChange={e=>setQuery(e.target.value)}/>
      </div>
      <div className="workspace">
        <nav aria-label="Incidents">{visible.map(({r,i})=>
          <button key={r.id} aria-pressed={selected===i} onClick={()=>choose(i,'detail')}>
            <div className="row"><small>{r.id}</small><span className={'status '+(r.outcome||'open')}>{r.outcome||'open'}</span></div>
            <p>{r.incident}</p><small>{r.time} · {r.evidence.length} recalled</small>
          </button>)}
          {!visible.length&&<p>{records.length?'No matching incidents.':live?'Choose New incident to get started.':'Load solo/cloud.json to see your saved analysis.'}</p>}
        </nav>
        {current&&visible.some(v=>v.i===selected)?<article id="detail">
          <div className="row"><small>{current.id} / {current.time}</small><span className={'status '+(current.outcome||'open')}>{current.outcome||'open'}</span></div>
          <h2>{current.incident}</h2>
          {live&&!current.record&&<IncidentForm key={current.id} ticket={current.id} cloud={mode==='Hindsight Cloud'} publicDemo={publicDemo} done={done}/>}
          {current.record&&<aside><h3>Engineer report</h3>{current.record}</aside>}
          <section id="evidence"><h3>Recalled evidence · {current.evidence.length}</h3>
            {!current.evidence.length&&<p>No matching memory was returned during this analysis.</p>}
            {records.slice(0,selected).map((r,i)=>current.evidence.some(e=>e.includes(r.id))?
              <button className="previous" key={r.id} onClick={()=>choose(i,'detail')}>Earlier incident · {r.id} ↗<br/>{r.incident}</button>:null)}
            {current.evidence.map((e,i)=>{
              const [src,...parts]=e.split(' · ')
              return <details key={current.id+i} open={i===0}><summary>{(parts.join(' · ')||src).split(' | ')[0]}</summary>
                {parts.length>0&&<><p>{parts.join(' · ').split(' | ').slice(1).join(' · ')}</p><small>Source {src}</small></>}</details>
            })}
          </section>
          <small>AI SUGGESTIONS · VERIFY BEFORE ACTING</small><Prose text={current.advice}/>
        </article>:<p>{visible.length?'Choose an incident to review its evidence.':''}</p>}
      </div><footer><span>{live?'Local dashboard · Synthetic incidents':'Saved snapshot · Reload after terminal changes'}</span><a href="#home">Back to top ↑</a></footer>
    </main>
  </>
}
createRoot(document.getElementById('root')!).render(<App/>)
