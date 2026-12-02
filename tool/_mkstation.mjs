import fs from 'node:fs'

// 造一个最小 Overpass 响应：1 栋普通楼 + 1 个火车站 + 1 个地铁站节点 + 1 条围栏 + 1 条路
const lat = 26.8726
const lon = 100.23
const dLat = 0.0001 // ≈11 m
const dLon = 0.0001 // ≈10 m
const ring = (cx, cy, w, h) => [
  [cx - w, cy - h], [cx + w, cy - h], [cx + w, cy + h], [cx - w, cy + h], [cx - w, cy - h],
]

const elements = [
  {
    type: 'way', id: 1, tags: { building: 'yes', 'building:levels': '3' },
    geometry: ring(lat, lon, dLat * 2, dLon * 2).map(([a, b]) => ({ lat: a, lon: b })),
  },
  {
    type: 'way', id: 2, tags: { building: 'yes', railway: 'station', name: '测试火车站' },
    geometry: ring(lat + 0.0006, lon, dLat * 3, dLon * 3).map(([a, b]) => ({ lat: a, lon: b })),
  },
  {
    type: 'node', id: 3, lat: lat - 0.0007, lon: lon + 0.0002,
    tags: { station: 'subway', name: '测试地铁站', public_transport: 'station' },
  },
  {
    type: 'way', id: 4, tags: { barrier: 'fence' },
    geometry: [[lat + 0.0002, lon - 0.0008], [lat + 0.0002, lon + 0.0008]].map(([a, b]) => ({ lat: a, lon: b })),
  },
  {
    type: 'way', id: 5, tags: { highway: 'residential' },
    geometry: [[lat - 0.001, lon - 0.0005], [lat + 0.001, lon + 0.0005]].map(([a, b]) => ({ lat: a, lon: b })),
  },
]

fs.writeFileSync('tool/.cache/osm-synthetic-station.json', JSON.stringify({ elements }, null, 1))
console.log('written', elements.length, 'elements')
