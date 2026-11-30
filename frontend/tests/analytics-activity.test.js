import assert from 'node:assert/strict'
import test from 'node:test'
import { buildActivityQuery, EVENT_LABELS, localDateBounds } from '../src/lib/activity.js'
import { buildAnalyticsQuery, metricFor } from '../src/lib/analytics.js'

test('activity requests serialize event, device, project, date and pagination filters', () => {
  const params = new URLSearchParams(buildActivityQuery({
    event_type: 'telemetry.received', device_id: 7, project_id: 3,
    start: '2026-11-01T00:00:00Z', end: '2026-11-30T23:59:59Z',
  }, { limit: 25, offset: 50 }))
  assert.equal(params.get('event_type'), 'telemetry.received')
  assert.equal(params.get('device_id'), '7')
  assert.equal(params.get('project_id'), '3')
  assert.equal(params.get('limit'), '25')
  assert.equal(params.get('offset'), '50')
})

test('analytics query uses requested range and filters without mock defaults', () => {
  const params = new URLSearchParams(buildAnalyticsQuery({
    startDate: '2026-11-01', endDate: '2026-11-30', device_id: '7', project_id: '3',
  }))
  assert.equal(params.get('device_id'), '7')
  assert.equal(params.get('project_id'), '3')
  assert.equal(new Date(params.get('start')).getDate(), 1)
  assert.equal(new Date(params.get('end')).getDate(), 30)
  assert.deepEqual(localDateBounds('', ''), {})
})

test('missing sensor metrics remain unavailable rather than zero', () => {
  assert.equal(metricFor({}, (name) => name.includes('battery')), null)
  assert.equal(metricFor({ temperature: { average: 22 } }, (name) => name.includes('temperature')).average, 22)
})

test('activity filters include generated alerts and supported event labels', () => {
  assert.equal(EVENT_LABELS['alert.generated'], 'Alert generated')
  assert.equal(EVENT_LABELS['mqtt.connected'], 'MQTT broker connected')
})
