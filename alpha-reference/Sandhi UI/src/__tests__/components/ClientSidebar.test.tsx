import { render, screen, fireEvent } from '@testing-library/react';
import { describe, it, expect, vi } from 'vitest';
import { ClientSidebar } from '../../components/ClientSidebar';
import { Client } from '../../types/client';

vi.mock('../../components/AstroSignIcon', () => ({
  AstroSignIcon: ({ sign }: { sign: string }) => <div data-testid={`astro-${sign}`}>{sign}</div>,
  ZodiacSign: {},
}));

describe('ClientSidebar', () => {
  const mockClients: Client[] = [
    {
      id: '1',
      name: 'Alice Johnson',
      email: 'alice@example.com',
      natalSign: 'aries',
      solarSign: 'taurus',
      lunarSign: 'gemini',
      category: 'hot',
      photo: 'https://example.com/alice.jpg',
      sessions: [],
    },
    {
      id: '2',
      name: 'Bob Smith',
      email: 'bob@example.com',
      natalSign: 'leo',
      solarSign: 'virgo',
      lunarSign: 'libra',
      category: 'warm',
      photo: 'https://example.com/bob.jpg',
      sessions: [],
    },
    {
      id: '3',
      name: 'Charlie Brown',
      email: 'charlie@example.com',
      natalSign: 'pisces',
      solarSign: 'aquarius',
      lunarSign: 'capricorn',
      category: 'cold',
      photo: 'https://example.com/charlie.jpg',
      sessions: [],
    },
  ];

  const mockOnSelectClient = vi.fn();

  afterEach(() => {
    vi.clearAllMocks();
  });

  it('renders all clients', () => {
    render(
      <ClientSidebar
        clients={mockClients}
        selectedClientId={null}
        onSelectClient={mockOnSelectClient}
      />
    );

    expect(screen.getByText('Alice Johnson')).toBeInTheDocument();
    expect(screen.getByText('Bob Smith')).toBeInTheDocument();
    expect(screen.getByText('Charlie Brown')).toBeInTheDocument();
  });

  it('highlights selected client', () => {
    const { container } = render(
      <ClientSidebar
        clients={mockClients}
        selectedClientId="2"
        onSelectClient={mockOnSelectClient}
      />
    );

    const bobButton = screen.getByText('Bob Smith').closest('button');
    expect(bobButton).toHaveClass('border-l-brand-blue');
  });

  it('calls onSelectClient when a client is clicked', () => {
    render(
      <ClientSidebar
        clients={mockClients}
        selectedClientId={null}
        onSelectClient={mockOnSelectClient}
      />
    );

    fireEvent.click(screen.getByText('Alice Johnson'));
    expect(mockOnSelectClient).toHaveBeenCalledWith('1');
  });

  it('filters clients by search term', () => {
    render(
      <ClientSidebar
        clients={mockClients}
        selectedClientId={null}
        onSelectClient={mockOnSelectClient}
      />
    );

    const searchInput = screen.getByPlaceholderText('Search...');
    fireEvent.change(searchInput, { target: { value: 'Alice' } });

    expect(screen.getByText('Alice Johnson')).toBeInTheDocument();
    expect(screen.queryByText('Bob Smith')).not.toBeInTheDocument();
    expect(screen.queryByText('Charlie Brown')).not.toBeInTheDocument();
  });

  it('search is case insensitive', () => {
    render(
      <ClientSidebar
        clients={mockClients}
        selectedClientId={null}
        onSelectClient={mockOnSelectClient}
      />
    );

    const searchInput = screen.getByPlaceholderText('Search...');
    fireEvent.change(searchInput, { target: { value: 'bob' } });

    expect(screen.getByText('Bob Smith')).toBeInTheDocument();
    expect(screen.queryByText('Alice Johnson')).not.toBeInTheDocument();
  });

  it('filters clients by natal sign', () => {
    const { container } = render(
      <ClientSidebar
        clients={mockClients}
        selectedClientId={null}
        onSelectClient={mockOnSelectClient}
      />
    );

    const selects = container.querySelectorAll('select');
    const natalSelect = selects[0]; // First select is natal
    fireEvent.change(natalSelect, { target: { value: 'leo' } });

    expect(screen.getByText('Bob Smith')).toBeInTheDocument();
    expect(screen.queryByText('Alice Johnson')).not.toBeInTheDocument();
    expect(screen.queryByText('Charlie Brown')).not.toBeInTheDocument();
  });

  it('filters clients by sun sign', () => {
    const { container } = render(
      <ClientSidebar
        clients={mockClients}
        selectedClientId={null}
        onSelectClient={mockOnSelectClient}
      />
    );

    const selects = container.querySelectorAll('select');
    const sunSelect = selects[1]; // Second select is sun
    fireEvent.change(sunSelect, { target: { value: 'taurus' } });

    expect(screen.getByText('Alice Johnson')).toBeInTheDocument();
    expect(screen.queryByText('Bob Smith')).not.toBeInTheDocument();
  });

  it('filters clients by moon sign', () => {
    const { container } = render(
      <ClientSidebar
        clients={mockClients}
        selectedClientId={null}
        onSelectClient={mockOnSelectClient}
      />
    );

    const selects = container.querySelectorAll('select');
    const moonSelect = selects[2]; // Third select is moon
    fireEvent.change(moonSelect, { target: { value: 'capricorn' } });

    expect(screen.getByText('Charlie Brown')).toBeInTheDocument();
    expect(screen.queryByText('Alice Johnson')).not.toBeInTheDocument();
  });

  it('filters clients by category', () => {
    render(
      <ClientSidebar
        clients={mockClients}
        selectedClientId={null}
        onSelectClient={mockOnSelectClient}
      />
    );

    const hotCheckbox = screen.getByLabelText(/hot/i);
    fireEvent.click(hotCheckbox);

    expect(screen.getByText('Alice Johnson')).toBeInTheDocument();
    expect(screen.queryByText('Bob Smith')).not.toBeInTheDocument();
    expect(screen.queryByText('Charlie Brown')).not.toBeInTheDocument();
  });

  it('allows multiple category filters', () => {
    render(
      <ClientSidebar
        clients={mockClients}
        selectedClientId={null}
        onSelectClient={mockOnSelectClient}
      />
    );

    const hotCheckbox = screen.getByLabelText(/^hot$/i);
    const warmCheckbox = screen.getByLabelText(/warm/i);

    fireEvent.click(hotCheckbox);
    fireEvent.click(warmCheckbox);

    expect(screen.getByText('Alice Johnson')).toBeInTheDocument();
    expect(screen.getByText('Bob Smith')).toBeInTheDocument();
    expect(screen.queryByText('Charlie Brown')).not.toBeInTheDocument();
  });

  it('resets all filters when reset button is clicked', () => {
    const { container } = render(
      <ClientSidebar
        clients={mockClients}
        selectedClientId={null}
        onSelectClient={mockOnSelectClient}
      />
    );

    const searchInput = screen.getByPlaceholderText('Search...');
    const selects = container.querySelectorAll('select');
    const natalSelect = selects[0];

    fireEvent.change(searchInput, { target: { value: 'Alice' } });
    fireEvent.change(natalSelect, { target: { value: 'leo' } });

    const resetButton = screen.getByText(/Reset Filters/i);
    fireEvent.click(resetButton);

    expect(searchInput).toHaveValue('');
    expect(natalSelect).toHaveValue('');
  });

  it('disables reset button when no filters are active', () => {
    render(
      <ClientSidebar
        clients={mockClients}
        selectedClientId={null}
        onSelectClient={mockOnSelectClient}
      />
    );

    const resetButton = screen.getByText(/Reset Filters/i);
    expect(resetButton).toBeDisabled();
  });

  it('enables reset button when filters are active', () => {
    render(
      <ClientSidebar
        clients={mockClients}
        selectedClientId={null}
        onSelectClient={mockOnSelectClient}
      />
    );

    const searchInput = screen.getByPlaceholderText('Search...');
    fireEvent.change(searchInput, { target: { value: 'test' } });

    const resetButton = screen.getByText(/Reset Filters/i);
    expect(resetButton).not.toBeDisabled();
  });

  it('combines multiple filters correctly', () => {
    render(
      <ClientSidebar
        clients={mockClients}
        selectedClientId={null}
        onSelectClient={mockOnSelectClient}
      />
    );

    const searchInput = screen.getByPlaceholderText('Search...');
    const hotCheckbox = screen.getByLabelText(/^hot$/i);

    fireEvent.change(searchInput, { target: { value: 'Alice' } });
    fireEvent.click(hotCheckbox);

    expect(screen.getByText('Alice Johnson')).toBeInTheDocument();
    expect(screen.queryByText('Bob Smith')).not.toBeInTheDocument();
  });

  it('shows no clients when filters do not match any', () => {
    render(
      <ClientSidebar
        clients={mockClients}
        selectedClientId={null}
        onSelectClient={mockOnSelectClient}
      />
    );

    const searchInput = screen.getByPlaceholderText('Search...');
    fireEvent.change(searchInput, { target: { value: 'Nonexistent Name' } });

    expect(screen.queryByText('Alice Johnson')).not.toBeInTheDocument();
    expect(screen.queryByText('Bob Smith')).not.toBeInTheDocument();
    expect(screen.queryByText('Charlie Brown')).not.toBeInTheDocument();
  });

  it('renders client photos', () => {
    const { container } = render(
      <ClientSidebar
        clients={mockClients}
        selectedClientId={null}
        onSelectClient={mockOnSelectClient}
      />
    );

    const aliceImg = container.querySelector('img[alt="Alice Johnson"]');
    expect(aliceImg).toBeInTheDocument();
    expect(aliceImg).toHaveAttribute('src', 'https://example.com/alice.jpg');
  });
});
