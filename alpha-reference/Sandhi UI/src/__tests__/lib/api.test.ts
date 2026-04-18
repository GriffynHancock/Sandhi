import { describe, it, expect, vi, beforeEach } from 'vitest';
import {
  fetchClients,
  searchClients,
  searchLocations,
  createBooking,
  createClient,
  updateClient,
  fetchAppointments,
  previewQueue,
  enqueueMessages,
  getSystemTime,
} from '../../lib/api';

describe('API Functions', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    global.fetch = vi.fn();
  });

  describe('getSystemTime', () => {
    it('fetches system time successfully', async () => {
      const mockSystemTime = {
        iso: '2024-03-15T10:00:00Z',
        date: '2024-03-15',
        time: '10:00:00',
        day: 15,
        month: 3,
        year: 2024,
        dayOfWeek: 'Friday',
      };

      (global.fetch as any).mockResolvedValueOnce({
        ok: true,
        json: async () => mockSystemTime,
      });

      const result = await getSystemTime();

      expect(global.fetch).toHaveBeenCalledWith('http://localhost:8001/api/now');
      expect(result).toEqual(mockSystemTime);
    });

    it('throws error when system time request fails', async () => {
      (global.fetch as any).mockResolvedValueOnce({
        ok: false,
      });

      await expect(getSystemTime()).rejects.toThrow('Failed to fetch system time');
    });
  });

  describe('fetchClients', () => {
    it('fetches clients successfully', async () => {
      const mockClients = [
        { id: '1', name: 'Client 1', category: 'hot' },
        { id: '2', name: 'Client 2', category: 'warm' },
      ];

      (global.fetch as any).mockResolvedValueOnce({
        ok: true,
        json: async () => mockClients,
      });

      const result = await fetchClients();

      expect(global.fetch).toHaveBeenCalledWith('http://localhost:8001/api/clients');
      expect(result).toEqual(mockClients);
    });

    it('throws error when fetch fails', async () => {
      (global.fetch as any).mockResolvedValueOnce({
        ok: false,
      });

      await expect(fetchClients()).rejects.toThrow('Failed to fetch clients');
    });
  });

  describe('searchClients', () => {
    it('searches clients successfully', async () => {
      const mockResults = [{ id: '1', name: 'John Doe', category: 'hot' }];

      (global.fetch as any).mockResolvedValueOnce({
        ok: true,
        json: async () => mockResults,
      });

      const result = await searchClients('John');

      expect(global.fetch).toHaveBeenCalledWith(
        'http://localhost:8001/api/clients/search?q=John'
      );
      expect(result).toEqual(mockResults);
    });

    it('encodes search query properly', async () => {
      (global.fetch as any).mockResolvedValueOnce({
        ok: true,
        json: async () => [],
      });

      await searchClients('test query with spaces');

      expect(global.fetch).toHaveBeenCalledWith(
        'http://localhost:8001/api/clients/search?q=test%20query%20with%20spaces'
      );
    });

    it('returns empty array on failure', async () => {
      (global.fetch as any).mockResolvedValueOnce({
        ok: false,
      });

      const result = await searchClients('test');

      expect(result).toEqual([]);
    });
  });

  describe('searchLocations', () => {
    it('searches locations successfully', async () => {
      const mockLocations = [
        { id: 1, country: 'USA', city: 'New York', lat: 40.7128, lon: -74.0060, timezone: 'America/New_York' },
      ];

      (global.fetch as any).mockResolvedValueOnce({
        ok: true,
        json: async () => mockLocations,
      });

      const result = await searchLocations('New York');

      expect(global.fetch).toHaveBeenCalledWith(
        'http://localhost:8001/api/locations?q=New%20York'
      );
      expect(result).toEqual(mockLocations);
    });

    it('returns empty array on failure', async () => {
      (global.fetch as any).mockResolvedValueOnce({
        ok: false,
      });

      const result = await searchLocations('test');

      expect(result).toEqual([]);
    });
  });

  describe('createBooking', () => {
    it('creates booking successfully', async () => {
      const bookingData = {
        clientId: '1',
        datetime: '2024-03-15T10:00:00Z',
        serviceType: 'Consultation',
        location: 'Virtual',
        isPaid: true,
        notes: 'Test booking',
      };

      const mockResponse = { id: '123', ...bookingData };

      (global.fetch as any).mockResolvedValueOnce({
        ok: true,
        json: async () => mockResponse,
      });

      const result = await createBooking(bookingData);

      expect(global.fetch).toHaveBeenCalledWith(
        'http://localhost:8001/api/bookings',
        {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify(bookingData),
        }
      );
      expect(result).toEqual(mockResponse);
    });

    it('throws error when booking creation fails', async () => {
      (global.fetch as any).mockResolvedValueOnce({
        ok: false,
      });

      await expect(
        createBooking({
          clientId: '1',
          datetime: '2024-03-15T10:00:00Z',
          serviceType: 'Test',
          location: 'Virtual',
          isPaid: false,
        })
      ).rejects.toThrow('Failed to create booking');
    });
  });

  describe('createClient', () => {
    it('creates client successfully', async () => {
      const clientData = {
        name: 'New Client',
        email: 'new@example.com',
        category: 'warm' as const,
      };

      const mockResponse = { id: '999', ...clientData };

      (global.fetch as any).mockResolvedValueOnce({
        ok: true,
        json: async () => mockResponse,
      });

      const result = await createClient(clientData);

      expect(global.fetch).toHaveBeenCalledWith(
        'http://localhost:8001/api/clients',
        {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify(clientData),
        }
      );
      expect(result).toEqual(mockResponse);
    });

    it('throws error when client creation fails', async () => {
      (global.fetch as any).mockResolvedValueOnce({
        ok: false,
      });

      await expect(createClient({ name: 'Test', category: 'hot' })).rejects.toThrow(
        'Failed to create client'
      );
    });
  });

  describe('updateClient', () => {
    it('updates client successfully', async () => {
      const updateData = { name: 'Updated Name' };
      const mockResponse = { id: '1', name: 'Updated Name' };

      (global.fetch as any).mockResolvedValueOnce({
        ok: true,
        json: async () => mockResponse,
      });

      const result = await updateClient('1', updateData);

      expect(global.fetch).toHaveBeenCalledWith(
        'http://localhost:8001/api/clients/1',
        {
          method: 'PATCH',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify(updateData),
        }
      );
      expect(result).toEqual(mockResponse);
    });

    it('throws error when update fails', async () => {
      (global.fetch as any).mockResolvedValueOnce({
        ok: false,
      });

      await expect(updateClient('1', { name: 'Test' })).rejects.toThrow(
        'Failed to update client'
      );
    });
  });

  describe('fetchAppointments', () => {
    it('fetches appointments for a specific month', async () => {
      const mockMonthData = {
        1: [{ clientId: '1', clientName: 'Test', time: '10:00', color: 'blue', serviceType: 'Consultation' }],
        15: [{ clientId: '2', clientName: 'Test2', time: '14:00', color: 'green', serviceType: 'Reading' }],
      };

      (global.fetch as any).mockResolvedValueOnce({
        ok: true,
        json: async () => mockMonthData,
      });

      const result = await fetchAppointments(3, 2024);

      expect(global.fetch).toHaveBeenCalledWith(
        'http://localhost:8001/api/appointments?month=3&year=2024'
      );
      expect(result).toEqual(mockMonthData);
    });

    it('throws error when fetch fails', async () => {
      (global.fetch as any).mockResolvedValueOnce({
        ok: false,
      });

      await expect(fetchAppointments(3, 2024)).rejects.toThrow(
        'Failed to fetch appointments'
      );
    });
  });

  describe('previewQueue', () => {
    it('generates queue preview successfully', async () => {
      const clientIds = [1, 2, 3];
      const events = [{ type: 'email', template: 'welcome' }];
      const mockResponse = { previews: [] };

      (global.fetch as any).mockResolvedValueOnce({
        ok: true,
        json: async () => mockResponse,
      });

      const result = await previewQueue(clientIds, events, 7, 'days');

      expect(global.fetch).toHaveBeenCalledWith(
        'http://localhost:8001/api/queue/preview',
        {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            clientIds,
            events,
            durationValue: 7,
            durationUnit: 'days',
          }),
        }
      );
      expect(result).toEqual(mockResponse);
    });

    it('throws error when preview generation fails', async () => {
      (global.fetch as any).mockResolvedValueOnce({
        ok: false,
      });

      await expect(previewQueue([1], [])).rejects.toThrow('Failed to generate previews');
    });
  });

  describe('enqueueMessages', () => {
    it('enqueues messages successfully', async () => {
      const clientIds = [1, 2];
      const events = [{ type: 'sms', template: 'reminder' }];
      const mockResponse = { queued: 2 };

      (global.fetch as any).mockResolvedValueOnce({
        ok: true,
        json: async () => mockResponse,
      });

      const result = await enqueueMessages(clientIds, events);

      expect(global.fetch).toHaveBeenCalledWith(
        'http://localhost:8001/api/queue',
        {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ clientIds, events }),
        }
      );
      expect(result).toEqual(mockResponse);
    });

    it('throws error when enqueue fails', async () => {
      (global.fetch as any).mockResolvedValueOnce({
        ok: false,
      });

      await expect(enqueueMessages([1], [])).rejects.toThrow('Failed to enqueue messages');
    });
  });
});
