export async function request(url, method = 'GET', body) {
  const response = await fetch(`/api${url}`, {
    method,
    ...(body === undefined ? {} : {
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body),
    }),
  })
  if (response.status === 204) return null
  const data = response.headers.get('content-type')?.includes('application/json')
    ? await response.json() : await response.text()
  if (!response.ok) {
    const detail = data.detail ?? data
    const message = Array.isArray(detail)
      ? detail.map(item => `${item.loc.join('.')}: ${item.msg}`).join('\n')
      : String(detail)
    const error = new Error(`${response.status} · ${message}`)
    error.detail = detail
    throw error
  }
  return data
}

export function pathUrl(procedureId, pathId) {
  return `/procedures/${encodeURIComponent(procedureId)}/paths/${encodeURIComponent(pathId)}`
}
