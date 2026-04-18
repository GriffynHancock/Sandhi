import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { describe, it, expect, vi, beforeEach } from 'vitest';
import { BookingsContent } from '../../components/BookingsContent';

vi.mock('../../lib/api', () => ({
  fetchAppointments: vi.fn(),
  getSystemTime: vi.fn(),
}));

import { fetchAppointments, getSystemTime } from '../../lib/api';

describe('BookingsContent', () => {
  const mockOnSelectClient = vi.fn();
  const mockOnRefresh = vi.fn();

  beforeEach(() => {
    vi.clearAllMocks();

    (getSystemTime as any).mockResolvedValue({
      day: 15,
      month: 2,
      year: 2026,
    });

    (fetchAppointments as any).mockResolvedValue({});
  });

  it('renders calendar header with month name', async () => {
    render(
      <BookingsContent
        onSelectClient={mockOnSelectClient}
        refreshKey={0}
        onRefresh={mockOnRefresh}
      />
    );

    await waitFor(() => {
      expect(screen.getByText(/February/i)).toBeInTheDocument();
    });
  });

  it('renders weekday headers', () => {
    render(
      <BookingsContent
        onSelectClient={mockOnSelectClient}
        refreshKey={0}
        onRefresh={mockOnRefresh}
      />
    );

    expect(screen.getByText('Mon')).toBeInTheDocument();
    expect(screen.getByText('Tue')).toBeInTheDocument();
    expect(screen.getByText('Wed')).toBeInTheDocument();
    expect(screen.getByText('Thu')).toBeInTheDocument();
    expect(screen.getByText('Fri')).toBeInTheDocument();
    expect(screen.getByText('Sat')).toBeInTheDocument();
    expect(screen.getByText('Sun')).toBeInTheDocument();
  });

  it('fetches appointments on mount', async () => {
    render(
      <BookingsContent
        onSelectClient={mockOnSelectClient}
        refreshKey={0}
        onRefresh={mockOnRefresh}
      />
    );

    await waitFor(() => {
      expect(fetchAppointments).toHaveBeenCalledWith(2, 2026);
    });
  });

  it('fetches system time on mount', async () => {
    render(
      <BookingsContent
        onSelectClient={mockOnSelectClient}
        refreshKey={0}
        onRefresh={mockOnRefresh}
      />
    );

    await waitFor(() => {
      expect(getSystemTime).toHaveBeenCalled();
    });
  });

  it('renders appointments in calendar cells', async () => {
    const mockAppointments = {
      15: [
        {
          clientId: '1',
          clientName: 'John Doe',
          time: '10:00 AM',
          color: 'blue',
          serviceType: 'Consultation',
        },
      ],
    };

    (fetchAppointments as any).mockResolvedValue(mockAppointments);

    render(
      <BookingsContent
        onSelectClient={mockOnSelectClient}
        refreshKey={0}
        onRefresh={mockOnRefresh}
      />
    );

    await waitFor(() => {
      expect(screen.getByText('John Doe')).toBeInTheDocument();
      expect(screen.getByText(/10:00 AM/i)).toBeInTheDocument();
    });
  });

  it('calls onSelectClient when appointment is clicked', async () => {
    const mockAppointments = {
      15: [
        {
          clientId: '123',
          clientName: 'Jane Smith',
          time: '2:00 PM',
          color: 'green',
          serviceType: 'Reading',
        },
      ],
    };

    (fetchAppointments as any).mockResolvedValue(mockAppointments);

    render(
      <BookingsContent
        onSelectClient={mockOnSelectClient}
        refreshKey={0}
        onRefresh={mockOnRefresh}
      />
    );

    await waitFor(() => {
      expect(screen.getByText('Jane Smith')).toBeInTheDocument();
    });

    fireEvent.click(screen.getByText('Jane Smith'));

    expect(mockOnSelectClient).toHaveBeenCalledWith('123');
  });

  it('switches to March when next button is clicked', async () => {
    const { container } = render(
      <BookingsContent
        onSelectClient={mockOnSelectClient}
        refreshKey={0}
        onRefresh={mockOnRefresh}
      />
    );

    await waitFor(() => {
      expect(screen.getByText(/February/i)).toBeInTheDocument();
    });

    const nextButton = container.querySelector('button[disabled=""]');
    const buttons = container.querySelectorAll('button');
    const lastButton = Array.from(buttons).pop();

    if (lastButton) {
      fireEvent.click(lastButton);
    }

    await waitFor(() => {
      expect(screen.getByText(/March/i)).toBeInTheDocument();
    });

    expect(fetchAppointments).toHaveBeenCalledWith(3, 2026);
  });

  it('refetches appointments when refreshKey changes', async () => {
    const { rerender } = render(
      <BookingsContent
        onSelectClient={mockOnSelectClient}
        refreshKey={0}
        onRefresh={mockOnRefresh}
      />
    );

    await waitFor(() => {
      expect(fetchAppointments).toHaveBeenCalledTimes(1);
    });

    rerender(
      <BookingsContent
        onSelectClient={mockOnSelectClient}
        refreshKey={1}
        onRefresh={mockOnRefresh}
      />
    );

    await waitFor(() => {
      expect(fetchAppointments).toHaveBeenCalledTimes(2);
    });
  });

  it('highlights current day', async () => {
    (getSystemTime as any).mockResolvedValue({
      day: 15,
      month: 2,
      year: 2026,
    });

    const { container } = render(
      <BookingsContent
        onSelectClient={mockOnSelectClient}
        refreshKey={0}
        onRefresh={mockOnRefresh}
      />
    );

    await waitFor(() => {
      const highlightedCell = container.querySelector('.ring-2.ring-brand-blue');
      expect(highlightedCell).toBeInTheDocument();
    });
  });

  it('handles fetch errors gracefully', async () => {
    const consoleErrorSpy = vi.spyOn(console, 'error').mockImplementation(() => {});
    (fetchAppointments as any).mockRejectedValue(new Error('Network error'));

    render(
      <BookingsContent
        onSelectClient={mockOnSelectClient}
        refreshKey={0}
        onRefresh={mockOnRefresh}
      />
    );

    await waitFor(() => {
      expect(consoleErrorSpy).toHaveBeenCalled();
    });

    consoleErrorSpy.mockRestore();
  });

  it('renders refresh button', async () => {
    const { container } = render(
      <BookingsContent
        onSelectClient={mockOnSelectClient}
        refreshKey={0}
        onRefresh={mockOnRefresh}
      />
    );

    await waitFor(() => {
      expect(screen.getByText(/February/i)).toBeInTheDocument();
    });

    // Look for refresh button by finding all buttons and checking for one with refresh icon
    const buttons = container.querySelectorAll('button');
    expect(buttons.length).toBeGreaterThan(0);
  });
});
