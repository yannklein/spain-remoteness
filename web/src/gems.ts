/**
 * Gems: small municipalities that meet the user's thresholds for internet, city, airport and hospital.
 * Pure logic, shared by the map colours, the counts, the list and the tooltip (one judge, no drift).
 * Feature properties come from the other modes: t1..t3 / dt (cities), y1..s3 (airports),
 * hm1..hm3 (hospitals), fd/md (measured download) and fed/med (estimated download).
 */
import type { Tier } from './airports'

export type NetKind = 'fixed' | 'mobile' | 'either'
export interface Limit { tier: Tier; max: number }
export type HomeKind = 'house' | 'flat'
export type IncentiveKind = 'tax' | 'grant' | 'business' | 'any'
export interface PriceLimit { kind: HomeKind; max: number } // €/m² (rent: per month)
export interface GemFilters {
  pop: number | null // largest population a gem may have; null = any size
  net: { kind: NetKind; min: number } | null // minimum download in Mbps; null = criterion off
  est: boolean // count estimates from nearby speed tests
  city: Limit | null
  air: Limit | null
  summer: boolean // count seasonal flights
  hosp: Limit | null
  rent: PriceLimit | null
  buy: PriceLimit | null
  heat: number | null // most days a year at or above 35 °C
  frost: number | null // most frost days a year
  incent: IncentiveKind | null // at least one offer of this kind (open to all ages)
  nature: number | null // at least this % of wild nature (forest, scrub, grassland, wetland, rock) on the land within 3 km
  rural: number | null // at least this % of countryside (land that isn't built-up, farmland included) within 3 km
  green: number | null // at least this July vegetation index (NDVI) within 3 km
  char: boolean // a beautiful-village label or a protected historic centre
  relief: number | null // at least this many metres between the highest and lowest point within 5 km
  water: boolean // a lake, wide river or the sea within 3 km (at least 1% water)
  must: Crit[] // failing one of these discards a place: never a near miss
}

export const DEFAULTS: GemFilters = {
  pop: 20000,
  net: { kind: 'fixed', min: 100 },
  est: true,
  city: { tier: 2, max: 60 },
  air: { tier: 2, max: 90 },
  summer: false,
  hosp: { tier: 2, max: 45 },
  rent: null, // off by default: a missing figure fails, which would exclude the smallest villages
  buy: null,
  heat: null,
  frost: null,
  incent: null,
  nature: null,
  rural: null,
  green: null,
  char: false,
  relief: null,
  water: false,
  must: [],
}

export const POP_CHOICES = [1000, 2000, 5000, 10000, 20000, 50000]
export const NET_CHOICES = [10, 25, 50, 100, 300]
export const TIME_CHOICES = [30, 45, 60, 90, 120, 150, 180]
export const HOSP_TIME_CHOICES = [15, 30, 45, 60, 90, 120, 180]
export const RENT_CHOICES = [4, 5, 6, 7, 8, 9, 10, 12, 15]
export const BUY_CHOICES = [500, 750, 1000, 1250, 1500, 2000, 2500, 3000, 4000]
export const HEAT_CHOICES = [1, 3, 5, 10, 20, 30, 50]
export const FROST_CHOICES = [1, 5, 10, 20, 40, 60, 90]
export const NATURE_CHOICES = [25, 40, 50, 60, 75, 90]
export const RURAL_CHOICES = [70, 80, 90, 95]
export const GREEN_CHOICES = [0.3, 0.4, 0.5, 0.6, 0.7]
export const RELIEF_CHOICES = [100, 200, 300, 500, 800]

export const CRITS = ['net', 'city', 'air', 'hosp', 'rent', 'buy', 'heat', 'frost', 'incent', 'nature', 'rural', 'green', 'char', 'relief', 'water'] as const
export type Crit = (typeof CRITS)[number]
/** scope (housing): 0 own figure, 1 nearby estimate, 2 province average, 3 area model */
export interface Check { crit: Crit; value: number | null; ok: boolean; est?: boolean; scope?: number }
/** 0 other, 1 near miss (exactly one criterion missed, not a must), 2 gem, 3 too big to be a gem. */
export type GemClass = 0 | 1 | 2 | 3
export interface Verdict { cls: GemClass; checks: Check[] }

const num = (v: unknown): number | null => (typeof v === 'number' && v >= 0 ? v : null)

/** Download in Mbps for one connection kind: measured, else (if allowed) the estimate. */
function download(p: Record<string, unknown>, k: 'f' | 'm', est: boolean): { v: number | null; est: boolean } {
  const measured = num(p[`${k}d`])
  if (measured !== null) return { v: measured, est: false }
  const e = est ? num(p[`${k}ed`]) : null
  return { v: e, est: e !== null }
}

function days(value: number | null, max: number, crit: Crit): Check {
  return { crit, value, ok: value !== null && value <= max }
}

function minutes(value: number | null, max: number, crit: Crit): Check {
  return { crit, value, ok: value !== null && value <= max }
}

export function judge(p: Record<string, unknown>, f: GemFilters): Verdict {
  const checks: Check[] = []
  if (f.net) {
    const fixed = download(p, 'f', f.est)
    const mobile = download(p, 'm', f.est)
    const pick =
      f.net.kind === 'fixed' ? fixed
        : f.net.kind === 'mobile' ? mobile
          : (mobile.v ?? -1) > (fixed.v ?? -1) ? mobile : fixed
    checks.push({ crit: 'net', value: pick.v, ok: pick.v !== null && pick.v >= f.net.min, ...(pick.est ? { est: true } : {}) })
  }
  if (f.city) {
    const dt = num(p.dt) ?? 0
    // a place that is itself a city of the chosen tier is there already
    checks.push(minutes(dt > 0 && dt <= f.city.tier ? 0 : num(p[`t${f.city.tier}`]), f.city.max, 'city'))
  }
  if (f.air) checks.push(minutes(num(p[`${f.summer ? 's' : 'y'}${f.air.tier}`]), f.air.max, 'air'))
  if (f.hosp) checks.push(minutes(num(p[`hm${f.hosp.tier}`]), f.hosp.max, 'hosp'))
  for (const crit of ['rent', 'buy'] as const) {
    const l = f[crit]
    if (!l) continue
    const key = `${crit === 'rent' ? 'r' : 'b'}${l.kind === 'flat' ? 'f' : 'h'}`
    const value = num(p[key])
    const scope = num(p[`s${key}`])
    checks.push({ crit, value, ok: value !== null && value <= l.max, ...(scope !== null ? { scope } : {}) })
  }
  if (f.heat !== null) checks.push(days(num(p.ch), f.heat, 'heat'))
  if (f.frost !== null) checks.push(days(num(p.cf), f.frost, 'frost'))
  if (f.incent !== null) {
    // i1o/i2o/i3o: tax breaks, grants, business offers open to all ages
    const counts = [num(p.i1o), num(p.i2o), num(p.i3o)]
    const pick = f.incent === 'any' ? counts : [counts[{ tax: 0, grant: 1, business: 2 }[f.incent]]]
    const value = pick.some((c) => c === null) ? null : pick.reduce((a: number, b) => a + (b as number), 0)
    checks.push({ crit: 'incent', value, ok: value !== null && value >= 1 })
  }
  // setting: sn nature %, sv July NDVI, sr relief m, sw water %, sl label, sh protected historic centre
  const atLeast = (crit: Crit, value: number | null, min: number) => checks.push({ crit, value, ok: value !== null && value >= min })
  if (f.nature !== null) atLeast('nature', num(p.sn), f.nature)
  if (f.rural !== null) atLeast('rural', num(p.sk), f.rural)
  if (f.green !== null) atLeast('green', num(p.sv), f.green)
  if (f.relief !== null) atLeast('relief', num(p.sr), f.relief)
  if (f.water) atLeast('water', num(p.sw), 1)
  if (f.char) {
    const h = num(p.sh)
    const value = h === null ? null : (p.sl ? 1 : 0) + h
    checks.push({ crit: 'char', value, ok: value !== null && value >= 1 })
  }

  const pop = num(p.pop)
  if (f.pop !== null && pop !== null && pop > f.pop) return { cls: 3, checks }
  const failed = checks.filter((c) => !c.ok)
  if (failed.some((c) => f.must.includes(c.crit))) return { cls: 0, checks }
  return { cls: failed.length === 0 ? 2 : failed.length === 1 ? 1 : 0, checks }
}

const limitText = (l: Limit | null) => (l ? `${l.tier}:${l.max}` : 'off')

/** Query part of the hash: "pop=20000&net=fixed:100&est=1&city=2:60&air=2:90&summer=0&hosp=2:45". */
export function formatHash(f: GemFilters): string {
  return [
    `pop=${f.pop ?? 'any'}`,
    `net=${f.net ? `${f.net.kind}:${f.net.min}` : 'off'}`,
    `est=${f.est ? 1 : 0}`,
    `city=${limitText(f.city)}`,
    `air=${limitText(f.air)}`,
    `summer=${f.summer ? 1 : 0}`,
    `hosp=${limitText(f.hosp)}`,
    `rent=${f.rent ? `${f.rent.kind}:${f.rent.max}` : 'off'}`,
    `buy=${f.buy ? `${f.buy.kind}:${f.buy.max}` : 'off'}`,
    `heat=${f.heat ?? 'off'}`,
    `frost=${f.frost ?? 'off'}`,
    `incent=${f.incent ?? 'off'}`,
    `nature=${f.nature ?? 'off'}`,
    `rural=${f.rural ?? 'off'}`,
    `green=${f.green ?? 'off'}`,
    `char=${f.char ? 1 : 0}`,
    `relief=${f.relief ?? 'off'}`,
    `water=${f.water ? 1 : 0}`,
    ...(f.must.length ? [`must=${f.must.join(',')}`] : []),
  ].join('&')
}

const positive = (s: string | undefined): number | null => {
  const n = Number(s)
  return s && Number.isFinite(n) && n > 0 ? n : null
}

function parseLimit(s: string | null, fallback: Limit | null): Limit | null {
  if (s === null) return fallback
  if (s === 'off') return null
  const [t, m] = s.split(':')
  const tier = Number(t)
  const max = positive(m)
  return (tier === 1 || tier === 2 || tier === 3) && max !== null ? { tier, max } : fallback
}

const parseBool = (s: string | null, fallback: boolean) => (s === '1' ? true : s === '0' ? false : fallback)

function parseIncent(s: string | null, fallback: IncentiveKind | null): IncentiveKind | null {
  if (s === null) return fallback
  if (s === 'off') return null
  return s === 'tax' || s === 'grant' || s === 'business' || s === 'any' ? s : fallback
}

function parseDays(s: string | null, fallback: number | null): number | null {
  if (s === null) return fallback
  if (s === 'off') return null
  return positive(s) ?? fallback
}

function parsePrice(s: string | null, fallback: PriceLimit | null): PriceLimit | null {
  if (s === null) return fallback
  if (s === 'off') return null
  const [kind, m] = s.split(':')
  const max = positive(m)
  return (kind === 'house' || kind === 'flat') && max !== null ? { kind, max } : fallback
}

/** Settings from the hash query; anything missing or unreadable keeps its default. */
export function parseHash(query: string): GemFilters {
  const q = new URLSearchParams(query)
  const d = DEFAULTS
  const popS = q.get('pop')
  const pop = popS === null ? d.pop : popS === 'any' ? null : positive(popS) ?? d.pop
  let net = d.net
  const netS = q.get('net')
  if (netS === 'off') net = null
  else if (netS) {
    const [kind, min] = netS.split(':')
    const m = positive(min)
    if ((kind === 'fixed' || kind === 'mobile' || kind === 'either') && m !== null) net = { kind, min: m }
  }
  return {
    pop,
    net,
    est: parseBool(q.get('est'), d.est),
    city: parseLimit(q.get('city'), d.city),
    air: parseLimit(q.get('air'), d.air),
    summer: parseBool(q.get('summer'), d.summer),
    hosp: parseLimit(q.get('hosp'), d.hosp),
    rent: parsePrice(q.get('rent'), d.rent),
    buy: parsePrice(q.get('buy'), d.buy),
    heat: parseDays(q.get('heat'), d.heat),
    frost: parseDays(q.get('frost'), d.frost),
    incent: parseIncent(q.get('incent'), d.incent),
    nature: parseDays(q.get('nature'), d.nature),
    rural: parseDays(q.get('rural'), d.rural),
    green: parseDays(q.get('green'), d.green),
    char: parseBool(q.get('char'), d.char),
    relief: parseDays(q.get('relief'), d.relief),
    water: parseBool(q.get('water'), d.water),
    must: (q.get('must') ?? '').split(',').filter((c): c is Crit => (CRITS as readonly string[]).includes(c)),
  }
}

export type Dataset = 'cities' | 'airports' | 'internet' | 'hospitals' | 'housing' | 'climate' | 'incentives' | 'setting'

/** Datasets the active criteria read (cities always: it carries the population). */
export function neededData(f: GemFilters): Dataset[] {
  const out: Dataset[] = ['cities']
  if (f.air) out.push('airports')
  if (f.net) out.push('internet')
  if (f.hosp) out.push('hospitals')
  if (f.rent || f.buy) out.push('housing')
  if (f.heat !== null || f.frost !== null) out.push('climate')
  if (f.incent !== null) out.push('incentives')
  if (f.nature !== null || f.rural !== null || f.green !== null || f.char || f.relief !== null || f.water) out.push('setting')
  return out
}

// ---- short code -------------------------------------------------------------------------------
// The whole filter as one number: each setting is a digit whose base is its number of choices
// (mixed radix), written in URL-safe base64 after a version character. About 66 bits: 12 characters
// at most; settings that are off are 0 digits, so most codes are shorter.
// Shared links depend on version 1: never reorder FIELDS or change a choice list without a version 2.
// A new setting can go at the end of FIELDS when its digit 0 means "off" (old codes have a 0 there).

const VERSION = '1'
const B64 = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_'
const NET_KINDS: NetKind[] = ['fixed', 'mobile', 'either']
const HOME_KINDS: HomeKind[] = ['house', 'flat']
const INCENT_KINDS: IncentiveKind[] = ['tax', 'grant', 'business', 'any']

type F = Record<string, unknown>
interface Field { radix: number; put: (f: F) => number; take: (d: number, f: F) => void }

const nearest = (choices: number[], v: number) =>
  choices.reduce((best, c, i) => (Math.abs(c - v) < Math.abs(choices[best] - v) ? i : best), 0)

/** off, or one of the choices */
const optional = (key: string, choices: number[]): Field => ({
  radix: choices.length + 1,
  put: (f) => (f[key] === null ? 0 : 1 + nearest(choices, f[key] as number)),
  take: (d, f) => { f[key] = d === 0 ? null : choices[d - 1] },
})

const flag = (key: string): Field => ({ radix: 2, put: (f) => (f[key] ? 1 : 0), take: (d, f) => { f[key] = d === 1 } })

/** off, or a kind (tier, home or connection type) with one of the choices */
function pair<K>(key: string, kinds: K[], choices: number[], k: string, n: string): Field {
  return {
    radix: 1 + kinds.length * choices.length,
    put: (f) => {
      const v = f[key] as F | null
      return v ? 1 + kinds.indexOf(v[k] as K) * choices.length + nearest(choices, v[n] as number) : 0
    },
    take: (d, f) => {
      f[key] = d === 0 ? null : { [k]: kinds[Math.floor((d - 1) / choices.length)], [n]: choices[(d - 1) % choices.length] }
    },
  }
}

const TIERS: Tier[] = [1, 2, 3]
const FIELDS: Field[] = [
  {
    radix: POP_CHOICES.length + 1,
    put: (f) => (f.pop === null ? POP_CHOICES.length : nearest(POP_CHOICES, f.pop as number)),
    take: (d, f) => { f.pop = d === POP_CHOICES.length ? null : POP_CHOICES[d] },
  },
  pair('net', NET_KINDS, NET_CHOICES, 'kind', 'min'),
  flag('est'),
  pair('city', TIERS, TIME_CHOICES, 'tier', 'max'),
  pair('air', TIERS, TIME_CHOICES, 'tier', 'max'),
  flag('summer'),
  pair('hosp', TIERS, HOSP_TIME_CHOICES, 'tier', 'max'),
  pair('rent', HOME_KINDS, RENT_CHOICES, 'kind', 'max'),
  pair('buy', HOME_KINDS, BUY_CHOICES, 'kind', 'max'),
  optional('heat', HEAT_CHOICES),
  optional('frost', FROST_CHOICES),
  {
    radix: INCENT_KINDS.length + 1,
    put: (f) => (f.incent === null ? 0 : 1 + INCENT_KINDS.indexOf(f.incent as IncentiveKind)),
    take: (d, f) => { f.incent = d === 0 ? null : INCENT_KINDS[d - 1] },
  },
  optional('nature', NATURE_CHOICES),
  optional('rural', RURAL_CHOICES),
  optional('green', GREEN_CHOICES),
  flag('char'),
  optional('relief', RELIEF_CHOICES),
  flag('water'),
  {
    radix: 2 ** CRITS.length,
    put: (f) => CRITS.reduce((bits, c, i) => bits + ((f.must as Crit[]).includes(c) ? 2 ** i : 0), 0),
    take: (d, f) => { f.must = CRITS.filter((_, i) => Math.floor(d / 2 ** i) % 2 === 1) },
  },
]

// Codes with the map view start with "2" and put it in the lowest digits, so a filter with most
// settings off still gives a short code: the centre on a fixed 0.001° grid over Europe (not the
// country's bounds: those may change) and the zoom in half levels. About 37 bits: 6 characters.
export interface View { lng: number; lat: number; zoom: number }
const WITH_VIEW = '2'
const GRID = { lng: [-32, 45], lat: [25, 72], zoom: [2, 16] }
const NLNG = (GRID.lng[1] - GRID.lng[0]) * 1000 + 1
const NLAT = (GRID.lat[1] - GRID.lat[0]) * 1000 + 1
const NZOOM = (GRID.zoom[1] - GRID.zoom[0]) * 2 + 1
const VIEWS = BigInt(NLNG) * BigInt(NLAT) * BigInt(NZOOM)
const clamp = (v: number, [lo, hi]: number[]) => Math.min(hi, Math.max(lo, v))

function viewIndex(v: View): bigint {
  const x = Math.round((clamp(v.lng, GRID.lng) - GRID.lng[0]) * 1000)
  const y = Math.round((clamp(v.lat, GRID.lat) - GRID.lat[0]) * 1000)
  const z = Math.round((clamp(v.zoom, GRID.zoom) - GRID.zoom[0]) * 2)
  return (BigInt(z) * BigInt(NLAT) + BigInt(y)) * BigInt(NLNG) + BigInt(x)
}

function toB64(n: bigint): string {
  let out = ''
  do {
    out = B64[Number(n % 64n)] + out
    n /= 64n
  } while (n > 0n)
  return out
}

function fromB64(s: string): bigint | null {
  let n = 0n
  for (const ch of s) {
    const d = B64.indexOf(ch)
    if (d < 0) return null
    n = n * 64n + BigInt(d)
  }
  return n
}

function viewOf(index: bigint): View {
  const i = Number(index)
  const x = i % NLNG
  const y = Math.floor(i / NLNG) % NLAT
  const z = Math.floor(i / NLNG / NLAT)
  return { lng: (GRID.lng[0] * 1000 + x) / 1000, lat: (GRID.lat[0] * 1000 + y) / 1000, zoom: GRID.zoom[0] + z / 2 }
}

/** The map view alone (links to the other maps): about 6 characters. */
export function encodeViewCode(v: View): string {
  return toB64(viewIndex(v))
}

export function decodeViewCode(code: string): View | null {
  const n = code.length > 0 && code.length <= 8 ? fromB64(code) : null
  return n !== null && n < VIEWS ? viewOf(n) : null
}

/** The filter (and the map view, if given) as a short URL-safe code; values off the choice lists snap
 * to the nearest choice. */
export function encodeGems(f: GemFilters, view?: View | null): string {
  let n = 0n
  for (const field of [...FIELDS].reverse()) n = n * BigInt(field.radix) + BigInt(field.put(f as unknown as F))
  if (view) n = n * VIEWS + viewIndex(view)
  return (view ? WITH_VIEW : VERSION) + toB64(n)
}

function unpack(code: string): { f: GemFilters; view: View | null } | null {
  if ((code[0] !== VERSION && code[0] !== WITH_VIEW) || code.length < 2 || code.length > 20) return null
  let n = fromB64(code.slice(1))
  if (n === null) return null
  let view: View | null = null
  if (code[0] === WITH_VIEW) {
    view = viewOf(n % VIEWS)
    n /= VIEWS
  }
  const f = { ...DEFAULTS } as unknown as F
  for (const field of FIELDS) {
    field.take(Number(n % BigInt(field.radix)), f)
    n /= BigInt(field.radix)
  }
  return n === 0n ? { f: f as unknown as GemFilters, view } : null
}

/** The filter of a short code, or null when the code is not one. */
export function decodeGems(code: string): GemFilters | null {
  return unpack(code)?.f ?? null
}

/** The map view of a short code, or null (no view, or not a code). */
export function decodeView(code: string): View | null {
  return unpack(code)?.view ?? null
}
