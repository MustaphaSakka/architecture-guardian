/** Build a fetch Response lookalike without relying on jsdom implementations. */
export function jsonResponse(
  body: unknown,
  status = 200,
  contentType = 'application/json',
): Response {
  return {
    ok: status >= 200 && status < 300,
    status,
    headers: {
      get: (name: string) => (name.toLowerCase() === 'content-type' ? contentType : null),
    },
    json: async () => body,
    text: async () => (typeof body === 'string' ? body : JSON.stringify(body)),
  } as unknown as Response
}

/** Build a text fetch response with optional content disposition. */
export function textResponse(
  body: string,
  status = 200,
  contentType = 'text/markdown',
  contentDisposition: string | null = null,
): Response {
  return {
    ok: status >= 200 && status < 300,
    status,
    headers: {
      get: (name: string) => {
        const normalized = name.toLowerCase()
        if (normalized === 'content-type') {
          return contentType
        }
        if (normalized === 'content-disposition') {
          return contentDisposition
        }
        return null
      },
    },
    json: async () => JSON.parse(body) as unknown,
    text: async () => body,
  } as unknown as Response
}
