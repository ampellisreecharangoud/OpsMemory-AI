import React,{useRef,useState} from 'react'

export function IncidentForm({ticket,cloud,done}:{ticket?:string,cloud:boolean,done:(result:any)=>void}){
  const dialog=useRef<HTMLDialogElement>(null)
  const [busy,setBusy]=useState(false)
  const [error,setError]=useState('')
  async function submit(event:React.FormEvent<HTMLFormElement>){
    event.preventDefault()
    const form=event.currentTarget
    const fields=new FormData(form)
    setBusy(true);setError('')
    try{
      const response=await fetch(ticket?'/outcome':'/analyse',{
        method:'POST',headers:{'Content-Type':'application/json'},
        body:JSON.stringify({...Object.fromEntries(fields),ticket,confirm:fields.has('confirm')})
      })
      const result=await response.json()
      if(!response.ok){setError(result.error||'Request failed.');return}
      form.reset();dialog.current?.close();done(result)
    }catch{setError('Cannot reach the local server. Check the terminal and reload before retrying.')}
    finally{setBusy(false)}
  }
  return <>
    <button className="action" onClick={()=>{setError('');dialog.current?.showModal()}}>{ticket?'Record outcome':'+ New incident'}</button>
    <dialog ref={dialog} aria-label={ticket?'Record outcome':'New incident'} onCancel={e=>{if(busy)e.preventDefault()}}>
      <form onSubmit={submit}>
        <small>{ticket||'OPSMEMORY AI'} · {cloud?'Hindsight Cloud':'Offline'}</small>
        <h2>{ticket?'Record outcome':'New incident'}</h2>
        <p>Synthetic data only. {cloud?'Your submission goes to Hindsight Cloud and may use credits.':'This stays on your Mac. Offline mode uses keyword matching.'}</p>
        {ticket?<>
          <label>Cause<textarea name="cause" maxLength={1000} required placeholder="What did you verify? Enter unknown if unclear."/></label>
          <label>Action and result<textarea name="fix" maxLength={1000} required placeholder="What did you try and how did you test it?"/></label>
          <label>Outcome<select name="outcome" required defaultValue=""><option value="" disabled>Select an outcome</option>
            <option value="resolved">Resolved</option><option value="partial">Partial</option><option value="failed">Failed</option>
          </select></label>
          <label><input type="checkbox" name="confirm" required/> I confirm this record is ready to save.</label>
        </>:<label>Incident description<textarea name="incident" maxLength={2000} rows={5} required placeholder="Include the service, environment, symptoms and when they started."/></label>}
        {error&&<p role="alert">{error}</p>}
        <div className="row"><button type="button" disabled={busy} onClick={()=>dialog.current?.close()}>Cancel</button>
          <button className="action" disabled={busy}>{busy?'Working…':ticket?'Save outcome':'Analyse incident'}</button></div>
      </form>
    </dialog>
  </>
}
