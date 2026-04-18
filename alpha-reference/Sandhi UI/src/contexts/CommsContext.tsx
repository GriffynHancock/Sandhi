import React, { createContext, useContext, useState, ReactNode } from 'react';
import { EventConfig, EventGroup, Planet, Operator, TimeUnit, Template, Routine } from '../types/comms';

interface CommsContextType {
  events: EventConfig[];
  setEvents: React.Dispatch<React.SetStateAction<EventConfig[]>>;
  eventGroups: EventGroup[];
  setEventGroups: React.Dispatch<React.SetStateAction<EventGroup[]>>;
  routineGroups: Routine[];
  setRoutineGroups: React.Dispatch<React.SetStateAction<Routine[]>>;
  nextId: number;
  setNextId: React.Dispatch<React.SetStateAction<number>>;
  addEvent: () => void;
  removeEvent: (id: number) => void;
  updateEvent: (id: number, updates: Partial<EventConfig>) => void;
}

const CommsContext = createContext<CommsContextType | undefined>(undefined);

export function CommsProvider({ children }: { children: ReactNode }) {
  const [events, setEvents] = useState<EventConfig[]>([
    {
      id: 1,
      planet: 'Saturn',
      operator: 'return',
      denominatorCategory: null,
      denominatorValue: null,
      isNatal: false,
      houseOffset: null,
      tOffsetValue: -6,
      tOffsetUnit: 'months',
      templateId: 'saturn-return-1',
      customContent: '',
      expanded: false,
    },
  ]);
  const [eventGroups, setEventGroups] = useState<EventGroup[]>([]);
  const [routineGroups, setRoutineGroups] = useState<Routine[]>([
    {
      id: 'newsletters',
      title: 'Newsletters',
      description: 'This is the logic for my basic newsletters.',
      rules: [
        { id: 'r1', label: 'Saturn, Return, T- 1 year, Saturn Return' },
        { id: 'r2', label: 'Mercury, Retrograde, T- 3 weeks, Mercury Retro' },
        { id: 'r3', label: 'Jupiter, Conjunct, Moon, T- 1 month, Jupiter Lunar Newsletter' },
      ],
    },
    {
      id: 'common-jupiter',
      title: 'Common Jupiter',
      description: 'Lunar Jupiter is a transformative force one\'s life.',
      rules: [
        { id: 'r4', label: 'Jupiter, Transit, 6th From, Moon, T- 2 month, Jupiter Moon Breakthrough' },
        { id: 'r5', label: 'Jupiter, Transit, 7th From, Moon, T- 1 month, Jupiter Moon Opposition' },
        { id: 'r6', label: 'Jupiter, Conjunct, Moon, t- 2 months, Jupiter Moon Newsletter' },
      ],
    },
  ]);
  const [nextId, setNextId] = useState(2);

  const addEvent = () => {
    const newEvent: EventConfig = {
      id: nextId,
      planet: 'Sun',
      operator: 'transit',
      denominatorCategory: 'planet',
      denominatorValue: 'Moon',
      isNatal: false,
      houseOffset: 1,
      tOffsetValue: -1,
      tOffsetUnit: 'months',
      templateId: 'good-omen-1',
      customContent: '',
      expanded: false,
    };
    setEvents(prev => [...prev, newEvent]);
    setNextId(n => n + 1);
  };

  const removeEvent = (id: number) => {
    setEvents(prev => prev.filter(e => e.id !== id));
    setEventGroups(prev => prev.map(g => ({
      ...g,
      eventIds: g.eventIds.filter(eid => eid !== id)
    })).filter(g => g.eventIds.length > 0));
  };

  const updateEvent = (id: number, updates: Partial<EventConfig>) => {
    setEvents(prev => prev.map(e => e.id === id ? { ...e, ...updates } : e));
  };

  return (
    <CommsContext.Provider value={{
      events, setEvents,
      eventGroups, setEventGroups,
      routineGroups, setRoutineGroups,
      nextId, setNextId,
      addEvent, removeEvent, updateEvent
    }}>
      {children}
    </CommsContext.Provider>
  );
}

export function useComms() {
  const context = useContext(CommsContext);
  if (context === undefined) {
    throw new Error('useComms must be used within a CommsProvider');
  }
  return context;
}
