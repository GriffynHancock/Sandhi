import React, { useState } from 'react';
import { Search } from 'lucide-react';
import { Client, Category } from '../types/client';
import { AstroSignIcon } from './AstroSignIcon';
import type { ZodiacSign } from './AstroSignIcon';

interface CommsSidebarProps {
  clients: Client[];
  selectedClientIds: string[];
  onToggleClient: (clientId: string) => void;
}

const zodiacSigns: ZodiacSign[] = [
  'aries', 'taurus', 'gemini', 'cancer', 'leo', 'virgo',
  'libra', 'scorpio', 'sagittarius', 'capricorn', 'aquarius', 'pisces'
];

const categories: Category[] = ['cold', 'warm', 'hot', 'Came to Workshop', 'Local', 'High Profile', 'VIP Clients', 'Repeat Customers', 'Pending Follow-up', 'Workshop Leads'];

export function CommsSidebar({ clients, selectedClientIds, onToggleClient }: CommsSidebarProps) {
  const [searchTerm, setSearchTerm] = useState('');
  const [natalFilter, setNatalFilter] = useState<ZodiacSign | ''>('');
  const [moonFilter, setMoonFilter] = useState<ZodiacSign | ''>('');
  const [sunFilter, setSunFilter] = useState<ZodiacSign | ''>('');
  // tri-state: 'ignore' | 'include' | 'exclude'
  const [categoryState, setCategoryState] = useState<Record<string, 'ignore' | 'include' | 'exclude'>>(() => {
    const init: Record<string, 'ignore'|'include'|'exclude'> = {};
    categories.forEach(c => init[c] = 'ignore');
    return init;
  });
  const [categoryFilters, setCategoryFilters] = useState<Category[]>([]);
  const [sortBy, setSortBy] = useState<'bookings' | 'first' | 'last'>('bookings');
  const [filterHeight, setFilterHeight] = useState(360);

  const cycleCategoryState = (category: Category) => {
    setCategoryState(prev => {
      const next = prev[category] === 'ignore' ? 'include' : prev[category] === 'include' ? 'exclude' : 'ignore';
      return { ...prev, [category]: next };
    });
  };

  const handleResetFilters = () => {
    setSearchTerm('');
    setNatalFilter('');
    setMoonFilter('');
    setSunFilter('');
    setCategoryFilters([]);
    // reset tri-state
    const resetState: Record<string, 'ignore'|'include'|'exclude'> = {};
    categories.forEach(c => resetState[c] = 'ignore');
    setCategoryState(resetState);
    setSortBy('bookings');
  };

  const filteredClients = clients.filter(client => {
    if (searchTerm && !client.name.toLowerCase().includes(searchTerm.toLowerCase())) return false;
    if (natalFilter && client.natalSign !== natalFilter) return false;
    if (moonFilter && client.lunarSign !== moonFilter) return false;
    if (sunFilter && client.solarSign !== sunFilter) return false;
    // tri-state filter logic
    const includes = Object.entries(categoryState).filter(([,v]) => v === 'include').map(([k]) => k);
    const excludes = Object.entries(categoryState).filter(([,v]) => v === 'exclude').map(([k]) => k);
    if (includes.length > 0 && !includes.includes(client.category)) return false;
    if (excludes.length > 0 && excludes.includes(client.category)) return false;
    return true;
  });

  // sort
  const sortedClients = [...filteredClients].sort((a, b) => {
    if (sortBy === 'bookings') {
      const ac = (a as any).bookingsCount ?? 0;
      const bc = (b as any).bookingsCount ?? 0;
      return bc - ac;
    }
    if (sortBy === 'first') {
      const af = a.name.split(' ')[0].toLowerCase();
      const bf = b.name.split(' ')[0].toLowerCase();
      return af.localeCompare(bf);
    }
    const al = a.name.split(' ').slice(-1)[0].toLowerCase();
    const bl = b.name.split(' ').slice(-1)[0].toLowerCase();
    return al.localeCompare(bl);
  });

  const inputClass = "w-full px-3 py-2 rounded border border-vscode-border bg-vscode-input text-vscode-text placeholder:text-vscode-text-muted focus:outline-none focus:ring-1 focus:ring-vscode-accent text-sm transition-all";
  const labelClass = "block text-[10px] font-medium uppercase tracking-wide text-vscode-text-muted mb-1";

  return (
    <div className="h-full flex flex-col bg-vscode-sidebar border-r border-vscode-border font-sans overflow-hidden">
      {/* Header */}
      <div className="p-4 border-b border-vscode-border bg-vscode-panel">
        <h2 className="text-xs font-medium tracking-wide uppercase text-vscode-text">
          Recipients ({selectedClientIds.length} selected)
        </h2>
      </div>

      {/* Filters */}
      <div style={{ height: `${filterHeight}px`, minHeight: '200px' }} className="border-b border-vscode-border relative flex flex-col">
        <div className="p-4 space-y-4 flex-1 overflow-y-auto custom-scrollbar">
          <div className="relative">
            <Search className="absolute left-2.5 top-1/2 -translate-y-1/2 w-3.5 h-3.5 text-vscode-text-muted" />
            <input
              type="text"
              placeholder="Filter list..."
              value={searchTerm}
              onChange={(e) => setSearchTerm(e.target.value)}
              className={`${inputClass} pl-9`}
            />
          </div>

          <div>
            <label className={labelClass}>Sort</label>
            <select value={sortBy} onChange={(e) => setSortBy(e.target.value as any)} className={inputClass}>
              <option value="bookings">Bookings (desc)</option>
              <option value="first">First name (A→Z)</option>
              <option value="last">Last name (A→Z)</option>
            </select>
          </div>

          <div className="grid grid-cols-3 gap-2">
            <div>
              <label className={labelClass}>Natal</label>
              <select value={natalFilter} onChange={(e) => setNatalFilter(e.target.value as ZodiacSign | '')} className={inputClass}>
                <option value="">Any</option>
                {zodiacSigns.map(sign => (<option key={sign} value={sign}>{sign.charAt(0).toUpperCase() + sign.slice(1)}</option>))}
              </select>
            </div>
            <div>
              <label className={labelClass}>Sun</label>
              <select value={sunFilter} onChange={(e) => setSunFilter(e.target.value as ZodiacSign | '')} className={inputClass}>
                <option value="">Any</option>
                {zodiacSigns.map(sign => (<option key={sign} value={sign}>{sign.charAt(0).toUpperCase() + sign.slice(1)}</option>))}
              </select>
            </div>
            <div>
              <label className={labelClass}>Moon</label>
              <select value={moonFilter} onChange={(e) => setMoonFilter(e.target.value as ZodiacSign | '')} className={inputClass}>
                <option value="">Any</option>
                {zodiacSigns.map(sign => (<option key={sign} value={sign}>{sign.charAt(0).toUpperCase() + sign.slice(1)}</option>))}
              </select>
            </div>
          </div>

          <div>
            <label className={labelClass}>Category</label>
            <div className="border border-vscode-border rounded p-2 max-h-32 overflow-y-auto bg-vscode-input custom-scrollbar">
              <div className="grid grid-cols-2 gap-2">
                {categories.map(category => (
                  <button key={category} onClick={() => cycleCategoryState(category)} className="flex items-center gap-2 cursor-pointer text-[10px] font-medium uppercase tracking-tight">
                    <span className={`w-5 h-5 flex items-center justify-center rounded border ${categoryState[category] === 'include' ? 'bg-vscode-success text-white' : categoryState[category] === 'exclude' ? 'bg-vscode-error text-white' : 'bg-transparent text-vscode-text-muted border-vscode-border'}`}>
                      {categoryState[category] === 'include' ? '✓' : categoryState[category] === 'exclude' ? '✕' : ''}
                    </span>
                    <span className="truncate text-vscode-text">{category}</span>
                  </button>
                ))}
              </div>
            </div>
            <button onClick={handleResetFilters} className="w-full mt-2 py-2 text-[10px] font-medium uppercase tracking-wide bg-vscode-input border border-vscode-border rounded hover:bg-vscode-panel transition-all text-vscode-text">
              Reset Filters
            </button>
          </div>
        </div>

        {/* Resizer */}
        <div
          className="absolute bottom-0 left-0 right-0 h-1 cursor-ns-resize hover:bg-vscode-accent transition-all border-t border-vscode-border"
          onMouseDown={(e) => {
            e.preventDefault();
            const startY = e.clientY;
            const startHeight = filterHeight;
            const handleMouseMove = (e: MouseEvent) => setFilterHeight(Math.max(200, Math.min(600, startHeight + (e.clientY - startY))));
            const handleMouseUp = () => { document.removeEventListener('mousemove', handleMouseMove); document.removeEventListener('mouseup', handleMouseUp); };
            document.addEventListener('mousemove', handleMouseMove);
            document.addEventListener('mouseup', handleMouseUp);
          }}
        />
      </div>

      {/* Client List */}
      <div className="flex-1 overflow-y-auto custom-scrollbar">
          {sortedClients.length === 0 ? (
          <div className="p-4 text-xs text-vscode-text-muted text-center">No clients match filters</div>
        ) : (
          sortedClients.map(client => (
            <div key={client.id} className="w-full border-b border-vscode-border">
              <button
                onClick={() => onToggleClient(client.id)}
                className="w-full p-4 flex items-center gap-4 hover:bg-vscode-panel transition-all text-left"
              >
                <img src={client.photo} alt={client.name} className="w-10 h-10 rounded-full object-cover border border-vscode-border" />
                <div className="flex-1 min-w-0">
                  <div className="font-medium text-xs uppercase tracking-tight mb-1 truncate text-vscode-text">{client.name}</div>
                  <div className="flex gap-1 items-center scale-75 origin-left opacity-50">
                    <AstroSignIcon sign={client.natalSign || 'aries'} size={16} />
                    <AstroSignIcon sign={client.solarSign || 'aries'} size={16} />
                    <AstroSignIcon sign={client.lunarSign || 'aries'} size={16} />
                  </div>
                </div>
                <input
                  type="checkbox"
                  checked={selectedClientIds.includes(client.id)}
                  readOnly
                  className="w-5 h-5 rounded border-vscode-border text-vscode-accent focus:ring-vscode-accent cursor-pointer ml-2"
                />
              </button>
            </div>
          ))
        )}
      </div>
    </div>
  );
}
