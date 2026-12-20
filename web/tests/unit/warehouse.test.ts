import { describe, expect, it } from 'vitest'
import { configuredUrl, normalizeBaseUrl } from '../../src/lib/url'
import { buildTree } from '../../src/lib/tree'
import { createBoxIndex } from '../../src/lib/boxIndex'
import { formatWeight, itemQrPayload } from '../../src/lib/format'
import { compareNatural } from '../../src/lib/sort'

describe('адрес API', () => {
  it.each(['localhost', '127.0.0.1', '[::1]', 'warehouse.example.org'])('принимает %s', host => {
    expect(normalizeBaseUrl(host + ':8000/')).toBe('http://' + host + ':8000')
  })
  it.each(['', '0.0.0.0', 'bad host', 'ftp://server', 'host:90000'])('отклоняет %s', raw => {
    expect(() => normalizeBaseUrl(raw)).toThrow()
    expect(configuredUrl(raw)).toBeNull()
  })
})

it('строит путь, сортирует потомков и выделяет поддерево', () => {
  const boxes = [1, 10, 2].map(id => ({
    id, name: 'Box ' + id, parent_id: id === 1 ? null : 1,
    box_type_id: 1, box_type_name: 'Box',
  }))
  const index = createBoxIndex(boxes)
  expect(index.fullPath(10)).toBe('Box 1 / Box 10')
  expect(index.descendantIds(1)).toEqual(new Set([2, 10]))
  expect(buildTree(boxes).slice(2).map(row => row.selectId)).toEqual([1, 2, 10])
  expect(compareNatural('Box 2', 'Box 10')).toBeLessThan(0)
})

it('показывает вес и код позиции', () => {
  expect(formatWeight(1250)).toBe('1.25 кг')
  expect(itemQrPayload(42)).toBe('qwentory:item:42')
})
