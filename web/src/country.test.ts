import { describe, expect, it } from 'vitest'
import { googleMapsUrl, viaText } from './country'

describe('googleMapsUrl', () => {
  it('searches the name and country around the clicked point', () => {
    expect(googleMapsUrl('Mýrina', 'Greece', 25.0623, 39.8761)).toBe(
      'https://www.google.com/maps/search/M%C3%BDrina%2C%20Greece/@39.87610,25.06230,13z',
    )
  })
})

describe('viaText', () => {
  it('escapes names that come from OpenStreetMap', () => {
    expect(viaText([['bus:1', 'bus A => <b>B</b> & C', 0, 0]], 0)).toBe(
      ' <span class="muted">via bus A =&gt; &lt;b&gt;B&lt;/b&gt; &amp; C (estimate)</span>',
    )
  })
})
