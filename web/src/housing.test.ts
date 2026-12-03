import { describe, expect, it } from 'vitest'
import { housingHeadline, housingTooltip } from './housing'

describe('housing tooltip', () => {
  it('shows one "any home" line with appraisals for Spanish all-dwellings values', () => {
    const html = housingTooltip({ name: 'Teruel', rh: 4, srh: 0, nrh: 188, bh: 1810, bf: 1810, sbh: 0, sbf: 0, nbh: 97, nbf: 97 }, true)
    expect(html).toContain('Buy, any home')
    expect(html).toContain('97 appraisals')
    expect(html).not.toContain('Buy, flat')
    expect(html).not.toContain('sales')
  })
  it('keeps house and flat apart where the data has both', () => {
    const html = housingTooltip({ name: 'Guéret', bh: 1170, bf: 960, sbh: 0, sbf: 0, nbh: 520, nbf: 317 }, false)
    expect(html).toContain('Buy, house')
    expect(html).toContain('Buy, flat')
    expect(html).toContain('520 sales')
  })
})

describe('Greece: tax values', () => {
  it('tooltip shows one tax value and no rent lines', () => {
    const t = housingTooltip({ name: 'Kritsá', pop: 2630, bh: 750, bf: 750, sbh: 0, sbf: 0, nbh: 7 }, true, true)
    expect(t).toContain('Tax value, any home: <b>€750/m²</b>')
    expect(t).toContain('7 zones')
    expect(t).toContain('market prices are higher')
    expect(t).not.toContain('Rent')
  })
  it('headline speaks of the tax value, not of a sale', () => {
    const d = { generated_at: '', params: { sources: [], notes: [], nearby_km: 10, population_year: 2021, buy_all_dwellings: true, buy_tax_value: true },
      m: { a: [null, null, 600, 600, null, null, 0, 0, null, null, 5, 5, 500] } }
    expect(housingHeadline(d, 2, false)).toContain('the official tax value is under <b>€600/m²</b>')
  })
})
