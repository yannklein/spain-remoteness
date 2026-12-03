import { describe, expect, it } from 'vitest'
import { googleMapsUrl } from './country'

describe('googleMapsUrl', () => {
  it('searches the name and country around the clicked point', () => {
    expect(googleMapsUrl('Mýrina', 'Greece', 25.0623, 39.8761)).toBe(
      'https://www.google.com/maps/search/M%C3%BDrina%2C%20Greece/@39.87610,25.06230,13z',
    )
  })
})
