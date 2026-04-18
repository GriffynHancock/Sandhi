import { render, screen, fireEvent } from '@testing-library/react';
import { describe, it, expect, vi } from 'vitest';
import { TabNavigation } from '../../components/TabNavigation';

describe('TabNavigation', () => {
  const mockOnTabChange = vi.fn();

  afterEach(() => {
    vi.clearAllMocks();
  });

  it('renders all four tabs', () => {
    render(<TabNavigation activeTab="bookings" onTabChange={mockOnTabChange} />);

    expect(screen.getByText('Bookings')).toBeInTheDocument();
    expect(screen.getByText('Clients')).toBeInTheDocument();
    expect(screen.getByText('Comms')).toBeInTheDocument();
    expect(screen.getByText('Insights')).toBeInTheDocument();
  });

  it('highlights the active tab', () => {
    render(<TabNavigation activeTab="clients" onTabChange={mockOnTabChange} />);

    const clientsTab = screen.getByText('Clients');
    expect(clientsTab).toHaveClass('text-brand-blue');
    expect(clientsTab).toHaveClass('border-brand-blue');
  });

  it('does not highlight inactive tabs', () => {
    render(<TabNavigation activeTab="bookings" onTabChange={mockOnTabChange} />);

    const clientsTab = screen.getByText('Clients');
    expect(clientsTab).toHaveClass('border-transparent');
    expect(clientsTab).toHaveClass('text-zinc-500');
  });

  it('calls onTabChange when a tab is clicked', () => {
    render(<TabNavigation activeTab="bookings" onTabChange={mockOnTabChange} />);

    const commsTab = screen.getByText('Comms');
    fireEvent.click(commsTab);

    expect(mockOnTabChange).toHaveBeenCalledWith('comms');
    expect(mockOnTabChange).toHaveBeenCalledTimes(1);
  });

  it('calls onTabChange with correct tab id for each tab', () => {
    render(<TabNavigation activeTab="bookings" onTabChange={mockOnTabChange} />);

    fireEvent.click(screen.getByText('Bookings'));
    expect(mockOnTabChange).toHaveBeenLastCalledWith('bookings');

    fireEvent.click(screen.getByText('Clients'));
    expect(mockOnTabChange).toHaveBeenLastCalledWith('clients');

    fireEvent.click(screen.getByText('Comms'));
    expect(mockOnTabChange).toHaveBeenLastCalledWith('comms');

    fireEvent.click(screen.getByText('Insights'));
    expect(mockOnTabChange).toHaveBeenLastCalledWith('insights');
  });

  it('allows clicking the currently active tab', () => {
    render(<TabNavigation activeTab="insights" onTabChange={mockOnTabChange} />);

    const insightsTab = screen.getByText('Insights');
    fireEvent.click(insightsTab);

    expect(mockOnTabChange).toHaveBeenCalledWith('insights');
  });

  it('displays tabs with uppercase styling', () => {
    render(<TabNavigation activeTab="bookings" onTabChange={mockOnTabChange} />);

    const bookingsTab = screen.getByText('Bookings');
    expect(bookingsTab).toHaveClass('uppercase');
  });

  it('applies proper border styling to container', () => {
    const { container } = render(<TabNavigation activeTab="bookings" onTabChange={mockOnTabChange} />);

    const navContainer = container.querySelector('.border-b');
    expect(navContainer).toBeInTheDocument();
  });
});
