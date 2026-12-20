import config from './arenas.json' with {type:'json'}

// Full-frame Riot public catalog minimaps. Site centers are measured on a 512 px square.
type Site = [number, number]
export type Arena = {
  scale: number; offsetX: number; offsetY: number; rotate: number
  patches: string[]; sites: Site[]
}

const arenas = new Map<string, Arena>(Object.entries(config) as [string, Arena][])

export function scenery(map: string) {
  const key = map.toLowerCase()
  return arenas.has(key) ? `/scouting/${key}-view.png` : undefined
}

export function minimap(map: string, events: {version: string}[]) {
  const key = map.toLowerCase()
  const arena = arenas.get(key)
  const patch = events[0]?.version
  if (!arena || !arena.patches.includes(patch) || events.some(e => e.version !== patch)) return
  return {...arena, patch, url:`/scouting/${key}-${patch.replace('.', '')}.png`}
}

// Game Y runs across the native image, game X runs up it. Turn side-on
// maps by the same signed angle as the background, placing defense at the top.
export function orient(arena: Arena, u: number, v: number): Site {
  if (arena.rotate === -90) return [v, 512-u]
  return arena.rotate === 90 ? [512-v, u] : [u,v]
}

export function projectWorld(arena: Arena, x: number, y: number): Site {
  return orient(arena, 512*(arena.offsetX + y*arena.scale), 512*(arena.offsetY - x*arena.scale))
}

export function mapPoint(arena: Arena, x?: number | null, y?: number | null) {
  if (x == null || y == null) return
  const point = projectWorld(arena, x, y)
  return point.every(v => v >= 0 && v <= 512) ? point : undefined
}
