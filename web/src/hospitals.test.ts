import { describe, expect, it } from 'vitest'
import { hospitalProps, hospitalTooltip, type HospitalsData } from './hospitals'

const data: HospitalsData = {
  generated_at: '2026-12-03T00:00:00Z',
  params: { arrival: '', max_minutes: 180, source: '', population_year: 2021, notes: [] },
  hospitals: [['GR1', 'General Hospital of Lasithi', '72010101', 35.19, 25.72, 2, null, 1, 0, 50, 'osm']],
  gateways: [['bus:1', 'bus AGIOS NIKOLAOS => KRITSA', 35.2, 25.7]],
  m: {},
}

describe('hospital estimates along bus lines', () => {
  it('reads the bus line index per tier', () => {
    expect(hospitalProps([-1, -1, 42, 0, 42, 0, 2000, [-1, 0, 0]])).toMatchObject({ hm2: 42, hi2: 0, hv2: 0, hv3: 0 })
    expect(hospitalProps([-1, -1, 42, 0, 42, 0, 2000, [-1, 0, 0]])).not.toHaveProperty('hv1')
    expect(hospitalProps([10, 0, 10, 0, 10, 0, 2000, null])).not.toHaveProperty('hv2')
  })

  it('names the bus line in the tooltip', () => {
    const p = { name: 'Kritsá', ...hospitalProps([-1, -1, 42, 0, 42, 0, 2000, [-1, 0, 0]]) }
    const html = hospitalTooltip(data, p, 2, (t) => `${t} min`, () => 'Ágios Nikólaos')
    expect(html).toContain('via bus AGIOS NIKOLAOS =&gt; KRITSA (estimate)')
  })
})
