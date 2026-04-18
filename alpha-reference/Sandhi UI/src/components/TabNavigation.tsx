import React from 'react';

type Tab = 'bookings' | 'clients' | 'comms' | 'insights' | 'settings';

interface TabNavigationProps {
  activeTab: Tab;
  onTabChange: (tab: Tab) => void;
}

export function TabNavigation({ activeTab, onTabChange }: TabNavigationProps) {
  const tabs: { id: Tab; label: string }[] = [
    { id: 'bookings', label: 'Bookings' },
    { id: 'clients', label: 'Clients' },
    { id: 'comms', label: 'Comms' },
    { id: 'insights', label: 'Insights' },
    { id: 'settings', label: 'Settings' },
  ];

  return (
    <div className="bg-vscode-panel border-b border-vscode-border">
      <div className="flex gap-0 px-4">
        {tabs.map((tab) => (
          <button
            key={tab.id}
            onClick={() => onTabChange(tab.id)}
            className={`px-4 py-3 text-xs font-medium uppercase tracking-wide transition-all border-b-2 ${
              activeTab === tab.id
                ? 'border-vscode-accent text-vscode-text bg-vscode-bg'
                : 'border-transparent text-vscode-text-muted hover:text-vscode-text hover:bg-vscode-bg/50'
            }`}
          >
            {tab.label}
          </button>
        ))}
      </div>
    </div>
  );
}
