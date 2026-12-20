import { useLayoutEffect, useRef, useState } from 'react'
import { ArrowRight } from 'lucide-react'
import { Scout } from './data'

type Props = {open: boolean; finish: () => void; weapon: boolean; data?: Scout; finding: boolean}

export function Tour({open, finish, weapon, data, finding}: Props) {
  if (!open) return null
  const ready = !!data?.audit.length
  const events = (weapon ? data?.weapons : data?.casts) ?? []
  const located = events.some(e => e.x != null && e.y != null)
  const steps = [
    {anchor:'.match', title:'Choose a match', copy:'Choose a team and map here, then pick a side. Weapons lists only maps with records for the selected weapon. Open Filters to narrow the selection, then select Apply.'},
    {anchor:ready ? '.plot-key' : '.filters-trigger', title:'Read the legend', copy:!ready ?
      'The legend appears when rounds are available. Check your match filters if the map is empty.' : !located ?
      'The legend compares plotted and recorded observations. There are no positions to plot for this selection.' :
      `Zoom in, then drag to pan. Teal means fewer events. Yellow and red mean more. Letters mark spike sites on supported maps. ${weapon ?
        'Weapon positions do not establish held angles.' : 'Select a caster dot to see that cast and any recorded landing.' + (finding ? ' The violet square marks the selected area.' : '')}`},
    {anchor:ready ? '.insights .title' : '.filters-trigger', title:weapon ? 'Read holder share' : 'Compare casts', copy:!ready ?
      'Apply fewer filters to see a larger sample.' : weapon ?
      'The fraction compares a player’s rounds holding the weapon at freeze end with the team total.' :
      !finding ? 'No recurring cast met the minimum round count. Try another side or broaden the filters.' :
      'Choose another finding to highlight its area. The fraction counts rounds with a matching cast out of all eligible rounds for that player.'},
    {anchor:ready ? '.evidence summary' : '.filters-trigger', title:weapon || !finding ? 'Check observations' : 'Check supporting rounds', copy:!ready ?
      'Check the series and round in Filters to find matching observations.' : !events.length ?
      'No observations were recorded for this selection. Try a broader selection in Filters.' : weapon ?
      'Open Round history to check player actions and times. Select an event to inspect its source.' : finding ?
      'Open a supporting round, then pick a cast to see its source. Repeated casts count once per hit round. Exploratory findings have limited or inconsistent evidence.' :
      'No recurring cast qualifies. Open Round history to check individual casts, including those without positions.'},
    {anchor:'header .bar > .export', title:'Export a brief', copy:ready ?
      'Export brief downloads an offline HTML file. Keep it private and outside version control.' : 'Export becomes available when matching rounds load. Keep downloaded briefs private.'}
  ]
  return <Guide steps={steps} dismiss={finish}/>
}

function Guide({steps, dismiss}: {steps: {anchor: string; title: string; copy: string}[]; dismiss: () => void}) {
  const [index, setIndex] = useState(0)
  const dialog = useRef<HTMLDialogElement>(null)
  const spotlight = useRef<HTMLDivElement>(null)
  const next = useRef<HTMLButtonElement>(null)
  const {anchor, title, copy} = steps[index]
  const last = index === steps.length - 1

  useLayoutEffect(() => {
    const card = dialog.current!
    if (!card.open) card.showModal()
    const target = document.querySelector(anchor) ?? document.querySelector('.filters-trigger')!
    function align() {
      const targetHeight = target.getBoundingClientRect().height
      card.style.maxHeight = `${Math.max(100, innerHeight - targetHeight - 32)}px`
      const {width, height} = card.getBoundingClientRect()
      const compact = innerHeight < height * 2 + targetHeight + 56
      target.scrollIntoView({block:compact ? 'start' : 'center'})
      if (compact && target.getBoundingClientRect().bottom + height + 26 > innerHeight) {
        target.scrollIntoView({block:'end'})
      }
      const box = target.getBoundingClientRect()
      const top = box.bottom + height + 26 <= innerHeight ? box.bottom + 16 : box.top - height - 16
      card.style.top = `${Math.max(10, top)}px`
      card.style.left = `${Math.max(10, Math.min(box.left + (box.width-width)/2, innerWidth-width-10))}px`
      Object.assign(spotlight.current!.style, {top:`${box.top-4}px`, left:`${box.left-4}px`,
        width:`${box.width+8}px`, height:`${box.height+8}px`})
    }
    align()
    next.current!.focus({preventScroll:true})
    const observer = new ResizeObserver(align)
    observer.observe(target)
    observer.observe(card)
    window.addEventListener('resize', align)
    return () => {observer.disconnect(); window.removeEventListener('resize', align)}
  }, [index, anchor])

  return <dialog className="tour" ref={dialog} aria-labelledby="tour-title" aria-describedby="tour-copy" onClose={dismiss}>
    <div className="spotlight" ref={spotlight} aria-hidden="true"/>
    <div aria-live="polite" aria-atomic="true">
      <small>Step {index+1} of {steps.length}</small>
      <h2 id="tour-title">{title}</h2><p id="tour-copy">{copy}</p>
    </div>
    <footer>
      <button className="quiet" onClick={() => dialog.current!.close()}>Skip</button>
      <button disabled={!index} onClick={() => setIndex(index-1)}>Back</button>
      <button className="export" ref={next} onClick={() => last ? dialog.current!.close() : setIndex(index+1)}>{last ? 'Finish' : 'Next'}<ArrowRight/></button>
    </footer>
  </dialog>
}
