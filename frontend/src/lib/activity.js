export function buildActivityQuery(filters = {}, pagination = {}) {
  const params = new URLSearchParams()
  for (const key of ['event_type', 'device_id', 'project_id', 'start', 'end']) {
    if (filters[key] !== undefined && filters[key] !== null && filters[key] !== '') params.set(key, String(filters[key]))
  }
  params.set('limit', String(pagination.limit ?? 50))
  params.set('offset', String(pagination.offset ?? 0))
  return params.toString()
}

export function localDateBounds(startDate, endDate) {
  const bounds = {}
  if (startDate) bounds.start = new Date(`${startDate}T00:00:00`).toISOString()
  if (endDate) bounds.end = new Date(`${endDate}T23:59:59.999`).toISOString()
  return bounds
}

export const EVENT_LABELS = {
  'device.registered': 'Device registered', 'device.edited': 'Device updated',
  'device.archived': 'Device archived', 'device.restored': 'Device restored',
  'device.connected': 'Device connected', 'device.disconnected': 'Device disconnected',
  'device.status_changed': 'Device status changed', 'mqtt.connected': 'MQTT broker connected',
  'mqtt.disconnected': 'MQTT broker disconnected', 'mqtt.connection_error': 'MQTT connection issue',
  'telemetry.received': 'Telemetry received', 'project.created': 'Project created',
  'project.edited': 'Project updated', 'project.deleted': 'Project deleted',
  'alert.generated': 'Alert generated', 'alert.acknowledged': 'Alert acknowledged', 'alert.resolved': 'Alert resolved',
  'alert.reopened': 'Alert reopened',
}
