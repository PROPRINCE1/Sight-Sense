import { useState } from 'react'
import { Observation } from './data'
import { mapPoint, minimap, orient } from './maps'

export function CastMap({map, event}: {map: string; event: Observation}) {
  const [failed, setFailed] = useState(false)
  const arena = !failed && minimap(map, [event])
  const cast = arena && mapPoint(arena, event.x, event.y)
  const landing = arena && mapPoint(arena, event.landing_x_cm, event.landing_y_cm)
  const recorded = event.landing_x_cm != null && event.landing_y_cm != null
  const visible = arena && (cast || landing)
  return <figure className="cast-detail">
    <figcaption>{map} · Patch {event.version}</figcaption>
    {visible && <svg className="cast-map" viewBox="-16 -16 544 544" role="img"
      aria-label={`${map}, ${event.agent} ${event.ability}. ${cast ? 'Caster marked by a white circle.' : ''} ${landing ? 'Landing marked by a mint diamond.' : ''}`}>
      <image href={arena.url} width="512" height="512" transform={`rotate(${arena.rotate} 256 256)`}
        onError={() => setFailed(true)}/>
      {arena.sites.map(([u,v],i) => {
        const [x,y] = orient(arena,u,v)
        return <text className="site" key={i} x={x} y={y} fontSize="23">{'ABC'[i]}</text>
      })}
      {cast && <circle cx={cast[0]} cy={cast[1]} r="8" fill="white" stroke="#100f20" strokeWidth="3"/>}
      {landing && <g transform={`translate(${landing[0]},${landing[1]})`} fill="none">
        <path d="M0 -15 15 0 0 15 -15 0Z" stroke="#08121c" strokeWidth="8"/>
        <path d="M0 -15 15 0 0 15 -15 0Z" stroke="var(--mint)" strokeWidth="4"/>
      </g>}
    </svg>}
    <div className="cast-legend">
      {cast && <span><i className="dot-key"/>Caster</span>}
      {landing && <span><i className="landing-key"/>Landing from CSV</span>}
      {!recorded && <span>Landing not recorded</span>}
    </div>
    {!visible && <small>{event.x == null && !recorded ? 'No positions recorded.' : 'Map unavailable for these coordinates or patch.'}</small>}
    {!cast && event.x != null && <small>Caster · {event.x}, {event.y} cm</small>}
    {!landing && recorded && <small>Landing from CSV · {event.landing_x_cm}, {event.landing_y_cm} cm</small>}
  </figure>
}
