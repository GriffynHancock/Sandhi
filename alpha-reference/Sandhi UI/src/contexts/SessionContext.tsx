import React, { createContext, useContext, useState, useEffect, ReactNode } from 'react';
import { Client } from '../types/client';
import { fetchClients } from '../lib/api';

interface SessionContextType {
  clients: Client[];
  loading: boolean;
  refreshKey: number;
  refreshData: () => void;
}

const SessionContext = createContext<SessionContextType | undefined>(undefined);

export function SessionProvider({ children }: { children: ReactNode }) {
  const [clients, setClients] = useState<Client[]>([]);
  const [loading, setLoading] = useState(true);
  const [refreshKey, setRefreshKey] = useState(0);

  const refreshData = () => setRefreshKey(prev => prev + 1);

  useEffect(() => {
    setLoading(true);
    fetchClients()
      .then(data => {
        setClients(data);
        setLoading(false);
      })
      .catch(err => {
        console.error("Failed to load clients:", err);
        setLoading(false);
      });
  }, [refreshKey]);

  return (
    <SessionContext.Provider value={{ clients, loading, refreshKey, refreshData }}>
      {children}
    </SessionContext.Provider>
  );
}

export function useSession() {
  const context = useContext(SessionContext);
  if (context === undefined) {
    throw new Error('useSession must be used within a SessionProvider');
  }
  return context;
}
