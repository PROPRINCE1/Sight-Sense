import { createContext, useContext, useState, type ReactNode } from 'react'
import { pretty, useData } from './data'

type Manifest = { version: number; agents: Record<string, string> }
const Portraits = createContext<Manifest['agents']>({})

export function AgentArtwork({children}: {children: ReactNode}) {
  const {data} = useData<Manifest>('/scouting/manifest.json')
  return <Portraits.Provider value={data?.version === 1 ? data.agents ?? {} : {}}>{children}</Portraits.Provider>
}

export function AgentPortrait({agent, player, ability}: {agent: string; player?: string; ability?: string}) {
  const name = agent?.toLowerCase() === 'kay/o' ? 'KAY/O' : pretty(agent || 'Unknown agent')
  const key = (agent || '').toLowerCase().replace(/[^a-z0-9]/g, '')
  const file = useContext(Portraits)[key]
  const [failed, setFailed] = useState<string>()
  const image = typeof file === 'string' && /^[\w-]+\.(png|webp|jpe?g)$/i.test(file) && failed !== file
  return <span className="actor">
    <span className="portrait" aria-hidden="true">{image ?
      <img decoding="async" loading="lazy" src={`/scouting/${file}`} alt="" onError={() => setFailed(file)}/> :
      name.split(/\s+/).map(word => word[0]).slice(0,2).join('').toUpperCase()}</span>
    <span className="name"><strong>{ability ? pretty(ability) : player || name}</strong>
      {(player || ability) && <small>{ability && player && `${player} · `}{name}</small>}
    </span>
  </span>
}
