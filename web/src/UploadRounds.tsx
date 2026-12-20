import {useRef, useState, type FormEvent} from 'react'
import {ArrowDownToLine, FileUp, LoaderCircle, X} from 'lucide-react'
import type {ImportResult} from './data'

export function UploadRounds({onImport}: {onImport: (result: ImportResult) => void}) {
  const dialog = useRef<HTMLDialogElement>(null)
  const [grid, setGrid] = useState(false)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  async function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault()
    if (busy) return
    const form = new FormData(e.currentTarget)
    const file = form.get('primary') as File
    const extra = form.get('supplement') as File | null
    const query = new URLSearchParams()
    setError('')
    if (grid) {
      const id = /^events_([0-9]+)_grid\.jsonl\.zst$/.exec(file.name)?.[1]
      if (!id) return setError('Choose a file named events_<series ID>_grid.jsonl.zst.')
      if (extra?.name && extra.name !== `${id}.jsonl.zst`) return setError('The supplement must match the series ID.')
      query.set('series', id)
      query.set('feed_bytes', String(file.size))
    }
    const body = new Blob(extra?.size ? [file,extra] : [file], {type:'application/octet-stream'})
    const max = grid ? 24 : 4
    if (!file.size || body.size > max * 1024 * 1024) return setError(`Choose a nonempty upload up to ${max} MB.`)
    setBusy(true)
    try {
      const response = await fetch('/api/import?' + query, {method:'POST', headers:{'X-Sight-Sense-Upload':'1'}, body})
      if (response.status === 503) throw new Error('Check the Railway service and set SIGHT_SENSE_PASSWORD before uploading.')
      if (response.status === 401) throw new Error('Sign in and retry the upload.')
      if (response.status === 403) throw new Error('Upload blocked. Check the website origin and Railway domain.')
      if (response.status === 409) throw new Error('Another import is in progress. Try again shortly.')
      if (!response.headers.get('Content-Type')?.includes('application/json')) throw new Error(`Upload failed (HTTP ${response.status}). Check the API route and upload size.`)
      const result = await response.json()
      if (!response.ok) throw new Error(result.error || 'Unable to import the file.')
      dialog.current?.close()
      onImport(result)
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : 'Check the connection to the local server.')
    } finally {
      setBusy(false)
    }
  }

  return <>
    <button className="upload-trigger" aria-label="Upload rounds" title="Upload rounds" aria-haspopup="dialog"
      onClick={() => {setError(''); dialog.current?.showModal()}}><FileUp/><span>Upload rounds</span></button>
    <dialog className="upload" ref={dialog} aria-labelledby="upload-title" onCancel={e => {if (busy) e.preventDefault()}}>
      <button type="button" className="close" aria-label="Close upload" disabled={busy} onClick={() => dialog.current?.close()}><X/></button>
      <h2 id="upload-title">Upload rounds</h2>
      <p className="note">Files go to the dashboard server. Each upload adds a new series. Existing series are protected.</p>
      <div className="switch">{['Round CSV','GRID series'].map((label,i) =>
        <button key={label} disabled={busy} aria-pressed={grid === !!i} onClick={() => {setGrid(!!i); setError('')}}>{label}</button>)}</div>
      <form key={String(grid)} onSubmit={submit}>
        {grid ? <>
          <p>Choose an authorized feed listed in your local VALORANT index. Add the matching supplement for caster positions.</p>
          <label>Event feed<input required disabled={busy} type="file" name="primary" accept=".zst"/></label>
          <label>Ability supplement · optional<input disabled={busy} type="file" name="supplement" accept=".zst"/></label>
        </> : <>
          <a href="/rounds.csv" download="rounds.csv" className="quiet"><ArrowDownToLine/>Download CSV template</a>
          <p>Use one row per observation. Give each series a new ID and include all observed player rounds.</p>
          <details><summary>Column guide and example</summary>
            <p>Use the same game ID for rounds on one map. Enter attacker or defender for side. Include the timestamp and time zone.</p>
            <p>For a cast, enter <b>cast</b> and the ability. For weapons use <b>holder</b> at freeze end, <b>damage</b>, <b>kill</b> or <b>opening_kill</b> with the weapon. Use <b>roster</b> with a blank item for an observed player without events.</p>
            <p>Supported weapons include Vandal, Phantom, Operator, Odin, Guardian, Bulldog, Outlaw, Marshal, Spectre, Stinger, Judge, Bucky, Classic, Ghost, Shorty, Sheriff and Frenzy.</p>
            <p>Use game coordinates in centimetres. On cast rows, enter the caster in x_cm and y_cm. Add landing_x_cm and landing_y_cm only for an observed landing. Leave unknown pairs blank. Example cast</p>
            <code>practice-1,1,3,Ascent,13.05,Blue,defender,Alex,Jett,2026-01-01T12:00:00Z,cast,cloudburst,1250,-3750,600,-4800</code>
          </details>
          <label>Round data<input required disabled={busy} type="file" name="primary" accept=".csv,text/csv"/></label>
        </>}
        {error && <p role="alert">{error}</p>}
        <footer><small>{grid ? '24 MB combined' : 'UTF-8 · 4 MB max'}</small>
          <button className="export" type="submit" disabled={busy}>{busy ? <><LoaderCircle/>Importing…</> : 'Import rounds'}</button></footer>
      </form>
    </dialog>
  </>
}
