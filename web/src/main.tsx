import { useMemo, useRef, useState } from 'react'
import { createRoot } from 'react-dom/client'
import { ArrowDownToLine, ArrowUpRight, ChevronDown, ChevronRight, CircleHelp,
  Database, FileSearch, Info, Layers, ScanEye, Shield, Swords, X } from 'lucide-react'
import { Catalog, Finding, ImportResult, Observation, Option, Scout, Selection, availablePatches, cellLabel, filterOptions, initial, pretty, queryFor, supporting, utcTime, useData, openingScope, viewOptions, weaponsFor, weaponScope } from './data'
import { AgentArtwork, AgentPortrait } from './AgentPortrait'
import { AppliedFilters, Filters } from './Filters'
import { scenery } from './maps'
import { Plot } from './Plot'
import { CastMap } from './CastMap'
import { UploadRounds } from './UploadRounds'
import { Tour } from './Tour'
import '@fontsource-variable/inter/index.css'
import '@fontsource/barlow-condensed/latin-700.css'
import './style.css'

function Brand() {
  return <div className="brand"><svg viewBox="0 0 42 36" aria-hidden="true">
    <path fill="currentColor" d="M0 18 14 4h20l-5 5H16L7 18l6 6-4 4zm42 0L28 32H8l5-5h13l9-9-6-6 4-4z"/>
    <circle cx="21" cy="18" r="6" fill="currentColor"/></svg>Sight <span>Sense</span></div>
}

function LoadingBoard({map}: {map?: string}) {
  return <div className="workspace skeleton" role="status">
    <div className="plot panel">
      <div className="plot-tools"><i className="bone"/><i className="bone short"/></div>
      <div className="field"><div className="surface scan">
        <div className="radar" aria-hidden="true"><ScanEye/></div>
        <strong>{map ? `Loading ${map} rounds…` : 'Opening match library…'}</strong>
      </div></div>
      <div className="plot-tools"><i className="bone"/><i className="bone short"/></div>
    </div>
    <div className="insights" aria-hidden="true">
      <div className="panel lead">
        <div className="title"><i className="bone"/><i className="bone short"/></div>
        <div className="skeleton-body"><i className="bone banner"/><i className="bone"/>
          <i className="bone short"/><i className="bone"/></div>
      </div>
      <div className="panel alternatives skeleton-body"><i className="bone short"/><i className="bone"/><i className="bone"/></div>
    </div>
  </div>
}

function matchKey(row: Selection | Option) {
  return JSON.stringify([row.team_id, row.map])
}

function Workspace({catalog, uploaded, onImport}: {catalog: Catalog; uploaded?: ImportResult; onImport: (result: ImportResult) => void}) {
  const [start] = useState(() => openingScope(catalog, uploaded))
  const [scope, setScope] = useState<Selection>(start.scope)
  const [notice, setNotice] = useState(uploaded)
  const [tour, setTour] = useState(false)
  const help = useRef<HTMLButtonElement>(null)
  const [weapon, setWeapon] = useState(start.weapon)
  const [active, setActive] = useState('')
  const [inspected, inspect] = useState<Observation>()
  const weaponNames = useMemo(() => weaponsFor(catalog, scope.competition), [catalog,scope.competition])
  const competition = useMemo(() => viewOptions(catalog,weapon,scope.weapon).filter(o => o.competition === scope.competition),
    [catalog, weapon, scope.weapon, scope.competition])
  const matches = useMemo(() => new Map(competition.map(o => [matchKey(o), o])), [competition])
  const arena = competition.filter(o => o.team_id === scope.team_id && o.map === scope.map)
  const relevant = arena.filter(o => o.side === scope.side)
  const patches = availablePatches(relevant, scope)
  const {own, team_name} = arena[0]
  const query = queryFor(scope)
  const {data, error} = useData<Scout>('/api/scout?' + query)
  const finding = data?.findings.find(f => f.id === active) ?? data?.findings[0]
  const exportQuery = new URLSearchParams({...scope, view: weapon ? 'weapons' : 'utility', finding: finding?.id ?? '', snapshot: data?.snapshot ?? ''})
  function changeView(showWeapons: boolean) {
    if (showWeapons === weapon) return
    setScope(showWeapons ? weaponScope(catalog, scope) : filterOptions(catalog.options,scope).selection)
    setWeapon(showWeapons); setActive(''); inspect(undefined)
  }
  function commit(next: Selection) {
    const {selection} = filterOptions(viewOptions(catalog, weapon, next.weapon), next)
    if (queryFor(selection) === query) return
    setScope(selection); setActive(''); inspect(undefined)
  }
  function pickMatch(key: string) {
    const next = matches.get(key)!
    const rows = competition.filter(o => o.team_id === next.team_id && o.map === next.map)
    const sameSide = rows.filter(o => o.side === scope.side)
    const context = initial(sameSide.length ? sameSide : rows)
    commit(next.team_id === scope.team_id ? {...scope, map:context.map, side:context.side} : context)
  }
  const filters = {catalog, scope, weapon, commit}
  const scene = scenery(scope.map)
  return <>
    {scene && <div key={scene} className="scenery" aria-hidden="true" style={{backgroundImage:`url(${scene})`}}/>}
    <header><div className="wrap bar"><Brand/>
      <nav aria-label="Scouting view"><button aria-pressed={!weapon} onClick={() => changeView(false)}><Layers/>Utility</button>
        <button aria-pressed={weapon} disabled={!weaponNames.length} title={!weaponNames.length ? "No weapon records in this competition" : undefined} onClick={() => changeView(true)}><ScanEye/>Weapons</button></nav>
      {!catalog.synthetic && <UploadRounds onImport={onImport}/>}
      <button className="help" aria-label="Take a quick tour" ref={help} aria-haspopup="dialog" onClick={() => setTour(true)}><CircleHelp/><span>Tour</span></button>
      {data?.audit.length ? <a className="export" href={'/api/report?' + exportQuery} download><ArrowDownToLine/>Export brief</a> :
        <button className="export" disabled><ArrowDownToLine/>Export brief</button>}
    </div></header>
    <main className="wrap">
      {notice && <div className="import-notice" role="status">
        Imported {notice.rounds} rounds · {notice.casts} casts · {notice.weapons} weapon observations
        <button onClick={() => setNotice(undefined)} aria-label="Dismiss import confirmation"><X/></button>
      </div>}
      <section className="mast">
        <div className="context">
          <h1 className="match" aria-label={`${team_name} / ${pretty(scope.map)}`}>{team_name} <span>/</span> {pretty(scope.map)} <ChevronDown/>
            <select aria-label="Team and map" value={matchKey(scope)} onChange={e => pickMatch(e.target.value)}>
              {[...matches].map(([key, o]) => <option key={key} value={key}>{o.team_name} / {pretty(o.map)}{o.own && ' · Self-scout'}</option>)}
            </select>
          </h1>
          <div className="sub">{own && 'Self-scout · '}{scope.competition}<span className="period">{data?.audit.length ? data.period : null}</span>
            {(data ? data.audit.some(row => row.audit.synthetic) : catalog.synthetic) && <span className="practice" style={{visibility:data ? 'visible' : 'hidden'}}><Info/>Synthetic practice data</span>}
          </div>
        </div>
        <div className="actions">
          {weapon && <label className="weapon-pick pick"><span>Weapon</span>
            <select aria-label="Active weapon" value={scope.weapon} onChange={e => commit(weaponScope(catalog, scope, e.target.value))}>
              {weaponNames.map(name => <option key={name}>{name}</option>)}
            </select><ChevronDown/></label>}
          <div className="switch side">{['defender','attacker'].map((v,i) => <button key={v} disabled={!arena.some(o => o.side === v)}
            aria-pressed={scope.side === v} onClick={() => commit({...scope, side:v})}>{i ? <Swords/> : <Shield/>}{i ? 'Attack' : 'Defense'}</button>)}</div>
          <Filters {...filters}/>
        </div>
      </section>
      {!!patches.length && <div className="patches" role="group" aria-label="Patch">
        <span>Patch</span>
        {['', ...patches].map(version => <button key={version} aria-pressed={(scope.version ?? '') === version}
          onClick={() => commit({...scope, version})}>{version || 'All'}</button>)}
      </div>}
      <AppliedFilters {...filters}/>
      <Tour open={tour} finish={() => {
        setTour(false); help.current?.focus(); help.current?.scrollIntoView({block:'nearest'})
      }}
        weapon={weapon} data={data} finding={!!finding}/>
      {error ? <div role="alert" className="panel blank">{error}</div> : !data ? <LoadingBoard map={pretty(scope.map)}/> :
        !data.audit.length ? <div className="panel blank">No matching rounds. <button className="more" onClick={() => commit(initial(relevant))}>Clear filters</button></div> : <>
          <div className="workspace">
            <Plot key={weapon ? 'weapon' : finding?.id ?? 'all'} map={pretty(scope.map)} side={scope.side === 'defender' ? 'Defense' : 'Attack'}
              weapon={weapon} size={Number(scope.size)} selected={weapon ? undefined : finding}
              events={weapon ? data.weapons : data.casts} onInspect={inspect}/>
            {weapon ? <Profile data={data} weapon={scope.weapon}/> : <Patterns data={data} selected={finding} select={setActive}/>}
          </div>
          <Evidence key={weapon ? 'weapon' : finding?.id} data={data} selected={finding} weapon={weapon} inspect={inspect}/>
          {!weapon && <Comparison data={data} side={scope.side}/>}
          {!weapon && <details className="usage panel"><summary>Ability breakdown · {data.counts.events} recorded casts</summary>
            <div className="scroll"><table><thead><tr><th>Ability</th><th>Type</th><th>Casts</th><th>Rounds</th><th>Located</th></tr></thead>
              <tbody>{data.usage.map(u => <tr key={u.ability} onClick={() => commit({...scope, ability:u.ability})}>
                <td><button>{pretty(u.ability)}<ArrowUpRight/></button></td><td>{u.type}</td><td>{u.casts}</td><td>{u.rounds}</td><td>{u.located}</td>
              </tr>)}</tbody></table></div></details>}
          <details className="audit"><summary><Database/>Coverage & import history</summary>
            {!weapon && <p>Usage includes casts without positions. Rounds with uncertain misses are excluded from the cell sample.</p>}
            <p>Local review only. Keep licensed reports outside version control and do not distribute them.</p>
            {data.audit.map(row => <details key={row.series_id}><summary>Series {row.series_id} · imported {row.imported_at}</summary><pre>{JSON.stringify(row.audit,null,2)}</pre></details>)}
          </details>
        </>}
      <footer className="credits">VALORANT artwork © Riot Games. Sight Sense is an independent project. Riot Games does not endorse or sponsor it.</footer>
      {inspected && <dialog aria-labelledby="event-title" ref={node => {if (node && !node.open) node.showModal()}} onClose={() => inspect(undefined)}>
        <button className="close" aria-label="Close source" onClick={() => inspect(undefined)}><X/></button>
        <AgentPortrait agent={inspected.agent} player={inspected.player_name}/>
        <h2 id="event-title">Round {inspected.round_no} · {pretty(inspected.ability ?? inspected.action!)}</h2>
        <p>Series {inspected.series_id} · {inspected.occurred_at.slice(0,10)} · {utcTime(inspected.occurred_at)} UTC</p>
        {inspected.ability && <CastMap map={pretty(scope.map)} event={inspected}/>}
        <details><summary>Source details</summary><dl>{Object.entries(inspected).map(([key,value]) => <div key={key}><dt>{pretty(key)}</dt><dd>{value ?? 'Unavailable'}</dd></div>)}</dl></details>
      </dialog>}
    </main>
  </>
}

function Patterns({data, selected, select}: {data: Scout; selected?: Finding; select: (id: string) => void}) {
  const [all, setAll] = useState(false)
  const lead = useRef<HTMLDivElement>(null)
  if (!selected) return <aside className="panel insights"><div className="title"><h2>Recurring casts</h2></div>
    <div className="blank">{data.casts.length ? 'No cell meets the minimum hit rounds in the earlier matches.' : 'No casts recorded for this selection.'}</div></aside>
  const others = data.findings.filter(f => f.id !== selected.id)
  return <aside className="insights">
    <div className="panel lead" ref={lead} tabIndex={-1}>
      <div className="title"><h2>Recurring cast</h2><span className="tag">{selected.status}</span></div>
      <div className="observation" key={selected.id}>
        <AgentPortrait agent={selected.agent} player={selected.player_name} ability={selected.ability}/>
        <div className="frequency"><strong>{selected.hits}<span> / {selected.eligible}</span></strong>rounds with this cast in the selected area</div>
        <div className="meter"><span style={{width:`${100 * selected.hits / selected.eligible}%`}}/></div>
        <p>{selected.refs.length} casts · {selected.series} supporting series</p>
        <details><summary>Sample details</summary><p>{cellLabel(selected)}. {selected.excluded} excluded rounds. {selected.comparison}</p></details>
        <p className="vod"><b>VOD check</b> {selected.response[1]}</p>
      </div>
    </div>
    {others.length > 0 && <div className="panel alternatives">
      <div className="title"><h2>Other findings</h2>{others.length > 2 &&
        <button className="quiet" aria-expanded={all} onClick={() => setAll(!all)}>{all ? 'Show less' : 'View all'}<ChevronDown/></button>}</div>
      <div className="ranked">{(all ? others : others.slice(0,2)).map(f => <button className="finding" key={f.id} onClick={() => {
        select(f.id); lead.current?.focus()
      }}>
        <AgentPortrait agent={f.agent} player={f.player_name} ability={f.ability}/>
        <span className="ratio">{f.hits} / {f.eligible}<small>{cellLabel(f)}</small></span><ChevronRight/>
      </button>)}</div>
    </div>}
  </aside>
}

function Profile({data, weapon}: {data: Scout; weapon: string}) {
  return <aside className="panel insights"><div className="title"><h2>{weapon} profile</h2><span>Holder share</span></div>
    {data.profile.length === 0 && <div className="blank">No {weapon} observations recorded for this selection.</div>}
    {[...data.profile].sort((a,b) => b.holder_rounds - a.holder_rounds || b.kills - a.kills).map((p,i) => <div className="holder" key={i}>
      <div><AgentPortrait agent={p.agent} player={p.player_name}/><strong>{p.holder_share == null ? 'Unavailable' : `${p.holder_rounds} / ${p.team_holder_rounds}`}</strong></div>
      {p.holder_share != null && <span className="meter" aria-hidden="true"><span style={{width:`${p.holder_share * 100}%`}}/></span>}
      <small>{p.observed_rounds} {p.observed_rounds === 1 ? 'round' : 'rounds'} · {p.damage_events} damage events · {p.kills} kills · {p.opening_kills} opening</small>
    </div>)}
    {!!data.profile.length && <p className="note">Share counts teammates holding this weapon at freeze end across rounds. Opening kills are included in kills.</p>}
  </aside>
}

function Comparison({data, side}: {data: Scout; side: string}) {
  return <div className="comparison"><b>Rounds with utility</b>{['defender','attacker'].map(s => {
    const counts = s === side ? data.counts : data.other
    return <span key={s}>{pretty(s)} · {counts.eligible ? `${counts.hits}/${counts.eligible} rounds · ${counts.events} casts` : 'Unavailable'}</span>
  })}<small>{data.counts.series} series · {data.counts.excluded} uncovered rounds</small></div>
}

function Evidence({data, selected, weapon, inspect}: {data: Scout; selected?: Finding; weapon: boolean; inspect: (e:Observation)=>void}) {
  const [all, setAll] = useState(false)
  const [limit, setLimit] = useState(12)
  const events = weapon ? data.weapons : supporting(data.casts, all ? undefined : selected)
  const groups = new Map<string, Observation[]>()
  for (const e of events) {
    const key = JSON.stringify([e.series_id,e.session,e.game_id,e.round_id])
    if (!groups.has(key)) groups.set(key,[])
    groups.get(key)!.push(e)
  }
  const rounds = [...groups]
  const peak = rounds.reduce((n,[,rows]) => Math.max(n,rows.length),1)
  return <details className="panel evidence"><summary><FileSearch/>{!weapon && selected ? 'Supporting rounds' : 'Round history'} · {rounds.length}</summary>
    {!weapon && selected && <div className="switch"><button aria-pressed={!all} onClick={() => {setAll(false); setLimit(12)}}>Selected area</button>
      <button aria-pressed={all} onClick={() => {setAll(true); setLimit(12)}}>All casts</button></div>}
    {!events.length ? <p className="blank">No matching events.</p> : <>
      <p className="note">{events.length} {weapon ? 'observations' : 'casts'} · Bar length shows the number in each round. Select a round for timestamps.</p>
      <div className="rounds">{rounds.slice(0,limit).map(([key,rows]) => {
        const first = rows[0]
        return <details key={key} className="round">
          <summary><strong>R{first.round_no}</strong>
            <span>{first.occurred_at.slice(0,10)}<small>Series {first.series_id}</small></span>
            <span className="meter"><span style={{width:`${100*rows.length/peak}%`}}/></span>
            <b>{rows.length}</b><ChevronDown/></summary>
          {rows.map((e,i) => <button key={i} onClick={() => inspect(e)}>
            <AgentPortrait agent={e.agent} player={e.player_name} ability={e.action ?? e.ability}/>
            <small>{utcTime(e.occurred_at)} UTC{e.x == null && ' · Unlocated'}</small><ArrowUpRight/>
          </button>)}
        </details>
      })}</div>
      {rounds.length > limit && <button className="more" onClick={() => setLimit(limit+24)}>Show more rounds</button>}
    </>}
  </details>
}

function App() {
  const [uploaded,onImport] = useState<ImportResult>()
  const {data, error} = useData<Catalog>('/api/catalog' + (uploaded ? '?refresh=' + encodeURIComponent(uploaded.series_id) : ''))
  if (!data && !error) return <>
    <header><div className="wrap bar"><Brand/><i className="bone short"/></div></header>
    <main className="wrap">
      <div className="mast skeleton-mast" aria-hidden="true"><i className="bone"/><i className="bone short"/></div>
      <LoadingBoard/>
    </main>
  </>
  if (data?.options.length) return <AgentArtwork><Workspace catalog={data} uploaded={uploaded} onImport={onImport}/></AgentArtwork>
  return <main className="wrap empty"><Brand/>{error ? <p role="alert">{error}</p> : <>
    <h1>No matches imported</h1><p>Start with a round CSV or an authorized GRID series.</p>
    <UploadRounds onImport={onImport}/>
    <button className="export" onClick={() => location.reload()}>Reload workspace</button></>}</main>
}

createRoot(document.getElementById('root')!).render(<App/>)
