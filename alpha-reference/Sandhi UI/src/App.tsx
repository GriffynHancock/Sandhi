import React, { useState } from 'react';
import { Resizable } from 're-resizable';
import { TabNavigation } from './components/TabNavigation';
import { ClientSidebar } from './components/ClientSidebar';
import { ClientProfile } from './components/ClientProfile';
import { CommsSidebar } from './components/CommsSidebar';
import { CommsContent } from './components/CommsContent';
import { BookingsSidebar } from './components/BookingsSidebar';
import { BookingsContent } from './components/BookingsContent';
import { SettingsContent } from './components/SettingsContent';
import { SessionProvider, useSession } from './contexts/SessionContext';
import { CommsProvider } from './contexts/CommsContext';

type Tab = 'clients' | 'comms' | 'bookings' | 'insights' | 'settings';

function AppContent() {
  const [activeTab, setActiveTab] = useState<Tab>('bookings');
  const [selectedClientId, setSelectedClientId] = useState<string | null>(null);
  const [selectedClientsForComms, setSelectedClientsForComms] = useState<string[]>([]);
  const [scrollToUpcoming, setScrollToUpcoming] = useState(false);
  const [clientsSidebarWidth, setClientsSidebarWidth] = useState(320);
  const [commsSidebarWidth, setCommsSidebarWidth] = useState(320);
  const [bookingsSidebarWidth, setBookingsSidebarWidth] = useState(320);

  const { clients, loading, refreshData, refreshKey } = useSession();

  const selectedClient = clients.find(c => c.id === selectedClientId) || null;

  const handleToggleClientForComms = (clientId: string) => {
    setSelectedClientsForComms(prev =>
      prev.includes(clientId) ? prev.filter(id => id !== clientId) : [...prev, clientId]
    );
  };

  const handleSelectClientFromBookings = (clientId: string) => {
    setSelectedClientId(clientId);
    setScrollToUpcoming(true);
    setActiveTab('clients');
  };

  if (loading && clients.length === 0) {
    return <div className="h-screen flex items-center justify-center font-bold tracking-widest text-vscode-text-muted uppercase">Synchronizing...</div>;
  }

  return (
    <div className="h-screen flex flex-col bg-vscode-bg">
      <TabNavigation activeTab={activeTab} onTabChange={setActiveTab} />

      <div key={activeTab} className="flex-1 flex overflow-hidden animate-in fade-in duration-100">
        {activeTab === 'clients' ? (
          <>
            <Resizable
              size={{ width: clientsSidebarWidth, height: '100%' }}
              onResizeStop={(e, dir, ref, d) => setClientsSidebarWidth(clientsSidebarWidth + d.width)}
              enable={{ right: true }}
              minWidth={280}
              maxWidth={500}
              handleClasses={{ right: 'hover:bg-vscode-accent transition-colors' }}
            >
              <div className="h-full">
                <ClientSidebar clients={clients} selectedClientId={selectedClientId} onSelectClient={setSelectedClientId} />
              </div>
            </Resizable>
            <div className="flex-1 overflow-hidden">
              <ClientProfile
                client={selectedClient}
                scrollToUpcoming={scrollToUpcoming}
                onScrollComplete={() => setScrollToUpcoming(false)}
                onClientUpdated={refreshData}
              />
            </div>
          </>
        ) : activeTab === 'comms' ? (
          <>
            <Resizable
              size={{ width: commsSidebarWidth, height: '100%' }}
              onResizeStop={(e, dir, ref, d) => setCommsSidebarWidth(commsSidebarWidth + d.width)}
              enable={{ right: true }}
              minWidth={280}
              maxWidth={500}
              handleClasses={{ right: 'hover:bg-vscode-accent transition-colors' }}
            >
              <div className="h-full">
                <CommsSidebar clients={clients} selectedClientIds={selectedClientsForComms} onToggleClient={handleToggleClientForComms} />
              </div>
            </Resizable>
            <div className="flex-1 overflow-hidden">
              <CommsContent selectedClientIds={selectedClientsForComms} />
            </div>
          </>
        ) : activeTab === 'bookings' ? (
          <>
            <Resizable
              size={{ width: bookingsSidebarWidth, height: '100%' }}
              onResizeStop={(e, dir, ref, d) => setBookingsSidebarWidth(bookingsSidebarWidth + d.width)}
              enable={{ right: true }}
              minWidth={280}
              maxWidth={500}
              handleClasses={{ right: 'hover:bg-vscode-accent transition-colors' }}
            >
              <div className="h-full">
                <BookingsSidebar onBookingCreated={refreshData} />
              </div>
            </Resizable>
            <div className="flex-1 overflow-hidden">
              <BookingsContent onSelectClient={handleSelectClientFromBookings} refreshKey={refreshKey} onRefresh={refreshData} />
            </div>
          </>
        ) : activeTab === 'settings' ? (
          <SettingsContent />
        ) : (
          <div className="flex-1 flex items-center justify-center text-vscode-text-muted uppercase font-black tracking-tighter opacity-20 text-6xl">
            Insights
          </div>
        )}
      </div>
    </div>
  );
}

export default function App() {
  return (
    <SessionProvider>
      <CommsProvider>
        <AppContent />
      </CommsProvider>
    </SessionProvider>
  );
}
