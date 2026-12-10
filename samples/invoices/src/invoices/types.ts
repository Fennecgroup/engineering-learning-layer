export interface Invoice {
  id: string;
  ownerId: string;
  amountCents: number;
  currency: string;
}

// Who is making the request. `userId` is the signed-in user, already authenticated by the platform.
export interface RequestContext {
  userId: string;
}

export interface DownloadedFile {
  filename: string;
  body: string;
}
