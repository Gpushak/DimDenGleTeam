export const DEFAULT_API_BASE_URL = 'http://127.0.0.1:8000'

export function normalizeBaseUrl(url: string): string {
  let text = url.trim().replace(/\/+$/, '')
  if (!text) throw new Error('Адрес сервера пустой')
  if (!text.includes('://')) text = 'http://' + text
  try {
    const u = new URL(text)
    if (['http:', 'https:'].includes(u.protocol) && u.hostname &&
        !['0.0.0.0', '[::]'].includes(u.hostname) && u.port !== '0' &&
        !u.username && !u.password && !u.search && !u.hash && !/\s/.test(text)) {
      return u.origin + u.pathname.replace(/\/+$/, '')
    }
  } catch {
    // Показываем одинаковую ошибку для некорректного порта и адреса.
  }
  throw new Error('Укажите адрес HTTP(S) и корректный порт')
}

export function configuredUrl(raw: string | null | undefined): string | null {
  try {
    return normalizeBaseUrl(raw ?? '')
  } catch {
    return null
  }
}
