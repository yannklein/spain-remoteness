import { describe, expect, it } from 'vitest'
import { DEFAULTS, decodeGems, decodeView, decodeViewCode, encodeGems, encodeViewCode, formatHash, judge, parseHash, type GemFilters } from './gems'

const PINNED_DEFAULTS_CODE = '1IfMQ' // never update this: links already shared use it

// a small village that meets every default threshold
const good = (): Record<string, unknown> => ({
  pop: 800, dt: 0,
  fd: 250, md: 40,
  t1: 120, t2: 40, t3: 30,
  y1: 150, y2: 70, y3: 60, s1: 150, s2: 50, s3: 50,
  hm1: 90, hm2: 30, hm3: 20,
  rh: 7.5, rf: 9, bh: 1400, bf: 1800, srh: 0, srf: 0, sbh: 2, sbf: 2,
  ch: 12, cn: 30, cf: 4,
  i1o: 1, i2o: 0, i3o: 0,
  sn: 62, sw: 0.4, sv: 0.55, sr: 420, sh: 0, sl: 'pmb', sk: 96,
})
const f = (over: Partial<GemFilters> = {}): GemFilters => ({ ...DEFAULTS, ...over })

describe('judge', () => {
  it('is a gem when every active criterion passes', () => {
    expect(judge(good(), f()).cls).toBe(2)
  })
  it('is a near miss with exactly one failure', () => {
    const r = judge({ ...good(), y2: 110 }, f())
    expect(r.cls).toBe(1)
    expect(r.checks.filter((c) => !c.ok).map((c) => c.crit)).toEqual(['air'])
  })
  it('is other with two failures', () => {
    expect(judge({ ...good(), y2: 110, hm2: 60 }, f()).cls).toBe(0)
  })
  it('is too big over the size limit, even when all passes', () => {
    expect(judge({ ...good(), pop: 25000 }, f()).cls).toBe(3)
  })
  it('counts an unknown population as small', () => {
    expect(judge({ ...good(), pop: undefined }, f()).cls).toBe(2)
  })
  it('has no size limit with pop null', () => {
    expect(judge({ ...good(), pop: 3_000_000 }, f({ pop: null })).cls).toBe(2)
  })
  it('fails an unreachable (-1) city', () => {
    expect(judge({ ...good(), t2: -1 }, f()).checks.find((c) => c.crit === 'city')).toMatchObject({ ok: false, value: null })
  })
  it('fails a missing value (dataset not loaded / no data)', () => {
    const p = good()
    delete p.hm2
    expect(judge(p, f()).checks.find((c) => c.crit === 'hosp')!.ok).toBe(false)
  })
  it('fails when there is no internet value', () => {
    const p = good()
    delete p.fd
    expect(judge(p, f()).checks.find((c) => c.crit === 'net')).toMatchObject({ ok: false, value: null })
  })
  it('counts an estimate only when est is on', () => {
    const p = { ...good(), fd: undefined, fed: 150 }
    expect(judge(p, f()).checks.find((c) => c.crit === 'net')).toMatchObject({ ok: true, value: 150, est: true })
    expect(judge(p, f({ est: false })).checks.find((c) => c.crit === 'net')!.ok).toBe(false)
  })
  it('prefers the measured value over the estimate', () => {
    const p = { ...good(), fd: 20, fed: 150 }
    expect(judge(p, f()).checks.find((c) => c.crit === 'net')).toMatchObject({ ok: false, value: 20 })
  })
  it('takes the best of fixed and mobile with either', () => {
    const p = { ...good(), fd: 20, md: 120 }
    const c = judge(p, f({ net: { kind: 'either', min: 100 } })).checks.find((x) => x.crit === 'net')!
    expect(c).toMatchObject({ ok: true, value: 120 })
    expect(judge(p, f({ net: { kind: 'mobile', min: 100 } })).checks[0].ok).toBe(true)
    expect(judge(p, f({ net: { kind: 'fixed', min: 100 } })).checks[0].ok).toBe(false)
  })
  it('passes the city criterion for a city of the chosen tier', () => {
    expect(judge({ ...good(), dt: 2, t2: -1 }, f()).checks.find((c) => c.crit === 'city')).toMatchObject({ ok: true, value: 0 })
    expect(judge({ ...good(), dt: 3, t2: -1 }, f()).checks.find((c) => c.crit === 'city')!.ok).toBe(false)
  })
  it('passes a hospital in town (0 min)', () => {
    expect(judge({ ...good(), hm2: 0 }, f()).checks.find((c) => c.crit === 'hosp')!.ok).toBe(true)
  })
  it('uses the seasonal airport key with summer', () => {
    const p = { ...good(), y2: 110, s2: 50 }
    expect(judge(p, f()).checks.find((c) => c.crit === 'air')!.ok).toBe(false)
    expect(judge(p, f({ summer: true })).checks.find((c) => c.crit === 'air')!.ok).toBe(true)
  })
  it('ignores a criterion that is off', () => {
    const r = judge({ ...good(), y2: -1 }, f({ air: null }))
    expect(r.checks.map((c) => c.crit)).toEqual(['net', 'city', 'hosp'])
    expect(r.cls).toBe(2)
  })
  it('uses the chosen tier and limit', () => {
    const p = good()
    expect(judge(p, f({ city: { tier: 1, max: 90 } })).checks.find((c) => c.crit === 'city')).toMatchObject({ ok: false, value: 120 })
    expect(judge(p, f({ city: { tier: 1, max: 120 } })).checks.find((c) => c.crit === 'city')!.ok).toBe(true)
  })
})

describe('must criteria', () => {
  it('are none by default', () => {
    expect(DEFAULTS.must).toEqual([])
  })
  it('discard a place that fails one, instead of a near miss', () => {
    const p = { ...good(), y2: 110 }
    expect(judge(p, f({ must: ['air'] })).cls).toBe(0)
    expect(judge(p, f({ must: ['hosp'] })).cls).toBe(1)
  })
  it('leave a gem a gem', () => {
    expect(judge(good(), f({ must: ['net', 'city', 'air', 'hosp'] })).cls).toBe(2)
  })
  it('are ignored for a criterion that is off', () => {
    expect(judge({ ...good(), y2: -1 }, f({ air: null, must: ['air'] })).cls).toBe(2)
  })
  it('do not change the size limit', () => {
    expect(judge({ ...good(), pop: 25000, y2: 110 }, f({ must: ['air'] })).cls).toBe(3)
  })
})

describe('housing criteria', () => {
  it('passes rent at or under the limit for the chosen kind', () => {
    // off by default: a missing figure would otherwise exclude the smallest villages
    expect(judge(good(), f()).checks.some((c) => c.crit === 'rent')).toBe(false)
    expect(judge(good(), f({ rent: { kind: 'house', max: 10 } })).checks.find((c) => c.crit === 'rent')).toMatchObject({ ok: true, value: 7.5 })
    expect(judge(good(), f({ rent: { kind: 'flat', max: 8 } })).checks.find((c) => c.crit === 'rent')).toMatchObject({ ok: false, value: 9 })
  })
  it('fails a missing rent', () => {
    const p = good()
    delete p.rh
    expect(judge(p, f({ rent: { kind: 'house', max: 10 } })).checks.find((c) => c.crit === 'rent')).toMatchObject({ ok: false, value: null })
  })
  it('judges buy only when switched on, and reports the scope', () => {
    expect(judge(good(), f()).checks.some((c) => c.crit === 'buy')).toBe(false)
    const c = judge(good(), f({ buy: { kind: 'house', max: 1500 } })).checks.find((x) => x.crit === 'buy')!
    expect(c).toMatchObject({ ok: true, value: 1400, scope: 2 })
  })
})

describe('climate criteria', () => {
  it('are off by default', () => {
    expect(judge(good(), f()).checks.some((c) => c.crit === 'heat' || c.crit === 'frost')).toBe(false)
  })
  it('pass at or under the number of days', () => {
    const r = judge(good(), f({ heat: 10, frost: 5 }))
    expect(r.checks.find((c) => c.crit === 'heat')).toMatchObject({ ok: false, value: 12 })
    expect(r.checks.find((c) => c.crit === 'frost')).toMatchObject({ ok: true, value: 4 })
  })
  it('fail without climate data', () => {
    const p = good()
    delete p.ch
    expect(judge(p, f({ heat: 30 })).checks.find((c) => c.crit === 'heat')!.ok).toBe(false)
  })
})

describe('incentive criterion', () => {
  it('is off by default', () => {
    expect(judge(good(), f()).checks.some((c) => c.crit === 'incent')).toBe(false)
  })
  it('needs at least one offer of the chosen kind, open to all ages', () => {
    expect(judge(good(), f({ incent: 'tax' })).checks.find((c) => c.crit === 'incent')).toMatchObject({ ok: true, value: 1 })
    expect(judge(good(), f({ incent: 'grant' })).checks.find((c) => c.crit === 'incent')!.ok).toBe(false)
    expect(judge({ ...good(), i3o: 2 }, f({ incent: 'any' })).checks.find((c) => c.crit === 'incent')).toMatchObject({ ok: true, value: 3 })
  })
  it('fails without incentive data', () => {
    const p = good()
    delete p.i1o
    expect(judge(p, f({ incent: 'tax' })).checks.find((c) => c.crit === 'incent')!.ok).toBe(false)
  })
})

describe('setting criteria', () => {
  it('are off by default', () => {
    expect(judge(good(), f()).checks.some((c) => ['nature', 'rural', 'green', 'char', 'relief', 'water'].includes(c.crit))).toBe(false)
  })
  it('nature, July greenness and relief are minimums', () => {
    const r = judge(good(), f({ nature: 60, green: 0.6, relief: 300 }))
    expect(r.checks.find((c) => c.crit === 'nature')).toMatchObject({ ok: true, value: 62 })
    expect(r.checks.find((c) => c.crit === 'green')).toMatchObject({ ok: false, value: 0.55 })
    expect(r.checks.find((c) => c.crit === 'relief')).toMatchObject({ ok: true, value: 420 })
  })
  it('countryside is a minimum share of land that is not built-up', () => {
    expect(judge(good(), f({ rural: 95 })).checks.find((c) => c.crit === 'rural')).toMatchObject({ ok: true, value: 96 })
    expect(judge(good(), f({ rural: 98 })).checks.find((c) => c.crit === 'rural')!.ok).toBe(false)
  })
  it('character needs a label or a protected historic centre', () => {
    expect(judge(good(), f({ char: true })).checks.find((c) => c.crit === 'char')!.ok).toBe(true)
    const plain = { ...good(), sl: undefined }
    expect(judge(plain, f({ char: true })).checks.find((c) => c.crit === 'char')).toMatchObject({ ok: false, value: 0 })
    expect(judge({ ...plain, sh: 1 }, f({ char: true })).checks.find((c) => c.crit === 'char')!.ok).toBe(true)
  })
  it('water nearby means at least 1% water within 3 km', () => {
    expect(judge(good(), f({ water: true })).checks.find((c) => c.crit === 'water')!.ok).toBe(false)
    expect(judge({ ...good(), sw: 1.2 }, f({ water: true })).checks.find((c) => c.crit === 'water')!.ok).toBe(true)
  })
  it('fail without setting data', () => {
    const p = good()
    delete p.sn
    delete p.sh
    expect(judge(p, f({ nature: 25 })).checks.find((c) => c.crit === 'nature')!.ok).toBe(false)
    expect(judge(p, f({ char: true })).checks.find((c) => c.crit === 'char')!.ok).toBe(false)
  })
})

describe('hash', () => {
  it('round-trips the defaults', () => {
    expect(parseHash(formatHash(DEFAULTS))).toEqual(DEFAULTS)
  })
  it('round-trips criteria switched off and other values', () => {
    const x: GemFilters = {
      pop: null, net: null, est: false, city: { tier: 3, max: 30 }, air: null, summer: true, hosp: { tier: 1, max: 120 },
      rent: null, buy: { kind: 'flat', max: 2000 }, heat: 5, frost: null, incent: 'grant',
      nature: 50, rural: 90, green: null, char: true, relief: null, water: false, must: ['hosp', 'char'],
    }
    expect(formatHash(x)).toBe('pop=any&net=off&est=0&city=3:30&air=off&summer=1&hosp=1:120&rent=off&buy=flat:2000&heat=5&frost=off&incent=grant&nature=50&rural=90&green=off&char=1&relief=off&water=0&must=hosp,char')
    expect(parseHash(formatHash(x))).toEqual(x)
  })
  it('falls back to the defaults on garbage', () => {
    expect(parseHash('pop=lots&net=fast:x&city=9:60&air=2&hosp=2:-5&summer=maybe&est=2&rent=castle:9&buy=house:&heat=-1&frost=lots&incent=money&nature=-3&rural=all&green=x&char=2&relief=high&water=maybe&must=everything')).toEqual(DEFAULTS)
  })
  it('keeps old links working: no rent/buy means the defaults', () => {
    expect(parseHash('pop=20000&net=fixed:100&est=1&city=2:60&air=2:90&summer=0&hosp=2:45')).toEqual(DEFAULTS)
  })
  it('reads the must list, skipping unknown criteria', () => {
    expect(parseHash('must=net,castle,water').must).toEqual(['net', 'water'])
    expect(formatHash(DEFAULTS)).not.toContain('must')
  })
  it('fills missing keys with the defaults', () => {
    expect(parseHash('pop=5000')).toEqual({ ...DEFAULTS, pop: 5000 })
    expect(parseHash('')).toEqual(DEFAULTS)
  })
})

describe('datasets a filter needs', () => {
  it('lists only the datasets of active criteria', async () => {
    const { neededData } = await import('./gems')
    expect(neededData(DEFAULTS).sort()).toEqual(['airports', 'cities', 'hospitals', 'internet'])
    expect(neededData({ ...DEFAULTS, net: null, heat: 5, incent: 'any' }).sort()).toEqual(['airports', 'cities', 'climate', 'hospitals', 'incentives'])
    expect(neededData({ ...DEFAULTS, rent: { kind: 'house', max: 8 } })).toContain('housing')
    expect(neededData({ ...DEFAULTS, water: true })).toContain('setting')
  })
})

describe('short code', () => {
  it('round-trips the defaults, under 12 characters', () => {
    const code = encodeGems(DEFAULTS)
    expect(code.length).toBeLessThanOrEqual(12)
    expect(code).toMatch(/^[A-Za-z0-9_-]+$/)
    expect(decodeGems(code)).toEqual(DEFAULTS)
  })
  it('round-trips every criterion set to choice values', () => {
    const x: GemFilters = {
      pop: null, net: { kind: 'either', min: 300 }, est: false, city: { tier: 3, max: 180 }, air: null, summer: true,
      hosp: { tier: 1, max: 15 }, rent: { kind: 'flat', max: 15 }, buy: { kind: 'house', max: 500 }, heat: 50, frost: 1,
      incent: 'any', nature: 90, rural: 70, green: 0.7, char: true, relief: 800, water: true,
      must: ['net', 'city', 'air', 'hosp', 'rent', 'buy', 'heat', 'frost', 'incent', 'nature', 'rural', 'green', 'char', 'relief', 'water'],
    }
    expect(decodeGems(encodeGems(x))).toEqual(x)
    const off: GemFilters = { ...x, net: null, city: null, hosp: null, rent: null, buy: null, heat: null, frost: null,
      incent: null, nature: null, rural: null, green: null, relief: null, pop: 1000, must: [] }
    expect(decodeGems(encodeGems(off))).toEqual(off)
  })
  it('never changes for a given filter: shared links must keep working', () => {
    expect(encodeGems(DEFAULTS)).toBe(PINNED_DEFAULTS_CODE)
  })
  it('snaps a value that is not a choice to the nearest one', () => {
    expect(decodeGems(encodeGems({ ...DEFAULTS, pop: 18000, heat: 6 }))).toEqual({ ...DEFAULTS, pop: 20000, heat: 5 })
  })
  it('rejects garbage, an unknown version and codes too long', () => {
    expect(decodeGems('')).toBeNull()
    expect(decodeGems('1a b')).toBeNull()
    expect(decodeGems('9' + encodeGems(DEFAULTS).slice(1))).toBeNull()
    expect(decodeGems(encodeGems(DEFAULTS) + 'A'.repeat(20))).toBeNull()
  })
})

describe('short code with the map view', () => {
  const view = { lng: -3.7032, lat: 40.4168, zoom: 8.3 }
  it('carries the centre to 0.001° and the zoom to half a level', () => {
    expect(decodeView(encodeGems(DEFAULTS, view))).toEqual({ lng: -3.703, lat: 40.417, zoom: 8.5 })
  })
  it('keeps the filter', () => {
    const f2 = { ...DEFAULTS, pop: 5000, must: ['air' as const, 'water' as const], water: true }
    expect(decodeGems(encodeGems(f2, view))).toEqual(f2)
  })
  it('adds about 6 characters', () => {
    expect(encodeGems(DEFAULTS, view).length).toBeLessThanOrEqual(12)
    expect(encodeGems({ ...DEFAULTS, must: ['net', 'water'] }, { lng: 44.9, lat: 71.9, zoom: 16 }).length).toBeLessThanOrEqual(19)
  })
  it('has no view in a code made without one, including the links already shared', () => {
    expect(decodeView(encodeGems(DEFAULTS))).toBeNull()
    expect(decodeView(PINNED_DEFAULTS_CODE)).toBeNull()
  })
  it('clamps a view outside the grid', () => {
    expect(decodeView(encodeGems(DEFAULTS, { lng: -80, lat: 10, zoom: 30 }))).toEqual({ lng: -32, lat: 25, zoom: 16 })
  })
  it('works in Greece and the Canaries', () => {
    for (const v of [{ lng: 25.479, lat: 36.399, zoom: 10 }, { lng: -17.9, lat: 28.1, zoom: 5.5 }]) {
      expect(decodeView(encodeGems(DEFAULTS, v))).toEqual(v)
    }
  })
})

describe('view code (the other maps)', () => {
  it('round-trips a view in about 6 characters', () => {
    const v = { lng: -3.703, lat: 40.417, zoom: 8.5 }
    expect(encodeViewCode(v).length).toBeLessThanOrEqual(7)
    expect(encodeViewCode(v)).toMatch(/^[A-Za-z0-9_-]+$/)
    expect(decodeViewCode(encodeViewCode(v))).toEqual(v)
  })
  it('rejects garbage and codes out of range', () => {
    expect(decodeViewCode('')).toBeNull()
    expect(decodeViewCode('a b')).toBeNull()
    expect(decodeViewCode('_'.repeat(8))).toBeNull()
  })
})
