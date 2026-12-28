/** Which data the app is looking at: the sample (null) or this tab's uploaded portfolio. The id lives for the tab only. */
import { useSyncExternalStore } from 'react';

const KEY = 'uploadId';
const listeners = new Set<() => void>();

export const getUploadId = (): string | null => sessionStorage.getItem(KEY);

export function setUploadId(id: string | null): void {
  if (id) sessionStorage.setItem(KEY, id);
  else sessionStorage.removeItem(KEY);
  listeners.forEach((listener) => listener());
}

function subscribe(listener: () => void): () => void {
  listeners.add(listener);
  return () => {
    listeners.delete(listener);
  };
}

export const useUploadId = () => useSyncExternalStore(subscribe, getUploadId);
