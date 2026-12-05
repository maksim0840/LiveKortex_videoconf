'use client';

import { createContext, useCallback, useContext, useRef, type ReactNode } from 'react';
import type { ConnectionDetails } from './types';

type ConferenceContextValue = {
  prepare: (details: ConnectionDetails) => void;
  take: (roomName: string) => ConnectionDetails | undefined;
};
const ConferenceContext = createContext<ConferenceContextValue | null>(null);

export function ConferenceProvider({ children }: { children: ReactNode }) {
  const pending = useRef<ConnectionDetails>();
  const prepare = useCallback((details: ConnectionDetails) => {
    pending.current = details;
  }, []);
  const take = useCallback((roomName: string) => {
    const details = pending.current;
    pending.current = undefined;
    return details?.roomName === roomName ? details : undefined;
  }, []);
  return (
    <ConferenceContext.Provider value={{ prepare, take }}>{children}</ConferenceContext.Provider>
  );
}

export function useConference() {
  const context = useContext(ConferenceContext);
  if (!context) throw new Error('ConferenceProvider is required');
  return context;
}
