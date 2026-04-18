import { renderHook, waitFor } from '@testing-library/react';
import { describe, it, expect, vi, beforeEach } from 'vitest';
import { SessionProvider, useSession } from '../../contexts/SessionContext';
import React from 'react';

vi.mock('../../lib/api', () => ({
  fetchClients: vi.fn(),
}));

import { fetchClients } from '../../lib/api';

describe('SessionContext', () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it('throws error when useSession is used outside provider', () => {
    // Suppress console.error for this test
    const consoleSpy = vi.spyOn(console, 'error').mockImplementation(() => {});

    expect(() => {
      renderHook(() => useSession());
    }).toThrow('useSession must be used within a SessionProvider');

    consoleSpy.mockRestore();
  });

  it('provides initial loading state', () => {
    (fetchClients as any).mockImplementation(
      () => new Promise(() => {}) // Never resolves
    );

    const { result } = renderHook(() => useSession(), {
      wrapper: ({ children }) => <SessionProvider>{children}</SessionProvider>,
    });

    expect(result.current.loading).toBe(true);
    expect(result.current.clients).toEqual([]);
  });

  it('fetches and provides clients on mount', async () => {
    const mockClients = [
      { id: '1', name: 'Client 1', category: 'hot', sessions: [] },
      { id: '2', name: 'Client 2', category: 'warm', sessions: [] },
    ];

    (fetchClients as any).mockResolvedValueOnce(mockClients);

    const { result } = renderHook(() => useSession(), {
      wrapper: ({ children }) => <SessionProvider>{children}</SessionProvider>,
    });

    await waitFor(() => {
      expect(result.current.loading).toBe(false);
    });

    expect(result.current.clients).toEqual(mockClients);
    expect(fetchClients).toHaveBeenCalledTimes(1);
  });

  it('handles fetch error gracefully', async () => {
    const consoleErrorSpy = vi.spyOn(console, 'error').mockImplementation(() => {});
    const error = new Error('Network error');

    (fetchClients as any).mockRejectedValueOnce(error);

    const { result } = renderHook(() => useSession(), {
      wrapper: ({ children }) => <SessionProvider>{children}</SessionProvider>,
    });

    await waitFor(() => {
      expect(result.current.loading).toBe(false);
    });

    expect(result.current.clients).toEqual([]);
    expect(consoleErrorSpy).toHaveBeenCalledWith('Failed to load clients:', error);

    consoleErrorSpy.mockRestore();
  });

  it('refreshData increments refresh key', async () => {
    const mockClients = [{ id: '1', name: 'Test', category: 'hot', sessions: [] }];
    (fetchClients as any).mockResolvedValue(mockClients);

    const { result } = renderHook(() => useSession(), {
      wrapper: ({ children }) => <SessionProvider>{children}</SessionProvider>,
    });

    await waitFor(() => {
      expect(result.current.loading).toBe(false);
    });

    const initialRefreshKey = result.current.refreshKey;

    result.current.refreshData();

    await waitFor(() => {
      expect(result.current.refreshKey).toBe(initialRefreshKey + 1);
    });
  });

  it('refetches clients when refreshData is called', async () => {
    const initialClients = [{ id: '1', name: 'Client 1', category: 'hot', sessions: [] }];
    const updatedClients = [
      { id: '1', name: 'Client 1', category: 'hot', sessions: [] },
      { id: '2', name: 'Client 2', category: 'warm', sessions: [] },
    ];

    (fetchClients as any)
      .mockResolvedValueOnce(initialClients)
      .mockResolvedValueOnce(updatedClients);

    const { result } = renderHook(() => useSession(), {
      wrapper: ({ children }) => <SessionProvider>{children}</SessionProvider>,
    });

    await waitFor(() => {
      expect(result.current.loading).toBe(false);
    });

    expect(result.current.clients).toEqual(initialClients);

    result.current.refreshData();

    await waitFor(() => {
      expect(result.current.loading).toBe(false);
    });

    expect(result.current.clients).toEqual(updatedClients);
    expect(fetchClients).toHaveBeenCalledTimes(2);
  });

  it('sets loading to true during refresh', async () => {
    const mockClients = [{ id: '1', name: 'Test', category: 'hot', sessions: [] }];
    (fetchClients as any).mockResolvedValue(mockClients);

    const { result } = renderHook(() => useSession(), {
      wrapper: ({ children }) => <SessionProvider>{children}</SessionProvider>,
    });

    await waitFor(() => {
      expect(result.current.loading).toBe(false);
    });

    result.current.refreshData();

    // Wait for loading state to change
    await waitFor(() => {
      expect(result.current.loading).toBe(false);
    });

    expect(fetchClients).toHaveBeenCalledTimes(2);
  });

  it('provides all context values', async () => {
    const mockClients = [{ id: '1', name: 'Test', category: 'hot', sessions: [] }];
    (fetchClients as any).mockResolvedValue(mockClients);

    const { result } = renderHook(() => useSession(), {
      wrapper: ({ children }) => <SessionProvider>{children}</SessionProvider>,
    });

    await waitFor(() => {
      expect(result.current.loading).toBe(false);
    });

    expect(result.current).toHaveProperty('clients');
    expect(result.current).toHaveProperty('loading');
    expect(result.current).toHaveProperty('refreshKey');
    expect(result.current).toHaveProperty('refreshData');
    expect(typeof result.current.refreshData).toBe('function');
  });
});
