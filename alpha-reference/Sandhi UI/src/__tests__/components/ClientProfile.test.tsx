import { render, screen } from '@testing-library/react';
import { describe, it, expect, vi } from 'vitest';
import { ClientProfile } from '../../components/ClientProfile';
import { Client } from '../../types/client';

vi.mock('../../components/SessionTimeline', () => ({
  SessionTimeline: ({ sessions }: any) => (
    <div data-testid="session-timeline">
      {sessions.map((s: any, i: number) => (
        <div key={i}>{s.date}</div>
      ))}
    </div>
  ),
}));

describe('ClientProfile', () => {
  const mockClient: Client = {
    id: '1',
    name: 'John Doe',
    email: 'john@example.com',
    phone: '+1234567890',
    natalSign: 'aries',
    solarSign: 'taurus',
    lunarSign: 'gemini',
    category: 'hot',
    birthDate: '1990-01-15',
    birthPlace: 'New York, USA',
    currentLocation: 'Los Angeles, USA',
    summary: 'A dedicated practitioner seeking spiritual growth.',
    sessions: [
      { date: '2024-01-15', notes: 'First session notes' },
      { date: '2024-02-20', notes: 'Second session notes' },
    ],
    upcomingBookings: [
      {
        date: '2024-05-01',
        time: '10:00 AM',
        daysAway: 15,
        location: 'Virtual',
        paid: true,
        notes: 'Regular consultation',
      },
    ],
  };

  it('renders placeholder when no client is selected', () => {
    render(<ClientProfile client={null} />);

    expect(screen.getByText(/Select Identity/i)).toBeInTheDocument();
  });

  it('renders client name', () => {
    render(<ClientProfile client={mockClient} />);

    expect(screen.getByText('John Doe')).toBeInTheDocument();
  });

  it('renders client email', () => {
    render(<ClientProfile client={mockClient} />);

    expect(screen.getByText('john@example.com')).toBeInTheDocument();
  });

  it('renders client phone', () => {
    render(<ClientProfile client={mockClient} />);

    expect(screen.getByText('+1234567890')).toBeInTheDocument();
  });

  it('renders client birth place', () => {
    render(<ClientProfile client={mockClient} />);

    expect(screen.getByText(/New York, USA/i)).toBeInTheDocument();
  });

  it('renders client current location', () => {
    render(<ClientProfile client={mockClient} />);

    expect(screen.getByText(/Los Angeles, USA/i)).toBeInTheDocument();
  });

  it('renders client summary', () => {
    render(<ClientProfile client={mockClient} />);

    expect(screen.getByText(/A dedicated practitioner seeking spiritual growth/i)).toBeInTheDocument();
  });

  it('renders three zodiac sign icons', () => {
    render(<ClientProfile client={mockClient} />);

    expect(screen.getByTitle('Aries')).toBeInTheDocument();
    expect(screen.getByTitle('Taurus')).toBeInTheDocument();
    expect(screen.getByTitle('Gemini')).toBeInTheDocument();
  });

  it('renders upcoming bookings section when bookings exist', () => {
    render(<ClientProfile client={mockClient} />);

    expect(screen.getByText(/Manifesting Schedule/i)).toBeInTheDocument();
    expect(screen.getByText('2024-05-01')).toBeInTheDocument();
    expect(screen.getByText(/10:00 AM/i)).toBeInTheDocument();
  });

  it('displays paid status correctly', () => {
    render(<ClientProfile client={mockClient} />);

    expect(screen.getByText('Paid')).toBeInTheDocument();
  });

  it('renders session timeline when sessions exist', () => {
    render(<ClientProfile client={mockClient} />);

    expect(screen.getByText(/Session Chronicle/i)).toBeInTheDocument();
    expect(screen.getByTestId('session-timeline')).toBeInTheDocument();
  });

  it('renders placeholder when no sessions exist', () => {
    const clientWithoutSessions = { ...mockClient, sessions: [] };
    render(<ClientProfile client={clientWithoutSessions} />);

    expect(screen.getByText(/No previous chronicles/i)).toBeInTheDocument();
  });

  it('does not render upcoming bookings section when no bookings exist', () => {
    const clientWithoutBookings = { ...mockClient, upcomingBookings: [] };
    render(<ClientProfile client={clientWithoutBookings} />);

    expect(screen.queryByText(/Manifesting Schedule/i)).not.toBeInTheDocument();
  });

  it('renders unpaid booking status correctly', () => {
    const clientWithUnpaidBooking = {
      ...mockClient,
      upcomingBookings: [
        {
          date: '2024-05-01',
          time: '10:00 AM',
          daysAway: 15,
          location: 'Virtual',
          paid: false,
          notes: 'Unpaid session',
        },
      ],
    };
    render(<ClientProfile client={clientWithUnpaidBooking} />);

    expect(screen.getByText('Unpaid')).toBeInTheDocument();
  });

  it('renders client photo with fallback to avatar generator', () => {
    const { container } = render(<ClientProfile client={mockClient} />);

    const img = container.querySelector('img[alt="John Doe"]');
    expect(img).toBeInTheDocument();
  });

  it('handles missing optional fields gracefully', () => {
    const minimalClient: Client = {
      id: '2',
      name: 'Jane Smith',
      category: 'cold',
      sessions: [],
    };

    render(<ClientProfile client={minimalClient} />);

    expect(screen.getByText('Jane Smith')).toBeInTheDocument();
    expect(screen.queryByText('@')).not.toBeInTheDocument();
  });

  it('renders interactions section when interactions exist', () => {
    const clientWithInteractions = {
      ...mockClient,
      interactions: [
        { type: 'Email', content: 'Sent welcome email', timestamp: '2024-01-01' },
      ],
    };
    render(<ClientProfile client={clientWithInteractions as any} />);

    expect(screen.getByText(/Interactions & Touchpoints/i)).toBeInTheDocument();
    expect(screen.getByText('Sent welcome email')).toBeInTheDocument();
  });
});
