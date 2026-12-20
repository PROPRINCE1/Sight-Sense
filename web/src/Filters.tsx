import { useLayoutEffect, useRef, useState } from 'react'
import { ChevronDown, SlidersHorizontal, X } from 'lucide-react'
import { AgentPortrait } from './AgentPortrait'
import { Catalog, Option, Selection, filterOptions, initial, pretty, switchCompetition, viewOptions, weaponScope, weaponsFor } from './data'

type Props = {catalog: Catalog; scope: Selection; weapon: boolean; commit: (selection: Selection) => void}

function Pick({label, value = '', options, change, text = v => v, required}: {
  label: string; value: string; options: string[]; change: (v: string) => void; text?: (v: string) => string; required?: boolean
}) {
  return <label className="pick"><span>{label}</span>
    <select aria-label={label} value={value} disabled={!options.length} onChange={e => change(e.target.value)}>
      {!required && <option value="">{options.length ? 'All' : 'Unavailable'}</option>}
      {options.map(v => <option key={v} value={v}>{text(v)}</option>)}
    </select><ChevronDown/></label>
}

function context(rows: Option[], scope: Selection) {
  return rows.filter(o => o.competition === scope.competition && o.map === scope.map && o.side === scope.side)
}

const cellWidth = (v: string) => `${Number(v)/100} m`
const minimum = (v: string) => `${v}+ earlier hit rounds`

export function Filters({catalog, scope, weapon, commit}: Props) {
  const [open, setOpen] = useState(false)
  const trigger = useRef<HTMLButtonElement>(null)
  return <>
    <button ref={trigger} className="more filters-trigger" aria-haspopup="dialog" aria-expanded={open} onClick={() => setOpen(true)}>
      <SlidersHorizontal/>Filters</button>
    {open && <Drawer catalog={catalog} scope={scope} weapon={weapon} commit={commit} close={() => {
      setOpen(false); trigger.current?.focus()
    }}/>}
  </>
}

function Drawer({catalog, scope, weapon, commit, close}: Props & {close: () => void}) {
  const dialog = useRef<HTMLDialogElement>(null)
  useLayoutEffect(() => {dialog.current!.showModal()}, [])
  const [draft, setDraft] = useState(scope)
  const options = viewOptions(catalog, weapon, draft.weapon)
  const {selection, choices} = filterOptions(options, draft)
  const teams = options.filter(o => o.competition === selection.competition && o.side === selection.side)
  const maps = [...new Set(teams.filter(o => o.team_id === selection.team_id).map(o => o.map))]
  const rows = teams.filter(o => o.team_id === selection.team_id && o.map === selection.map)
  const teamNames = new Map(teams.map(o => [o.team_id, o.team_name + (o.own ? ' · Self-scout' : '')]))
  const pick = (key: string) => (value: string) => setDraft({...selection, [key]: value})
  const competitions = [...new Set((weapon ? catalog.weaponOptions : catalog.options).map(o => o.competition))]
  const abilities = Object.keys(catalog.abilities).filter(a => choices.ability.includes(a))
  return <dialog className="drawer" ref={dialog} aria-labelledby="filters-title" onClose={close}>
    <form onSubmit={e => {e.preventDefault(); commit(selection); dialog.current!.close()}}>
      <div className="drawer-heading">
        <h2 id="filters-title">Filters</h2>
        <button type="button" className="close" aria-label="Close filters" onClick={() => dialog.current!.close()}><X/></button>
        <div className="sub" aria-live="polite">{teamNames.get(selection.team_id)} / {pretty(selection.map)} · {selection.side === 'defender' ? 'Defense' : 'Attack'}</div>
      </div>
      <div className="drawer-body">
        <fieldset><legend>{weapon ? 'Weapons' : 'Utility'}</legend>
          <Pick label="Player" value={selection.player_id} options={choices.player_id} change={pick('player_id')}
            text={v => rows.find(o => o.player_id === v)?.player_name ?? v}/>
          <fieldset className="agents"><legend>Agent</legend>
            {['', ...choices.agent].map(agent => <label key={agent}>
              <input type="radio" name="agent" value={agent} checked={(selection.agent ?? '') === agent} onChange={() => pick('agent')(agent)}/>
              {agent ? <AgentPortrait agent={agent}/> : 'All agents'}
            </label>)}
          </fieldset>
          {weapon ? <Pick label="Weapon" value={selection.weapon} options={weaponsFor(catalog, selection.competition)} required
            change={v => setDraft(weaponScope(catalog, selection, v))}/> :
            <Pick label="Ability" value={selection.ability} options={abilities} change={pick('ability')}
              text={v => `${pretty(v)} · ${catalog.abilities[v]}`}/>}
        </fieldset>
        <fieldset><legend>Match filters</legend>
          <Pick label="Competition" value={selection.competition} options={competitions} required
            change={v => setDraft(weapon ? weaponScope(catalog, {...selection, competition:v}, selection.weapon)
              : switchCompetition(catalog.options, selection, v))}/>
          {teamNames.size > 1 && <Pick label="Team" value={selection.team_id} required
            options={[...teamNames.keys()]} text={v => teamNames.get(v)!} change={v => setDraft(initial(teams.filter(o => o.team_id === v)))}/>}
          <Pick label="Map" value={selection.map} options={maps} required change={pick('map')} text={pretty}/>
        </fieldset>
        <details open={!!(scope.series_id || scope.version || scope.round_no || scope.composition)}><summary>Series, patch & rounds</summary>
          <div className="pair">
            <Pick label="Series" value={selection.series_id} options={choices.series_id} change={pick('series_id')}
              text={v => rows.find(o => o.series_id === v)!.started_at.slice(0,10) + ' · ' + v}/>
            <Pick label="Patch" value={selection.version} options={choices.version} change={pick('version')}/>
          </div>
          <Pick label="Composition" value={selection.composition} options={choices.composition} change={pick('composition')} text={pretty}/>
          <Pick label="Round" value={selection.round_no} options={choices.round_no} change={pick('round_no')}/>
        </details>
        {!weapon && <details><summary>Advanced</summary><div className="pair">
          <Pick label="Cell width" value={selection.size} options={['250','500','750','1000']} required change={pick('size')} text={cellWidth}/>
          <Pick label="Minimum rounds" value={selection.minimum} options={['2','3','4','5','6','7','8','9','10']} required
            change={pick('minimum')} text={minimum}/>
        </div></details>}
      </div>
      <footer>
        <button type="button" className="quiet" onClick={() => setDraft(initial(context(viewOptions(catalog, weapon, scope.weapon), scope).filter(o => o.team_id === scope.team_id)))}>Reset</button>
        <button type="button" className="more" onClick={() => dialog.current!.close()}>Cancel</button>
        <button type="submit" className="export">Apply</button>
      </footer>
    </form>
  </dialog>
}

export function AppliedFilters({catalog, scope, weapon, commit}: Props) {
  const rows = context(viewOptions(catalog, weapon, scope.weapon), scope).filter(o => o.team_id === scope.team_id)
  const defaults = initial(rows)
  const labels: Record<string, string> = {
    player_id: `Player: ${rows.find(o => o.player_id === scope.player_id)?.player_name ?? scope.player_id}`,
    agent: `Agent: ${pretty(scope.agent ?? '')}`,
    ...(weapon ? {} : {ability: `Ability: ${pretty(scope.ability ?? '')}`, minimum: minimum(scope.minimum)}),
    series_id: `Series ${scope.series_id}`, composition: pretty(scope.composition ?? ''),
    round_no: `Round ${scope.round_no}`, ...(!weapon && {size: `Cell width: ${cellWidth(scope.size)}`})
  }
  const keys = Object.keys(labels).filter(k => scope[k] && scope[k] !== defaults[k])
  if (!keys.length) return null
  return <div className="chips" role="group" aria-label="Applied filters">
    {keys.map(key => <button key={key} aria-label={`Remove ${labels[key]}`} onClick={e => {
      const next = e.currentTarget.nextElementSibling ?? e.currentTarget.previousElementSibling ?? document.querySelector('.filters-trigger')
      if (next instanceof HTMLElement) next.focus()
      commit({...scope, [key]: defaults[key] ?? ''})
    }}>{labels[key]}<X/></button>)}
  </div>
}
