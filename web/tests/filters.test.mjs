import test from 'node:test'
import assert from 'node:assert/strict'
import { availablePatches, weaponScope, viewOptions, openingScope, filterOptions, initial, queryFor, supporting, utcTime, switchCompetition } from '../src/data.ts'

const first = {competition:'League', team_id:'a', map:'Haven', side:'defender', series_id:'1',
  version:'A', composition:'Duo', player_id:'p1', agent:'omen', ability:'smoke', round_numbers:[2, 10]}
const rows = [first, {...first, ability:null, round_numbers:[3]},
  {...first, player_id:'p2', agent:'sage', ability:'slow'},
  {...first, series_id:'2', version:'B', composition:null, agent:'jett', ability:'dash', round_numbers:[1]}]
const scope = initial(rows)

test('match filters clear only incompatible selections and retain rounds without casts', () => {
  const {selection, choices} = filterOptions(rows, {...scope, series_id:'1', version:'B', player_id:'p1', agent:'jett', ability:'dash', round_no:'1'})
  assert.deepEqual(selection, {...scope, series_id:'1', player_id:'p1'})
  assert.deepEqual(choices.version, ['A'])
  assert.deepEqual(choices.round_no, ['2','3','10'])
  assert.deepEqual(choices.agent, ['omen'])
  assert.deepEqual(choices.ability, ['smoke'])
  assert.deepEqual(filterOptions(rows, {...selection, round_no:'3'}).choices.ability, [])
})

test('changing player drops stale agent and ability without changing weapon or thresholds', () => {
  const draft = {...scope, player_id:'p2', agent:'omen', ability:'smoke', weapon:'Odin', minimum:'6'}
  const {selection, choices} = filterOptions(rows, draft)
  assert.deepEqual(selection, {...scope, player_id:'p2', weapon:'Odin', minimum:'6'})
  assert.deepEqual(choices.agent, ['sage'])
  assert.equal(draft.agent, 'omen')
})

test('competition keeps a supported context and otherwise chooses a real match', () => {
  const other = {...first, competition:'Other', map:'Ascent', team_id:'b', side:'attacker'}
  const own = {...first, own:true, team_id:'c9', competition:'Other'}
  assert.deepEqual(switchCompetition([first, other, own], {...scope, team_id:'c9', player_id:'old'}, 'Other'), initial([own]))
  assert.deepEqual(switchCompetition([first, other, own], scope, 'Other'), initial([other]))
})

test('empty fields and edit order do not change the scout request', () => {
  assert.equal(queryFor({...scope, player_id:'p1', agent:'omen'}), queryFor({...scope, agent:'omen', ability:'', player_id:'p1'}))
  assert.notEqual(queryFor(scope), queryFor({...scope, weapon:'Odin'}))
})

test('matching event IDs from other sessions do not enter supporting rounds', () => {
  const event = {series_id:'1', session:1, event_id:'cast'}
  assert.deepEqual(supporting([event,{...event,session:2}], {refs:[['1',1,'cast']]}), [event])
})

test('UTC timestamps keep milliseconds and never truncate the offset', () => {
  assert.equal(utcTime('2026-01-04T16:02:05+00:00'), '16:02:05.000')
  assert.equal(utcTime('2026-01-04T21:02:05.321+05:00'), '16:02:05.321')
})

test('weapon options contain only covered combinations and recover from an empty map', () => {
  const odin = {...first, map:'Ascent', side:'attacker', weapon:'Odin', ability:null}
  const operator = {...first, weapon:'Operator', ability:null}
  const catalog = {options:rows, weaponOptions:[odin,operator]}
  const next = weaponScope(catalog, {...scope, ability:'smoke',player_id:'stale'}, 'Odin')
  assert.deepEqual(next, {...scope,map:'Ascent',side:'attacker',weapon:'Odin'})
  assert.deepEqual(viewOptions(catalog,true,'Odin'),[odin])
  assert.equal(viewOptions(catalog,false,'Odin'), rows)
  assert.deepEqual(weaponScope(catalog,next,'Operator'),scope)
  assert.equal(openingScope(catalog,{series_id:'1',casts:0}).weapon,true)
})

test('patch choices stay in place and respect the other active filters', () => {
  const versions = [...rows, {...first,version:'13.2'}, {...first,version:'13.10'}]
  const choices = availablePatches(versions, scope)
  assert.deepEqual(choices, ['B','A','13.10','13.2'])
  for (const version of choices) {
    assert.deepEqual(availablePatches(versions, {...scope,version}), choices)
    assert.equal(filterOptions(versions, {...scope,version}).selection.version, version)
  }
  for (const filter of [{series_id:'1'}, {round_no:'2'}, {player_id:'p2'}, {ability:'slow'}, {agent:'sage'}, {composition:'Duo'}]) {
    assert.deepEqual(availablePatches(rows, {...scope,...filter}), ['A'])
  }
  assert.deepEqual(filterOptions(rows, {...scope,version:''}).selection, scope)
  assert.deepEqual(availablePatches([], scope), [])
})
