import React, { useState } from 'react';
import { Search } from 'lucide-react';
import { Client, Category } from '../types/client';
import { ZodiacSign, AstroSignIcon } from './AstroSignIcon';
import { assetUrl } from '../lib/api';

interface ClientSidebarProps {
  clients: Client[];
  selectedClientId: string | null;
  onSelectClient: (clientId: string) => void;
}

const zodiacSigns: ZodiacSign[] = [
  'aries', 'taurus', 'gemini', 'cancer', 'leo', 'virgo',
  'libra', 'scorpio', 'sagittarius', 'capricorn', 'aquarius', 'pisces'
];

const categories: Category[] = ['cold', 'warm', 'hot', 'Came to Workshop', 'Local', 'High Profile', 'VIP Clients', 'Repeat Customers', 'Pending Follow-up', 'Workshop Leads'];

export function ClientSidebar({ clients, selectedClientId, onSelectClient }: ClientSidebarProps) {
  const [searchTerm, setSearchTerm] = useState('');
  const [natalFilter, setNatalFilter] = useState<ZodiacSign | ''>('');
  const [moonFilter, setMoonFilter] = useState<ZodiacSign | ''>('');
  const [sunFilter, setSunFilter] = useState<ZodiacSign | ''>('');
  const [categoryFilters, setCategoryFilters] = useState<Category[]>([]);
  const [filterHeight, setFilterHeight] = useState(360);

  const handleCategoryToggle = (category: Category) => {
    setCategoryFilters(prev =>
      prev.includes(category) ? prev.filter(c => c !== category) : [...prev, category]
    );
  };

  const handleResetFilters = () => {
    setSearchTerm('');
    setNatalFilter('');
    setMoonFilter('');
    setSunFilter('');
    setCategoryFilters([]);
  };

  const filteredClients = clients.filter(client => {
    if (searchTerm && !client.name.toLowerCase().includes(searchTerm.toLowerCase())) return false;
    if (natalFilter && client.natalSign !== natalFilter) return false;
    if (moonFilter && client.lunarSign !== moonFilter) return false;
    if (sunFilter && client.solarSign !== sunFilter) return false;
    if (categoryFilters.length > 0 && !categoryFilters.includes(client.category)) return false;
    return true;
  });

  const inputClass = "w-full px-3 py-2 rounded border border-vscode-border bg-vscode-input text-vscode-text placeholder:text-vscode-text-muted focus:outline-none focus:ring-1 focus:ring-vscode-accent text-sm transition-all";
  const labelClass = "block text-[10px] font-medium uppercase tracking-wide text-vscode-text-muted mb-1";

  return (
    <div className="h-full flex flex-col bg-vscode-sidebar border-r border-vscode-border font-sans overflow-hidden">
      <div className="p-4 border-b border-vscode-border bg-vscode-panel">
        <h2 className="text-xs font-medium tracking-wide uppercase text-vscode-text">Identities</h2>
      </div>

      <div style={{ height: `${filterHeight}px`, minHeight: '200px' }} className="border-b border-vscode-border relative flex flex-col">
        <div className="p-4 space-y-4 flex-1 overflow-y-auto custom-scrollbar">
          <div className="relative">
            <Search className="absolute left-2.5 top-1/2 -translate-y-1/2 w-3.5 h-3.5 text-vscode-text-muted" />
            <input
              type="text"
              placeholder="Search..."
              value={searchTerm}
              onChange={(e) => setSearchTerm(e.target.value)}
              className={`${inputClass} pl-9`}
            />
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
                  <label key={category} className="flex items-center gap-2 cursor-pointer text-[10px] font-medium uppercase tracking-tight">
                    <input type="checkbox" checked={categoryFilters.includes(category)} onChange={() => handleCategoryToggle(category)} className="rounded border-vscode-border text-vscode-accent focus:ring-vscode-accent" />
                    <span className="truncate text-vscode-text">{category}</span>
                  </label>
                ))}
              </div>
            </div>
          </div>

          <button
            onClick={handleResetFilters}
            disabled={!searchTerm && !natalFilter && !moonFilter && !sunFilter && categoryFilters.length === 0}
            className={`w-full py-2 text-[10px] font-medium uppercase tracking-wide rounded transition-all ${
              !searchTerm && !natalFilter && !moonFilter && !sunFilter && categoryFilters.length === 0
                ? 'bg-vscode-input text-vscode-text-disabled cursor-not-allowed border border-vscode-border'
                : 'bg-vscode-accent text-white hover:bg-vscode-accent-hover'
            }`}
          >
            Reset Filters
          </button>
        </div>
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

      <div className="flex-1 overflow-y-auto custom-scrollbar">
        {filteredClients.map(client => (
          <button
            key={client.id}
            onClick={() => onSelectClient(client.id)}
            className={`w-full p-4 flex items-center gap-4 border-b border-vscode-border hover:bg-vscode-panel transition-all text-left ${
              selectedClientId === client.id ? 'bg-vscode-active border-l-2 border-l-vscode-accent' : ''
            }`}
          >
            <img src={assetUrl(client.photo) || `https://api.dicebear.com/7.x/avataaars/svg?seed=${client.name.replace(' ', '')}`} alt={client.name} className="w-10 h-10 rounded-full object-cover border border-vscode-border" />
            <div className="flex-1">
              <div className="font-medium text-xs uppercase tracking-tight mb-1 text-vscode-text">{client.name}</div>
              <div className="flex gap-2 items-center opacity-60 text-[10px] font-mono text-vscode-text">
                <span className="flex items-center gap-0.5"><span>☉</span><AstroSignIcon sign={client.solarSign || 'aries'} size={14} /></span>
                <span className="flex items-center gap-0.5"><span>+</span><AstroSignIcon sign={client.natalSign || 'aries'} size={14} /></span>
                <span className="flex items-center gap-0.5"><span>☽</span><AstroSignIcon sign={client.lunarSign || 'aries'} size={14} /></span>
              </div>
            </div>
          </button>
        ))}
      </div>
    </div>
  );
}