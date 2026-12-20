import { useMemo, useRef, useState, type PointerEvent } from 'react'
import { contourDensity } from 'd3-contour'
import { Crosshair, Eye, EyeOff, Minus, Plus, Scan, MapPinOff } from 'lucide-react'
import { Finding, Observation, pretty, referenceKey } from './data'

import { mapPoint, minimap, orient, projectWorld } from './maps'

type Props = {
  events: Observation[]; selected?: Finding; size: number; weapon: boolean; map: string; side: string
  onInspect: (event: Observation) => void
}
type Point = { x: number; y: number; event: Observation }
const colors = ['#27c7d8','#26dfb6','#a4ec69','#ffdb50','#ff853f','#ff4057']
type XY = [number, number]

function boundCenter([x,y]: XY, zoom: number): XY {
  const margin = 256 / zoom
  const clamp = (value: number) => Math.max(margin, Math.min(512-margin, value))
  return [clamp(x),clamp(y)]
}

function project(map: string, events: Observation[], cell: number, failed?: string) {
  const located = events.filter(e => Number.isFinite(e.x) && Number.isFinite(e.y))
  const match = minimap(map, events)
  const inFrame = match && match.url !== failed
    ? located.filter(e => mapPoint(match, e.x, e.y))
    : []
  const candidate = inFrame.length ? match : undefined
  const visible = candidate ? inFrame : located
  let scale: number
  let position: (x: number, y: number) => XY
  if (candidate) {
    scale = candidate.scale * 512
    position = (x,y) => projectWorld(candidate, x,y)
  } else {
    let l = Infinity, r = -Infinity, b = Infinity, t = -Infinity
    for (const {x,y} of located) {
      l = Math.min(l,x!); r = Math.max(r,x!); b = Math.min(b,y!); t = Math.max(t,y!)
    }
    scale = 430 / Math.max(cell*3, r-l+2*cell, t-b+2*cell)
    position = (x,y) => [256 + (x-(l+r)/2)*scale, 256 - (y-(t+b)/2)*scale]
  }
  const points = visible.map(event => {
    const [x,y] = position(event.x!,event.y!)
    return {x,y,event}
  })
  const levels = contourDensity<Point>().x(p => p.x).y(p => p.y).size([512,512])
    .bandwidth(11).cellSize(2).thresholds(12)(points)
  const paths = levels.map(level => level.coordinates.flatMap(polygon => polygon.map(ring =>
    'M' + ring.map(([a,b]) => `${a.toFixed(1)},${b.toFixed(1)}`).join('L') + 'Z')).join(' '))
  return {arena:candidate, position, points, paths, scale, outside:located.length-visible.length}
}

export function Plot({events, selected, size, weapon, map, side: teamSide, onInspect}: Props) {
  const [zoom, setZoom] = useState(1)
  const [hover, setHover] = useState<Point>()
  const [markers, setMarkers] = useState(true)
  const [failed, setFailed] = useState<string>()
  const {arena, position, points, paths, scale, outside} = useMemo(() => project(map, events, size, failed), [map,events,size,failed])
  const [center, setCenter] = useState<XY>()
  const [cx,cy] = selected ? position(selected.x0+size/2, selected.y0+size/2) : [256,256]
  const [fx,fy] = boundCenter(center ?? [cx,cy], zoom)
  const drag = useRef<{id: number; x: number; y: number; start: XY; pixels: number} | null>(null)
  const moved = useRef(false)
  const [dragging, setDragging] = useState(false)

  function startDrag(e: PointerEvent<SVGSVGElement>) {
    if (!e.isPrimary || e.button !== 0) return
    moved.current = false
    if (zoom === 1) return
    const matrix = e.currentTarget.getScreenCTM()
    if (!matrix) return
    // Capture on the original target so a stationary tap still inspects a dot.
    const target = e.target as Element
    target.setPointerCapture(e.pointerId)
    drag.current = {id:e.pointerId, x:e.clientX, y:e.clientY, start:[fx,fy], pixels:matrix.a * zoom}
  }

  function pan(e: PointerEvent<SVGSVGElement>) {
    const gesture = drag.current
    if (!gesture || gesture.id !== e.pointerId) return
    const x = e.clientX - gesture.x, y = e.clientY - gesture.y
    if (!moved.current && Math.hypot(x,y) < 5) return
    moved.current = true
    setDragging(true)
    setHover(undefined)
    setCenter(boundCenter([gesture.start[0] - x/gesture.pixels, gesture.start[1] - y/gesture.pixels], zoom))
  }

  function endDrag(e: PointerEvent<SVGSVGElement>) {
    if (drag.current?.id !== e.pointerId) return
    drag.current = null
    setDragging(false)
  }

  function reset() {
    setZoom(1)
    setCenter(undefined)
    setHover(undefined)
  }

  const dx = 256 - zoom*fx, dy = 256 - zoom*fy
  const side = size * scale
  const activeRefs = useMemo(() => new Set(selected?.refs.map(ref => JSON.stringify(ref))), [selected])
  const title = weapon ? 'Weapon positions' : 'Cast density'
  const mixed = events.some(e => e.version !== events[0].version)
  const dots = useMemo(() => markers && points.map((p,i) => {
    const active = activeRefs.has(referenceKey(p.event))
    return <circle key={i} cx={p.x} cy={p.y} r={(active ? 4.8 : 2.6) / zoom}
      fill={active ? 'var(--violet)' : '#fff'} stroke="#10101b" strokeWidth={1 / zoom}
      onMouseEnter={() => setHover(p)} onMouseLeave={() => setHover(undefined)}
      onClick={e => {e.stopPropagation(); setHover(undefined); onInspect(p.event)}}/>
  }), [markers, points, activeRefs, zoom, onInspect])
  return <section className="plot panel">
    <div className="plot-tools"><h2><Crosshair/>{map} <span> / </span> {title}</h2>
      {!!points.length && <button className="dots" aria-label="Event dots" title={markers ? 'Hide event dots' : 'Show event dots'}
        aria-pressed={markers} onClick={() => setMarkers(!markers)}>{markers ? <Eye/> : <EyeOff/>}<span>Dots</span></button>}
    </div>
    {!points.length ? <div className="blank"><MapPinOff/>{events.length ? 'No positions available for these observations.' : 'No positions recorded for this selection.'}</div> :
      <div className="field">
        <svg className={`surface${zoom > 1 ? ' zoomed' : ''}${dragging ? ' dragging' : ''}`}
          onPointerDown={startDrag} onPointerMove={pan} onPointerUp={endDrag}
          onPointerCancel={endDrag} onLostPointerCapture={endDrag} onDragStart={e => e.preventDefault()}
          onClickCapture={e => {
            if (moved.current) {
              e.stopPropagation()
              moved.current = false
            }
          }}
          viewBox="-12 -12 536 536" role="img" aria-label={`${map}, ${teamSide}. ${points.length} positions. ${arena ? 'Defense at top.' : 'Coordinate grid. X right, Y up.'}`}
          onMouseLeave={() => setHover(undefined)} onClick={event => {
            const p = new DOMPoint(event.clientX, event.clientY).matrixTransform(event.currentTarget.getScreenCTM()!.inverse())
            const next = Math.min(4, zoom+1)
            setCenter(boundCenter([(p.x-dx)/zoom,(p.y-dy)/zoom], next))
            setZoom(next)
          }}>
          <g transform={zoom === 1 ? undefined : `translate(${dx},${dy}) scale(${zoom})`}>
            {arena && <image href={arena.url} width="512" height="512" transform={`rotate(${arena.rotate} 256 256)`}
              onError={() => {setFailed(arena.url); reset()}}/>}
            {paths.map((path,i) => <path key={i} d={path} fillRule="evenodd"
              fill={colors[Math.round((colors.length-1)*i/Math.max(1,paths.length-1))]} fillOpacity={.37+.4*i/paths.length}/>)}
            {arena?.sites.map(([u,v],i) => {
              const [x,y] = orient(arena,u,v)
              return <text className="site" key={i} x={x} y={y} fontSize={21/zoom}>{'ABC'[i]}</text>
            })}
            {selected && <rect x={cx-side/2} y={cy-side/2} width={side} height={side} pointerEvents="none"
              stroke="var(--violet)" strokeWidth={2.5/zoom} fill="var(--violet)" fillOpacity=".16"/>}
            {dots}
            {hover && markers && <circle cx={hover.x} cy={hover.y} r={7/zoom} stroke="var(--mint)"
              strokeWidth={1.6/zoom} pointerEvents="none" fill="none"/>}
          </g>
        </svg>
        <span className="orientation">{arena ? `↑ Defense · ${arena.patch}` : 'Grid · X → Y ↑'}{zoom > 1 && ' · Drag to pan'}</span>
        <div className="zoom"><button title="Zoom in" disabled={zoom===4} onClick={() => setZoom(zoom+1)}><Plus/></button>
          <button title="Zoom out" disabled={zoom===1} onClick={() => zoom === 2 ? reset() : setZoom(zoom-1)}><Minus/></button>
          <button title="Fit positions" onClick={reset}><Scan/></button></div>
        {hover && <div className="tooltip">R{hover.event.round_no} · {hover.event.player_name} · {pretty(hover.event.ability ?? hover.event.action!)}
          <small>{hover.event.occurred_at} · {weapon ? 'Click for source' : hover.event.landing_x_cm != null ? 'View cast and landing' : 'View cast'}</small></div>}
      </div>}
    <footer className="plot-key">
      {!!points.length && <><span>Low <i className="ramp" style={{background:`linear-gradient(90deg,${colors.join(',')})`}}/> high density</span>
        {arena && <span>{arena.sites.length === 3 ? 'A / B / C' : 'A / B'} sites</span>}
        {markers && <span><i className="dot-key"/>{weapon ? 'Observation' : 'Caster at use'}</span>}
        {selected && <span className="area"><i className="square-key"/>Selected · {size / 100} m square</span>}</>}
      <span>{points.length} of {events.length} plotted</span>
    </footer>
    {!!points.length && <p className="note">{!arena && (mixed ? 'Coordinate grid across patches. ' : 'Coordinate grid. No verified map for these positions. ')}
      {outside > 0 && `${outside} outside the map, retained in totals. `}
      {weapon ? 'Positions alone cannot confirm held angles.' : 'Density shows caster positions. Select a dot to see one cast and its landing if recorded.'}</p>}
  </section>
}
