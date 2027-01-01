interface ErrorBody {
  error?: { code: string; message: string; fields?: Record<string, string> };
}

/** A refusal from the server, or no answer at all (status 0). */
export class ApiError extends Error {
  constructor(
    readonly status: number,
    readonly code: string,
    message: string,
    readonly fields: Record<string, string> = {},
  ) {
    super(message);
  }
}

export const unreachable = () =>
  new ApiError(0, "unreachable", "Can't reach the server. Check that it's running, then try again.");

export async function api<Result>(
  path: string,
  {
    method = "GET",
    body,
    headers,
  }: { method?: "GET" | "POST" | "PATCH" | "DELETE"; body?: object | FormData; headers?: Record<string, string> } = {},
): Promise<Result> {
  // For a file, the browser writes the content type itself.
  const isForm = body instanceof FormData;
  let response: Response;
  try {
    response = await fetch(`/api${path}`, {
      method,
      headers: { ...(body && !isForm && { "Content-Type": "application/json" }), ...headers },
      body: isForm || !body ? body : JSON.stringify(body),
    });
  } catch {
    throw unreachable();
  }

  if (response.status === 204) return undefined as Result;

  if (!response.ok) throw await refusalFrom(response);
  const answer: unknown = await response.json().catch(() => null);
  if (answer === null) throw unreachable();
  return answer as Result;
}

/** Every error from our API has one shape. Anything else came from something in between. */
export async function refusalFrom(response: Response): Promise<ApiError> {
  const body = (await response.json().catch(() => null)) as ErrorBody | null;
  return body?.error
    ? new ApiError(response.status, body.error.code, body.error.message, body.error.fields)
    : unreachable();
}

export function asApiError(error: unknown): ApiError {
  return error instanceof ApiError
    ? error
    : new ApiError(0, "unknown", "Something went wrong. Reload the page and try again.");
}
