import { useEffect, useState } from 'react'

export type Option = {
  competition: string; team_name: string; team_id: string; own: boolean; map: string; side: string
  player_id: string; player_name: string; agent: string; ability: string | null; composition: string | null
  weapon?: string; series_id: string; started_at: string; version: string; round_numbers: number[]
}
export type Catalog = { synthetic?: boolean; options: Option[]; weaponOptions: Option[]; abilities: Record<string, string> }
export type Selection = Record<string, string>
export type Observation = {
  series_id: string; game_id: string; round_no: number; round_id: string; session: number
  occurred_at: string; player_name: string; agent: string; ability?: string; weapon?: string; action?: string
  landing_x_cm?: number | null; landing_y_cm?: number | null
  x: number | null; y: number | null; quality?: string; event_id: string; feed_line: number; envelope_id: string
  version: string; player_id: string; supplement_line?: number
}
export type Finding = {
  id: string; player_name: string; agent: string; ability: string; hits: number; eligible: number; series: number
  x0: number; y0: number; excluded: number; status: string; comparison: string; type: string
  refs: [string, number, string][]; response: [string, string]
}
type Counts = { events: number; hits: number; eligible: number; excluded: number; series: number; located: number }
type Holder = {
  player_name: string; agent: string; holder_rounds: number; team_holder_rounds: number; holder_share: number | null
  kills: number; opening_kills: number; damage_events: number; observed_rounds: number
}
export type Scout = {
  period: string; snapshot: string; counts: Counts; other: Counts; profile: Holder[]; findings: Finding[]
  usage: {ability: string; type: string; casts: number; rounds: number; located: number}[]
  casts: Observation[]; weapons: Observation[]; audit: {series_id: string; imported_at: string; audit: {synthetic?: boolean}}[]
}

export function useData<T>(url: string): {data?: T; error?: string} {
  const [result, setResult] = useState<{url: string; data?: T; error?: string}>()
  useEffect(() => {
    const controller = new AbortController()
    fetch(url, {signal: controller.signal}).then(async response => {
      if (response.status === 401) throw new Error('Sign in as scout with the dashboard password, then reload.')
      if (response.status === 403) throw new Error('The API rejected this host. Check the Railway public domain.')
      if (response.status === 503) throw new Error('API unavailable. Check the Railway service and SIGHT_SENSE_PASSWORD.')
      if (response.status === 400) throw new Error('Unable to load this selection. Check the imported database and filters.')
      if (!response.ok) throw new Error(`Request to ${url.split('?')[0]} failed (HTTP ${response.status}). Check the API route.`)
      if (!response.headers.get('content-type')?.includes('application/json')) {
        throw new Error('Expected JSON. Check the Vercel /api rewrite and the Railway URL.')
      }
      const data = await response.json()
      if (!controller.signal.aborted) setResult({url, data})
    }).catch(error => {
      if (!controller.signal.aborted) setResult({url, error: error.message})
    })
    return () => controller.abort()
  }, [url])
  return result?.url === url ? result : {}
}

export function pretty(value: string) {
  return value.replaceAll(/[-_]/g, ' ').replace(/\b\w/g, c => c.toUpperCase())
}

export function utcTime(value: string) {
  const date = new Date(value)
  if (!Number.isFinite(date.getTime())) return 'Unavailable'
  return date.toISOString().slice(11,23)
}

export function cellLabel(finding: Finding) {
  return `Cell (${finding.x0 / 100}, ${finding.y0 / 100}) m`
}

export function initial(rows: Option[]): Selection {
  const row = rows.find(r => !r.own && r.side === 'defender') ?? rows.find(r => !r.own) ?? rows[0]
  return {competition: row.competition, team_id: row.team_id, map: row.map, side: row.side,
          size: '500', minimum: '2', weapon: row.weapon ?? 'Operator'}
}

export type ImportResult = {series_id: string; rounds: number; casts: number; weapons: number}

export function viewOptions(catalog: Catalog, weapon: boolean, name: string) {
  return weapon ? catalog.weaponOptions.filter(o => o.weapon === name) : catalog.options
}

export function weaponsFor(catalog: Catalog, competition: string) {
  const rows = catalog.weaponOptions.filter(o => o.competition === competition)
  return [...new Set(rows.map(o => o.weapon!))].sort()
}

// Resolve only against rows with evidence, preferring the current team and map.
// filterOptions clears incompatible player, series and round refinements.
export function weaponScope(catalog: Catalog, scope: Selection, requested?: string): Selection {
  const league = catalog.weaponOptions.filter(o => o.competition === scope.competition)
  const named = requested ? league.filter(o => o.weapon === requested) : league
  const rows = named.length ? named : league
  if (!rows.length) return scope
  const team = rows.filter(o => o.team_id === scope.team_id)
  const map = team.filter(o => o.map === scope.map)
  const side = map.filter(o => o.side === scope.side)
  const choices = side.length ? side : map.length ? map : team.length ? team : rows
  const best = choices.find(o => o.weapon === scope.weapon) ?? choices.find(o => o.weapon === 'Vandal') ?? choices[0]
  const next = {...scope, team_id:best.team_id, map:best.map, side:best.side, weapon:best.weapon!}
  return filterOptions(rows.filter(o => o.weapon === best.weapon), next).selection
}

export function openingScope(catalog: Catalog, uploaded?: ImportResult) {
  const series = uploaded && catalog.options.filter(o => o.series_id === uploaded.series_id)
  if (!uploaded || !series?.length) return {scope: initial(catalog.options), weapon: false}
  const withWeapon = catalog.weaponOptions.filter(o => o.series_id === uploaded.series_id)
  const weapon = uploaded.casts === 0 && withWeapon.length > 0
  const casts = series.filter(o => o.ability)
  const scope = initial(weapon ? withWeapon : casts.length ? casts : series)
  return {scope:{...scope, series_id:uploaded.series_id}, weapon}
}

export function queryFor(scope: Selection) {
  const query = new URLSearchParams(Object.entries(scope).filter(([, value]) => value))
  query.sort()
  return query.toString()
}

export function switchCompetition(options: Option[], scope: Selection, competition: string) {
  const rows = options.filter(o => o.competition === competition)
  const team = rows.filter(o => o.team_id === scope.team_id)
  const arena = team.filter(o => o.map === scope.map)
  const side = arena.filter(o => o.side === scope.side)
  return initial(side.length ? side : arena.length ? arena : team.length ? team : rows)
}

export function filterOptions(options: Option[], scope: Selection) {
  const selection = {...scope}
  const choices: Record<string, string[]> = {}
  let rows = options.filter(o => o.competition === scope.competition && o.team_id === scope.team_id &&
    o.map === scope.map && o.side === scope.side)
  for (const key of ['series_id','version','composition','round_no','player_id','agent','ability'] as const) {
    const values = key === 'round_no' ? [...new Set(rows.flatMap(row => row.round_numbers))].sort((a,b) => a-b).map(String) :
      [...new Set(rows.map(row => row[key]).filter((v): v is string => !!v))]
    choices[key] = values
    const value = scope[key]
    if (!values.includes(value)) delete selection[key]
    else rows = rows.filter(row => key === 'round_no' ? row.round_numbers.includes(Number(value)) : row[key] === value)
  }
  return {selection, choices}
}

// Rows already belong to this competition, team, map, side and active weapon.
export function availablePatches(rows: Option[], scope: Selection) {
  const filters = ['series_id','composition','player_id','agent','ability'] as const
  const patches = new Set<string>()
  for (const row of rows) {
    if (!row.version || filters.some(key => scope[key] && row[key] !== scope[key])) continue
    if (scope.round_no && !row.round_numbers.includes(Number(scope.round_no))) continue
    patches.add(row.version)
  }
  return [...patches].sort((a,b) => b.localeCompare(a, 'en', {numeric:true}))
}

export function referenceKey(e: Observation) {
  return JSON.stringify([e.series_id, e.session, e.event_id])
}

export function supporting(events: Observation[], finding?: Finding) {
  if (!finding) return events
  const ids = new Set(finding.refs.map(ref => JSON.stringify(ref)))
  return events.filter(e => ids.has(referenceKey(e)))
}
