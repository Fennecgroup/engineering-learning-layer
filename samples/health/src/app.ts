export interface AppRequest {
  method: string;
  path: string;
}

export interface AppResponse {
  status: number;
  body: unknown;
}

export function handle(req: AppRequest): AppResponse {
  if (req.method === "GET" && req.path === "/version") {
    return { status: 200, body: { version: "1.0.0" } };
  }
  return { status: 404, body: { error: "not found" } };
}
