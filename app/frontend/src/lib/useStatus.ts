import { useEffect, useState } from "react";
import { api } from "./api";
import type { Status } from "./types";

let cache: Promise<Status> | null = null;

/** Model status, fetched once per page load (loads the model on first call). */
export function useStatus() {
  const [status, setStatus] = useState<Status | null>(null);
  const [error, setError] = useState<string | null>(null);
  useEffect(() => {
    cache ??= api.status();
    cache.then(setStatus).catch((e) => { cache = null; setError(String(e.message ?? e)); });
  }, []);
  return { status, error };
}
