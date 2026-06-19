const API_BASE = '/api'

export async function askSuri(text) {
  const response = await fetch(`${API_BASE}/suri/ask`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ text }),
  })

  if (!response.ok) {
    throw new Error(`Lỗi server: ${response.status}`)
  }

  return response.json()
}
