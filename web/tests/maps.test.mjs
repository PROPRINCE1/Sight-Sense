import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import config from '../src/arenas.json' with {type:'json'}
import { mapPoint, minimap, orient, projectWorld } from '../src/maps.ts'

// World callouts (cm), then independently read native map rectangles at 512 px.
// Ordered A, B, optional C, defensive and attacking landmarks. These callouts
// identify areas, not exact plant centers. Measure distance to the nearest edge.
const landmarks = {
  bind: [[10748,2664,347,143,395,193],[11108,-4831,128,125,171,160],
    [14642,-1018,234,7,299,95],[162,78,271,431,333,491]],
  icebox: [[-6400,3200,346,367,399,462],[1725,2575,279,82,350,143],
    [-3750,7075,460,258,511,315],[-3925,-4450,32,276,110,327]],
  split: [[6589,-6761,146,64,195,97],[-2167,-6265,146,390,187,458],
    [2142,-8965,26,249,95,289],[1902,60,395,245,472,311]],
  pearl: [[6614,5570,408,173,480,218],[5800,-2850,73,207,133,240],
    [11092,379,262,19,322,101],[-550,-600,223,441,322,492]],
  sunset: [[1000,3200,391,163,449,224],[-600,-5850,23,191,104,289],
    [3805,-1989,175,47,222,128],[-6025,-400,239,426,313,505]],
  // Summit's attacker spawn metadata falls outside the layout. Use A Lobby.
  summit: [[7675,11600,444,190,494,252],[8550,1375,28,126,108,182],
    [12075,6175,231,9,298,94],[3175,8625,323,344,387,411]],
  abyss: [[4300,-200,189,7,248,91],[-4425,-1175,170,445,230,492],
    [950,-5275,15,181,57,281],[950,4950,447,189,496,264]],
  ascent: [[6154,-6626,138,40,181,111],[-2344,-7549,106,375,173,437],
    [1995,-9745,21,193,102,257],[60,50,372,264,478,316]],
  corrode: [[3458,-1825,184,74,224,124],[-2717,-1175,184,369,227,413],
    [8,-5750,16,242,84,275],[-25,5675,444,224,503,287]],
  haven: [[6309,-9226,167,43,217,103],[1885,-9231,178,229,226,282],[-2378,-9011,159,395,213,472],
    [2946,-12715,18,178,95,237],[1742,-2643,436,216,495,325]],
  lotus: [[7736,5557,407,135,476,193],[6368,668,214,196,281,236],[6677,-4266,28,211,83,258],
    [9687,1698,233,61,367,130],[1401,777,232,401,302,459]]
}

for (const [name,arenaConfig] of Object.entries(config)) for (const patch of arenaConfig.patches) {
  test(`${name} ${patch} landmarks, orientation and artwork`, () => {
    const arena = minimap(name.toUpperCase(), [{version:patch}])
    const bytes = readFileSync(new URL('../public'+arena.url,import.meta.url))
    assert.equal(bytes.readUInt32BE(16),bytes.readUInt32BE(20))
    assert.equal(arena.sites.length,landmarks[name].length-2)
    const points = landmarks[name].map(([x,y,left,top,right,bottom]) => {
      const [u,v] = projectWorld(arena,x,y)
      const [x1,y1] = orient(arena,left,top), [x2,y2] = orient(arena,right,bottom)
      const error = Math.hypot(Math.max(0,Math.min(x1,x2)-u,u-Math.max(x1,x2)),
                               Math.max(0,Math.min(y1,y2)-v,v-Math.max(y1,y2)))
      assert.ok(error <= 20, `Outside landmark by ${error}px`)
      return [u,v]
    })
    assert.ok(points.at(-2)[1] < 128 && points.at(-1)[1] > 360)
    assert.ok(points[0][0] > points[1][0])
  })
}

test('missing, unsupported and mixed patches use a coordinate grid', () => {
  for (const events of [[], [{version:'Demo A'}], [{version:'13.05'},{version:'11.00'}]]) {
    assert.equal(minimap('Lotus', events), undefined)
  }
  assert.equal(minimap('Unknown', [{version:'13.05'}]), undefined)
})

test('a single cast uses its own patch and never invents missing or off-map markers', () => {
  const arena = minimap('Ascent', [{version:'13.05'}])
  const origin = mapPoint(arena, 1250, -3750)
  const landing = mapPoint(arena, 600, -4800)
  assert.deepEqual(origin, projectWorld(arena, 1250, -3750))
  assert.deepEqual(landing, projectWorld(arena, 600, -4800))
  assert.notDeepEqual(origin, landing)
  for (const pair of [[null,null],[0,undefined],[NaN,0],[1e6,0]]) {
    assert.equal(mapPoint(arena,...pair), undefined)
  }
})
