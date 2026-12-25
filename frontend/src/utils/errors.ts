interface ApiError {
  response?: {
    status?: number;
    data?: { error?: string; message?: string; detail?: string };
  };
}

const isApiError = (err: unknown): err is ApiError =>
  typeof err === "object" && err !== null && "response" in err;

export const extractError = (err: unknown, fallback: string): string => {
  if (!isApiError(err)) return fallback;

  const { status, data } = err.response ?? {};

  if (data?.error)   return data.error;
  if (data?.message) return data.message;
  if (data?.detail)  return data.detail;

  if (status === 429) {
    return "Too many attempts. Please wait a moment before trying again.";
  }

  return fallback;
};