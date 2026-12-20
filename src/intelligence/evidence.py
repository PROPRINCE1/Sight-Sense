"""Shared no-key coaching card and offline report. No external model or telemetry."""

from html import escape

import pandas as pd

from src.analytics.patterns import Finding
from src.analytics.utility import category
from src.database.queries import METHOD, Scout
from src.visualization.maps import map_svg, region_svg

REFS = ['series_id', 'session', 'game_id', 'round_no', 'round_id', 'occurred_at', 'player_name', 'event_id']
LIMITS = ('Only recorded casts count. Missing positions stay in totals. Caster positions are not '
          'landing sites. Frequency does not establish effectiveness or predict the next round.')
WEAPON_LIMITS = ('Holder share uses team player-rounds equipped at freeze end. Opening kills are included '
                 'in kills. Purchases, shots, transfers and held angles are unavailable.')


def period(scout: Scout) -> str:
    dates = scout.rounds.round_start.str[:10]
    return f'{dates.min()} – {dates.max()} UTC' if len(dates) else 'No eligible period'


def observation(f: Finding) -> str:
    return (f'{f.player_name} · {f.agent} · {f.ability} in {f.hits}/{f.eligible} eligible player rounds. '
            f'{len(f.events)} casts across {f.series} supporting series · {f.excluded} excluded rounds.')


def response(f: Finding, self_scout: bool) -> tuple[str, str]:
    if self_scout:
        return ('Test an alternative starting position or timing in practice.',
                'Check whether the same cast actually reveals the setup to opponents.')
    if f.status == 'Not observed later':
        return ('Keep this as a historical check, not a default call.',
                'Compare the most recent rounds with the earlier clips before preparing a counter.')
    return {
        'Placeable': ('Scout the approach before committing the entry. Reserve a utility clear.',
                      'Find the actual device and check which route it covers before planning a clear.'),
        'Recon': ('Test a delayed crossing after the scan.', 'Check the scan path and when it expires.'),
        'Smoke': ('Rehearse a pause or alternate route.', 'Check the smoke location and gaps in coverage.'),
        'Flash': ('Assign a teammate to play anti-flash.', 'Check the pop position and follow-up swing.'),
        'Stall': ('Probe before committing the full group.', 'Check the trigger and duration of the stall.'),
    }.get(category(f.ability), ('Compare an alternate approach in practice.',
                                'Check the actual target, timing and team follow-up.'))


def focus(scout: Scout, f: Finding) -> pd.DataFrame:
    actor = f.events.iloc[0]
    casts = scout.casts
    return casts[(casts.player_id == actor.player_id) & (casts.agent_id == actor.agent_id)
                 & (casts.version == actor.version) & (casts.ability == f.ability)]


_STYLE = """
*{box-sizing:border-box}
body{margin:0;background:#f4f5f9;color:#22243a;font:16px/1.5 system-ui,sans-serif;overflow-wrap:anywhere}
main{max-width:940px;margin:auto;padding:22px}
header,section{padding:22px;margin-bottom:16px;border-radius:14px;background:white;border:1px solid #dee0ea}
header{color:white;background:#191a2b;border-top:5px solid #39d5b8}
h1,h2,h3,p{margin:0 0 10px} h1{font-size:clamp(24px,5vw,36px)} h2{font-size:22px}
header small{color:#71f8db;font-weight:bold} small,summary,figcaption{font-size:14px}
summary{cursor:pointer;font-weight:600;color:#514087;padding:8px 0}
article,details{border-top:1px solid #e2e2ef;padding:8px 0}
article:first-of-type{border:0}
.stats,.focus{display:grid;gap:14px;grid-template-columns:repeat(auto-fit,minmax(125px,1fr))}
.stats{margin:14px 0}.stats div{padding:10px;background:#f1f1fa;border-radius:8px;font-size:14px}
.stats strong{display:block;font-size:24px;color:#483482}
.focus{grid-template-columns:1fr 1fr;gap:22px}
figure{margin:0}svg{display:block;background:#15182a;border-radius:8px;width:100%;max-height:390px}
figcaption{padding:8px 0;color:#414665}
aside{border-left:4px solid #09806e;background:#edf9f6;padding:12px;margin:10px 0}
progress{width:100%;accent-color:#6546af}
.round{display:inline-block;margin:3px 5px 8px 0;padding:4px 9px;background:#dbf5ed;color:#105346;border-radius:6px;font-weight:600}
.source{padding:6px 0;color:#484d69;font-size:14px}
@media(max-width:650px){.focus{grid-template-columns:1fr}main{padding:10px}section,header{padding:14px}}
@media print{body{background:white;font-size:11pt}main{padding:0}header,section{padding:12px}
header,header small{background:white;color:#171833}svg,aside,.stats,article,figure{break-inside:avoid}
h2,h3{break-after:avoid}svg{print-color-adjust:exact}details:not([open]){display:none}}
"""


def _stats(items: dict) -> str:
    cards = ''.join(f'<div><strong>{escape(str(value))}</strong>{label}</div>' for label, value in items.items())
    return f'<div class="stats">{cards}</div>'


def _references(events: pd.DataFrame, field: str) -> str:
    blocks = []
    for (series, session, game), group in events.groupby(['series_id', 'session', 'game_id'], sort=False):
        blocks.append(f'<article><b>Series {escape(str(series))} · {escape(str(group.occurred_at.iloc[0])[:10])}</b><br>')
        for _, rows in group.groupby('round_id', sort=False):
            count = f' × {len(rows)}' if len(rows) > 1 else ''
            blocks.append(f'<span class="round">R{int(rows.round_no.iloc[0])}{count}</span>')
        blocks.append(f'<details><summary>Times and sources · {len(group)} events</summary>')
        blocks.append(f'<small>Session {escape(str(session))} · Game {escape(str(game))}</small>')
        for event in group.itertuples():
            action = escape(str(getattr(event, field)).replace('_', ' ').replace('-', ' ').title())
            blocks.append(f'<div class="source"><b>R{int(event.round_no)} · {escape(str(event.player_name))} · '
                          f'{action}</b> · {escape(str(event.occurred_at))}<br>'
                          f'Round {escape(str(event.round_id))} · Event {escape(str(event.event_id))}</div>')
        blocks.append('</details></article>')
    return ''.join(blocks)


def _weapons(scout: Scout) -> str:
    parts = [f'<section><h2>{escape(scout.filters.weapon)} · Holder share</h2>']
    if scout.profile.empty:
        parts.append('<p>No verified weapon observations for these filters.</p>')
    for player in scout.profile.itertuples():
        share = f'{player.holder_rounds}/{player.team_holder_rounds}' if player.team_holder_rounds else 'Unavailable'
        parts.append(f'<article><b>{escape(str(player.player_name))} · {escape(str(player.agent).title())}</b>')
        parts.append(_stats({'Holder rounds': share, 'Damage events': player.damage_events,
                             'Kills': player.kills, 'Opening kills': player.opening_kills}))
        parts.append('</article>')
    parts.append(f'<small>{WEAPON_LIMITS}</small>')
    if not scout.weapons.empty:
        parts.append(f'<details><summary>Weapon rounds</summary>{_references(scout.weapons, "action")}</details>')
    return ''.join(parts) + '</section>'


def report(scout: Scout, finding: Finding | None, synthetic: bool, self_scout: bool,
           weapons_first: bool = False) -> str:
    counts = scout.counts
    title = 'Synthetic practice data' if synthetic else 'Licensed GRID · local review only · do not distribute'
    if scout.filters.competition == 'Local rounds':
        title = 'Local CSV · coverage limited to submitted player rounds'
    parts = ['<!doctype html><html lang="en"><head><meta charset="utf-8">',
             '<meta name="viewport" content="width=device-width,initial-scale=1">',
             f'<title>Sight Sense | Match brief</title><style>{_STYLE}</style></head><body><main><header>']

    def text(value: str, tag: str = 'p') -> None:
        parts.append(f'<{tag}>{escape(value)}</{tag}>')

    scope = scout.filters
    team = scout.rounds.team_name.iloc[0] if len(scout.rounds) else 'No sample'
    text(f'SIGHT SENSE  /  {title}', 'small')
    text(f'{team} · {scope.map.title()} · {scope.side.title()}', 'h1')
    text(' · '.join(filter(None, [scope.competition, period(scout), f'{counts.series} series'])))
    labels = {'series_id': 'Series', 'version': 'Patch', 'composition': 'Lineup', 'player_id': 'Player ID',
              'agent': 'Agent', 'ability': 'Ability', 'round_no': 'Round'}
    active = [f'{label} {getattr(scope, key)}' for key, label in labels.items() if getattr(scope, key) is not None]
    if active:
        text(' · '.join(active), 'small')
    parts.append('</header>')
    if weapons_first:
        parts.append(_weapons(scout))
    parts.append('<section>')
    if finding is not None:
        f = finding
        relevant = focus(scout, f)
        references = ['series_id', 'session', 'event_id']
        if not pd.MultiIndex.from_frame(f.events[references]).isin(pd.MultiIndex.from_frame(relevant[references])).all():
            raise ValueError('Unresolved finding evidence')
        ability = f.ability.replace('-', ' ').replace('_', ' ').title()
        text(f'{ability} · {f.player_name} ({f.agent.title()})', 'h2')
        text(f'{f.status} · Patch {f.events.version.iloc[0]}')
        parts.append(_stats({'Rounds in area': f'{f.hits}/{f.eligible}', 'Matching casts': len(f.events),
                             'Supporting series': f.series, 'Excluded rounds': f.excluded}))
        parts.append('<div class="focus"><figure>')
        chart = map_svg(relevant, f)
        parts.append(chart or region_svg(relevant, f))
        key = ('Teal dots mark casts. Defense is at the top.' if chart else
               'Coordinate grid · X right, Y up. Numbers count casts per square.')
        text(f'{scope.map.title()} · {key} Orange outlines the selected {f.cell_cm / 100:g} m square. '
             f'{relevant.x.count()} of {len(relevant)} casts plotted.', 'figcaption')
        parts.append('</figure><div>')
        text('Rounds with this cast in the area', 'h3')
        for label, window in [('Earlier', f.earlier), ('Later', f.later)]:
            if window.eligible:
                text(f'{label} · {window.hits}/{window.eligible} rounds · {window.period}', 'small')
                parts.append(f'<progress value="{window.hits}" max="{window.eligible}"></progress>')
            else:
                text(f'{label} rounds unavailable')
        hypothesis, check = response(f, self_scout)
        text(f'VOD check: {check}', 'aside')
        text(f'Hypothesis: {hypothesis}')
        parts.append('</div></div><details><summary>How this area was selected</summary>')
        text(f.comparison)
        text(f'{f.min_rounds}+ earlier rounds · lower corner ({f.x0}, {f.y0}) cm · {f.id}', 'small')
        parts.append('</details>')
        text('Supporting rounds', 'h3')
        parts.append(_references(f.events, 'ability'))
    else:
        text('No recurring cast met the minimum round count.', 'h2')
        if counts.events:
            parts.append('<details><summary>Recorded casts</summary>' + _references(scout.casts, 'ability') + '</details>')
    parts.append('</section><section><h2>Utility coverage</h2>')
    rate = f'{counts.hits}/{counts.eligible}' if counts.eligible else 'Unavailable'
    parts.append(_stats({'Rounds with use': rate, 'Recorded casts': counts.events, 'Located': counts.located,
                         'Uncovered rounds': counts.excluded}))
    text(LIMITS, 'small')
    parts.append('</section>')
    if not weapons_first:
        parts.append(_weapons(scout))
    text(f'Method {METHOD} · VALORANT artwork © Riot Games. Independent project, unaffiliated with Riot Games.', 'small')
    return ''.join(parts) + '</main></body></html>'
