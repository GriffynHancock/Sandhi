import { Client, MonthData, Location } from '../types/client';

const API_BASE = import.meta.env.VITE_API_BASE || 'http://localhost:8001/api';
export const API_ORIGIN = API_BASE.replace(/\/api$/, '');
export const assetUrl = (path?: string | null) =>
  !path ? undefined : path.startsWith('http') ? path : `${API_ORIGIN}${path}`;

export interface SystemTime {
  iso: string;
  date: string;
  time: string;
  day: number;
  month: number;
  year: number;
  dayOfWeek: string;
}

export async function getSystemTime(): Promise<SystemTime> {
  const response = await fetch(`${API_BASE}/now`);
  if (!response.ok) throw new Error('Failed to fetch system time');
  return response.json();
}

export async function fetchClients(): Promise<Client[]> {
  const response = await fetch(`${API_BASE}/clients`);
  if (!response.ok) throw new Error('Failed to fetch clients');
  return response.json();
}

export async function searchClients(query: string): Promise<Client[]> {
  const response = await fetch(`${API_BASE}/clients/search?q=${encodeURIComponent(query)}`);
  if (!response.ok) return [];
  return response.json();
}

export async function searchLocations(query: string): Promise<Location[]> {
  const response = await fetch(`${API_BASE}/locations?q=${encodeURIComponent(query)}`);
  if (!response.ok) return [];
  return response.json();
}

export interface BookingData {
  clientId: string;
  datetime: string;
  serviceType: string;
  location: string;
  isPaid: boolean;
  notes?: string;
}

export async function createBooking(data: BookingData): Promise<any> {
  const response = await fetch(`${API_BASE}/bookings`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data)
  });
  if (!response.ok) throw new Error('Failed to create booking');
  return response.json();
}

export async function createClient(data: Partial<Client>): Promise<any> {
  const response = await fetch(`${API_BASE}/clients`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data)
  });
  if (!response.ok) throw new Error('Failed to create client');
  return response.json();
}

export async function updateClient(id: string, data: Partial<Client>): Promise<any> {
  const response = await fetch(`${API_BASE}/clients/${id}`, {
    method: 'PATCH',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data)
  });
  if (!response.ok) throw new Error('Failed to update client');
  return response.json();
}

export async function uploadClientPhoto(id: string, file: File): Promise<{ photo: string }> {
  const form = new FormData();
  form.append('file', file);
  const response = await fetch(`${API_BASE}/clients/${id}/photo`, { method: 'POST', body: form });
  if (!response.ok) throw new Error('Failed to upload photo');
  return response.json();
}

export async function uploadClientChart(id: string, file: File): Promise<{ charts: string[]; added: string }> {
  const form = new FormData();
  form.append('file', file);
  const response = await fetch(`${API_BASE}/clients/${id}/charts`, { method: 'POST', body: form });
  if (!response.ok) throw new Error('Failed to upload chart');
  return response.json();
}

export async function deleteClientChart(id: string, url: string): Promise<{ charts: string[] }> {
  const response = await fetch(`${API_BASE}/clients/${id}/charts`, {
    method: 'DELETE',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ url }),
  });
  if (!response.ok) throw new Error('Failed to delete chart');
  return response.json();
}

export async function fetchAppointments(month: number, year: number): Promise<MonthData> {
  const response = await fetch(`${API_BASE}/appointments?month=${month}&year=${year}`);
  if (!response.ok) throw new Error('Failed to fetch appointments');
  return response.json();
}

export async function previewQueue(clientIds: number[], events: any[], durationValue?: number, durationUnit?: string): Promise<any> {
  const response = await fetch(`${API_BASE}/queue/preview`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ clientIds, events, durationValue, durationUnit })
  });
  if (!response.ok) throw new Error('Failed to generate previews');
  return response.json();
}

export async function enqueueMessages(clientIds: number[], events: any[]): Promise<any> {
  const response = await fetch(`${API_BASE}/queue`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ clientIds, events })
  });
  if (!response.ok) throw new Error('Failed to enqueue messages');
  return response.json();
}

// Communication pipeline APIs
export interface CommsStatus {
  queue: {
    queued: number;
    reserved: number;
    sent: number;
    failed: number;
    cancelled: number;
  };
  providers: {
    email: { valid: boolean; provider: string };
    sms: { valid: boolean; provider: string };
  };
}

export async function getCommsStatus(): Promise<CommsStatus> {
  const response = await fetch(`${API_BASE}/comms/status`);
  if (!response.ok) throw new Error('Failed to fetch comms status');
  return response.json();
}

export interface ProcessQueueResult {
  processed: number;
  sent: number;
  failed: number;
  retried: number;
}

export async function processQueue(dryRun = false, batchSize = 10): Promise<ProcessQueueResult> {
  const response = await fetch(`${API_BASE}/comms/send-now?dry_run=${dryRun}&batch_size=${batchSize}`, {
    method: 'POST',
  });
  if (!response.ok) throw new Error('Failed to process queue');
  return response.json();
}

export interface TestMessageParams {
  channel: 'email' | 'sms';
  recipient: string;
  subject?: string;
  body: string;
  dry_run?: boolean;
}

export interface TestMessageResult {
  success: boolean;
  provider_id: string;
  status: string;
}

export async function sendTestMessage(params: TestMessageParams): Promise<TestMessageResult> {
  const response = await fetch(`${API_BASE}/comms/test-send`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(params)
  });
  if (!response.ok) throw new Error('Failed to send test message');
  return response.json();
}

export interface CommsLog {
  id: number;
  message_id: number;
  channel: string;
  recipient: string;
  status: string;
  provider_id: string;
  error: string | null;
  created_at: string;
}

export async function fetchCommsLogs(limit = 50): Promise<CommsLog[]> {
  const response = await fetch(`${API_BASE}/comms/logs?limit=${limit}`);
  if (!response.ok) throw new Error('Failed to fetch comms logs');
  return response.json();
}

export interface QueuedMessage {
  id: number;
  clientId: number;
  clientName: string;
  subject: string;
  body: string;
  status: string;
  scheduledFor: string | null;
  template: string;
  createdAt: string;
  priority: number;
}

export async function fetchQueuedMessages(params?: {
  clientId?: number;
  status?: string;
  limit?: number;
}): Promise<QueuedMessage[]> {
  const qs = new URLSearchParams();
  if (params?.clientId) qs.set('clientId', String(params.clientId));
  if (params?.status) qs.set('status', params.status);
  if (params?.limit) qs.set('limit', String(params.limit));
  const response = await fetch(`${API_BASE}/queue?${qs.toString()}`);
  if (!response.ok) throw new Error('Failed to fetch queue');
  return response.json();
}

export async function cancelQueuedMessage(messageId: number): Promise<void> {
  const response = await fetch(`${API_BASE}/queue/${messageId}/cancel`, {
    method: 'PATCH',
  });
  if (!response.ok) throw new Error('Failed to cancel message');
}

// --- Settings API ---

export interface SettingEntry {
  label: string;
  sensitive: boolean;
  value?: string;   // present when not sensitive
  set?: boolean;    // present when sensitive
}

export interface SettingsResponse {
  [key: string]: SettingEntry | any;
  _smsgate_status: {
    connected: boolean;
    host?: string;
    port?: number;
    reason?: string;
  };
}

export async function fetchSettings(): Promise<SettingsResponse> {
  const response = await fetch(`${API_BASE}/settings`);
  if (!response.ok) throw new Error('Failed to fetch settings');
  return response.json();
}

export async function updateSettings(updates: Record<string, string>): Promise<void> {
  const response = await fetch(`${API_BASE}/settings`, {
    method: 'PATCH',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(updates),
  });
  if (!response.ok) throw new Error('Failed to update settings');
}

export async function pingSmGateway(): Promise<{ connected: boolean; host?: string; reason?: string }> {
  const response = await fetch(`${API_BASE}/settings/smsgate/ping`);
  if (!response.ok) throw new Error('Failed to ping gateway');
  return response.json();
}

export async function fetchSmsGateQr(): Promise<{ data_uri: string }> {
  const response = await fetch(`${API_BASE}/settings/smsgate/qr`);
  if (!response.ok) throw new Error('Failed to generate QR code');
  return response.json();
}