const KEY = 'token'
export const getToken = () => sessionStorage.getItem(KEY)
export const setToken = (token: string) => sessionStorage.setItem(KEY, token)
export const clearToken = () => sessionStorage.removeItem(KEY)

export class ApiError extends Error {
  status: number
  constructor(message: string, status: number) {
    super(message)
    this.status = status
  }
}

export const errorText = (error: unknown) =>
  error instanceof Error ? error.message : 'Something went wrong. Try again.'

/** Call the API. Pass an object as `body` to send JSON, or URLSearchParams or FormData to send a form. */
export async function api<T>(path: string, method = 'GET', body?: object): Promise<T> {
  const headers: Record<string, string> = {}
  const token = getToken()
  if (token) headers.Authorization = `Bearer ${token}`
  const isForm = body instanceof URLSearchParams || body instanceof FormData
  if (body && !isForm) headers['Content-Type'] = 'application/json'

  let response: Response
  try {
    response = await fetch(`/api${path}`, {
      method,
      headers,
      body: isForm ? body : body && JSON.stringify(body),
    })
  } catch {
    throw new ApiError('Could not reach the server. Check your connection and try again.', 0)
  }
  if (response.status === 204) return undefined as T
  const data = await response.json().catch(() => ({}))
  if (!response.ok) {
    const detail: unknown = data.detail
    const message = Array.isArray(detail)
      ? detail.map((d: { loc: string[]; msg: string }) => `${d.loc.at(-1)}: ${d.msg}`).join('. ')
      : typeof detail === 'string'
        ? detail
        : 'Something went wrong. Try again.'
    throw new ApiError(message, response.status)
  }
  return data as T
}

export async function getPhoto(reportId: string): Promise<Blob> {
  const response = await fetch(`/api/reports/${reportId}/photo`, {
    headers: { Authorization: `Bearer ${getToken()}` },
  })
  if (!response.ok) throw new ApiError('The photo could not be loaded.', response.status)
  return response.blob()
}

export function getPosition(): Promise<{ latitude: number; longitude: number }> {
  return new Promise((resolve, reject) => {
    if (!navigator.geolocation) {
      reject(new Error('This browser cannot share your location. Enter it by hand.'))
      return
    }
    navigator.geolocation.getCurrentPosition(
      ({ coords }) => resolve({ latitude: coords.latitude, longitude: coords.longitude }),
      () => reject(new Error('Your location is not available. Enter it by hand.')),
      { timeout: 10000 },
    )
  })
}
