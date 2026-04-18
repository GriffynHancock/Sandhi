import { render, screen } from '@testing-library/react';
import { describe, it, expect } from 'vitest';
import { SessionTimeline } from '../../components/SessionTimeline';
import type { Session } from '../../components/SessionTimeline';

describe('SessionTimeline', () => {
  const mockSessions: Session[] = [
    { date: '2024-01-15', notes: 'First session - initial consultation' },
    { date: '2024-02-20', notes: 'Second session - follow-up discussion' },
    { date: '2024-03-10', notes: 'Third session - progress review' },
  ];

  it('renders all sessions', () => {
    render(<SessionTimeline sessions={mockSessions} />);

    expect(screen.getByText('2024-01-15')).toBeInTheDocument();
    expect(screen.getByText('2024-02-20')).toBeInTheDocument();
    expect(screen.getByText('2024-03-10')).toBeInTheDocument();
  });

  it('renders session notes', () => {
    render(<SessionTimeline sessions={mockSessions} />);

    expect(screen.getByText(/First session - initial consultation/i)).toBeInTheDocument();
    expect(screen.getByText(/Second session - follow-up discussion/i)).toBeInTheDocument();
    expect(screen.getByText(/Third session - progress review/i)).toBeInTheDocument();
  });

  it('renders empty timeline when no sessions provided', () => {
    const { container } = render(<SessionTimeline sessions={[]} />);

    const timelineItems = container.querySelectorAll('.flex.gap-6');
    expect(timelineItems.length).toBe(0);
  });

  it('renders a single session correctly', () => {
    const singleSession: Session[] = [
      { date: '2024-01-01', notes: 'Solo session note' },
    ];

    render(<SessionTimeline sessions={singleSession} />);

    expect(screen.getByText('2024-01-01')).toBeInTheDocument();
    expect(screen.getByText('Solo session note')).toBeInTheDocument();
  });

  it('renders timeline connectors between sessions', () => {
    const { container } = render(<SessionTimeline sessions={mockSessions} />);

    // Should have N-1 connectors for N sessions
    const connectors = container.querySelectorAll('.w-0\\.5');
    expect(connectors.length).toBe(mockSessions.length - 1);
  });

  it('does not render connector after the last session', () => {
    const { container } = render(<SessionTimeline sessions={mockSessions} />);

    const allSessions = container.querySelectorAll('.flex.gap-6');
    const lastSession = allSessions[allSessions.length - 1];

    // Last session should not have a connector
    const connector = lastSession.querySelector('.w-0\\.5');
    expect(connector).toBeNull();
  });

  it('renders date badges with circular styling', () => {
    const { container } = render(<SessionTimeline sessions={mockSessions} />);

    const dateBadges = container.querySelectorAll('.rounded-full');
    expect(dateBadges.length).toBeGreaterThan(0);
  });

  it('maintains proper spacing between sessions', () => {
    const { container } = render(<SessionTimeline sessions={mockSessions} />);

    const timeline = container.querySelector('.space-y-8');
    expect(timeline).toBeInTheDocument();
  });
});
