import { localDateBounds } from './activity.js'

export function buildAnalyticsQuery(filters = {}) {
  const params = new URLSearchParams(localDateBounds(filters.startDate, filters.endDate))
  if (filters.device_id) params.set('device_id', String(filters.device_id))
  if (filters.project_id) params.set('project_id', String(filters.project_id))
  return params.toString()
}

export function metricFor(sensors = {}, predicate) {
  return Object.entries(sensors).find(([name]) => predicate(name))?.[1] ?? null
}
