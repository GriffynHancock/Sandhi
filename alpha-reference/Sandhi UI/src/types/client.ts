export type ZodiacSign = 'aries' | 'taurus' | 'gemini' | 'cancer' | 'leo' | 'virgo' | 'libra' | 'scorpio' | 'sagittarius' | 'capricorn' | 'aquarius' | 'pisces';
export type Category = 'cold' | 'warm' | 'hot' | 'Came to Workshop' | 'Local' | 'High Profile' | 'VIP Clients' | 'Repeat Customers' | 'Pending Follow-up' | 'Workshop Leads';

export interface Session {
  date: string;
  notes: string;
}

export interface UpcomingBooking {
  date: string;
  time: string;
  daysAway: number;
  location: string;
  paid: boolean;
  notes: string;
}

export interface Client {
  id: string;
  name: string;
  email?: string;
  phone?: string;
  photo?: string | null;
  charts?: string[];
  natalSign?: ZodiacSign;
  solarSign?: ZodiacSign;
  lunarSign?: ZodiacSign;
  category: Category;
  birthDate?: string; // YYYY-MM-DD
  birthTime?: string; // HH:MM
  birthPlace?: string;
  currentLocation?: string;
  summary?: string;
  sessions: Session[];
  upcomingBookings?: UpcomingBooking[];
  chart_id?: number;
}

export interface Appointment {
  clientId: string;
  clientName: string;
  time: string;
  color: string;
  serviceType: string;
}

export interface MonthData {
  [day: number]: Appointment[];
}

export interface Location {
  id?: number;
  country: string;
  city: string;
  lat: number;
  lon: number;
  timezone: string;
}
