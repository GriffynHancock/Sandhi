import React, { useState, useEffect } from 'react';
import { Search, X, Check, Wrench, AlertCircle, Plus, ChevronDown, ChevronRight, DollarSign, ArrowRight } from 'lucide-react';
import { searchClients, createBooking, updateClient, createClient } from '../lib/api';
import { Client } from '../types/client';
import { useSession } from '../contexts/SessionContext';

interface BookingsSidebarProps {
  onBookingCreated: () => void;
}

export function BookingsSidebar({ onBookingCreated }: BookingsSidebarProps) {
  const { refreshData } = useSession();
  const [formData, setFormData] = useState({
    clientId: '', clientName: '', clientQuery: '',
    birthDate: '', birthTime: '', birthPlace: '', currentLocation: '',
    bookingDate: '', bookingTime: '', bookingType: 'Astro Coaching',
    isPaid: false, bookingAmount: '150.00', notes: '',
    smsReminders: false, emailReminders: false,
    smsNumber: '', emailAddress: ''
  });

  const [clientSuggestions, setClientSuggestions] = useState<Client[]>([]);
  const [showClientList, setShowClientList] = useState(false);
  const [isEditLocked, setIsEditLocked] = useState(true);
  const [showConfirmUpdate, setShowConfirmUpdate] = useState(false);
  const [showBookingPreview, setShowBookingPreview] = useState(false);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [isNatalExpanded, setIsNatalExpanded] = useState(false); 
  const [originalClientData, setOriginalClientData] = useState<Client | null>(null);

  const bookingTypes = ['Astro Coaching', 'New Client Reading', 'Chart Reading', 'Workshop', 'Follow-up Session', 'Annual Review'];

  const isNatalComplete = formData.clientQuery.length > 2 && 
                          formData.birthDate && 
                          formData.birthTime && 
                          formData.birthPlace.length > 2 && 
                          formData.currentLocation.length > 2;

  useEffect(() => {
    const handler = setTimeout(() => {
      if (formData.clientQuery.length >= 3 && !formData.clientId) {
        searchClients(formData.clientQuery).then(data => {
          setClientSuggestions(data);
        });
        setShowClientList(true);
      } else {
        setShowClientList(false);
      }
    }, 400);
    return () => clearTimeout(handler);
  }, [formData.clientQuery, formData.clientId]);

  const handleChange = (field: string, value: any) => {
    setFormData(prev => ({ ...prev, [field]: value }));
  };

  const handleUpdateClient = async () => {
    try {
      const clientPayload = {
        name: formData.clientName || formData.clientQuery,
        birthDate: formData.birthDate,
        birthTime: formData.birthTime,
        birthPlace: formData.birthPlace,
        currentLocation: formData.currentLocation,
        email: formData.emailAddress,
        phone: formData.smsNumber
      };

      if (formData.clientId) {
        await updateClient(formData.clientId, clientPayload);
      } else {
        const res = await createClient(clientPayload);
        if (res.id) handleChange('clientId', res.id);
      }

      setIsEditLocked(true);
      setIsNatalExpanded(false); 
      setShowConfirmUpdate(false);
      refreshData();
    } catch (err) {
      alert("Synchronization failed.");
    }
  };

  const isFormValid = formData.clientQuery && formData.bookingDate && formData.bookingTime;

  const handleCreateBooking = async () => {
    if (!isFormValid || isSubmitting) return;
    setIsSubmitting(true);
    try {
      const cid = formData.clientId || "0";
      await createBooking({
        clientId: cid,
        datetime: `${formData.bookingDate} ${formData.bookingTime}`,
        serviceType: formData.bookingType,
        location: formData.currentLocation || "Melbourne CBD",
        isPaid: formData.isPaid,
        notes: formData.notes,
        amount: parseFloat(formData.bookingAmount) || 150.0,
        sms: formData.smsReminders ? formData.smsNumber : undefined,
        email: formData.emailReminders ? formData.emailAddress : undefined
      });
      onBookingCreated();
      refreshData();
      setFormData({
        clientId: '', clientName: '', clientQuery: '',
        birthDate: '', birthTime: '', birthPlace: '', currentLocation: '',
        bookingDate: '', bookingTime: '', bookingType: 'Astro Coaching',
        isPaid: false, bookingAmount: '150.00', notes: '',
        smsReminders: false, emailReminders: false,
        smsNumber: '', emailAddress: ''
      });
      setIsEditLocked(true);
      setIsNatalExpanded(false);
      setShowBookingPreview(false);
      setOriginalClientData(null);
    } catch (err) {
      alert("Database rejection.");
    } finally {
      setIsSubmitting(false);
    }
  };

  const inputClass = "w-full px-3 py-2 rounded border border-vscode-border bg-vscode-input text-vscode-text placeholder:text-vscode-text-muted focus:outline-none focus:ring-1 focus:ring-vscode-accent text-sm transition-all disabled:opacity-50";
  const labelClass = "block text-[10px] font-medium uppercase tracking-wide text-vscode-text-muted mb-1";

  const ComparisonRow = ({ label, oldVal, newVal }: { label: string, oldVal: string, newVal: string }) => {
    const isChanged = oldVal !== newVal;
    return (
      <div className="grid grid-cols-7 gap-2 items-center text-[10px] py-1 border-b border-vscode-border last:border-0">
        <span className="col-span-2 font-black uppercase opacity-40">{label}</span>
        <span className="col-span-2 truncate opacity-60 italic">{oldVal || 'None'}</span>
        <div className="col-span-1 flex justify-center">{isChanged ? <ArrowRight size={10} className="text-vscode-accent" /> : <div className="w-2.5 h-px bg-vscode-border" />}</div>
        <span className={`col-span-2 truncate font-bold ${isChanged ? 'text-vscode-accent' : 'opacity-60'}`}>{newVal || 'None'}</span>
      </div>
    );
  };

  const SummaryRow = ({ label, value }: { label: string, value: string }) => (
    <div className="flex justify-between items-center text-[10px] py-2 border-b border-vscode-border last:border-0">
      <span className="font-black uppercase opacity-40">{label}</span>
      <span className="font-bold text-vscode-accent">{value || '—'}</span>
    </div>
  );

  return (
    <div className="h-full flex flex-col bg-vscode-sidebar border-r border-vscode-border font-sans overflow-hidden">
      <div className="p-4 border-b border-vscode-border flex justify-between items-center bg-vscode-panel">
        <h2 className="text-xs font-medium tracking-wide uppercase text-vscode-text">Registration Pipeline</h2>
      </div>

      <div className="flex-1 overflow-y-auto p-4 space-y-6 custom-scrollbar">
        {/* Identity Section */}
        <div className="relative">
          <label className={labelClass}>Identify Client</label>
          <div className="relative flex items-center">
            <Search className="absolute left-3 w-3.5 h-3.5 text-vscode-text-muted pointer-events-none" />
            <input
              type="text"
              value={formData.clientQuery}
              onFocus={() => {
                if (formData.clientQuery.length >= 3 && !formData.clientId) {
                  setShowClientList(true);
                }
              }}
              onBlur={() => {
                setTimeout(() => setShowClientList(false), 200);
              }}
              onKeyDown={(e) => {
                if (e.key === 'Escape') setShowClientList(false);
              }}
              onChange={(e) => {
                const val = e.target.value;
                handleChange('clientQuery', val);
                
                if (formData.clientId) {
                  setFormData(prev => ({ 
                    ...prev, 
                    clientId: '', 
                    clientName: '',
                    birthDate: '', 
                    birthTime: '', 
                    birthPlace: '', 
                    currentLocation: '',
                    emailAddress: '',
                    smsNumber: ''
                  }));
                  setIsEditLocked(true);
                  setIsNatalExpanded(false);
                  setOriginalClientData(null);
                }
              }}
              className={`${inputClass} pl-10 pr-10 h-10`}
              placeholder="Search or new entry..."
            />
            <div className="absolute right-3 flex items-center">
              {formData.clientId ? (
                <button
                  type="button"
                  className="text-vscode-text-muted hover:text-vscode-accent transition-colors p-1"
                  onClick={() => {
                    if (isEditLocked) {
                      setIsEditLocked(false);
                      setIsNatalExpanded(true);
                    } else {
                      setShowConfirmUpdate(true);
                    }
                  }}
                >
                  {isEditLocked ? <Wrench size={14} /> : <Check size={14} className="text-vscode-success" />}
                </button>
              ) : (
                <button
                  type="button"
                  className={`${isNatalComplete ? 'text-vscode-success' : 'text-vscode-text-muted'} hover:text-vscode-accent transition-colors p-1`}
                  onClick={() => {
                    if (isNatalComplete) {
                      setShowConfirmUpdate(true);
                    } else {
                      setIsNatalExpanded(true);
                      setIsEditLocked(false);
                    }
                  }}
                >
                  {isNatalComplete ? <Check size={14} /> : <Plus size={14} />}
                </button>
              )}
            </div>
          </div>
          
          {showClientList && clientSuggestions.length > 0 && (
            <div className="absolute z-[100] w-full mt-1 bg-vscode-panel border border-vscode-border rounded shadow-2xl max-h-64 overflow-y-auto p-1">
              {clientSuggestions.map(c => (
                <button
                  key={c.id}
                  className="w-full text-left px-3 py-2.5 hover:bg-vscode-active rounded transition-all"
                  onClick={() => {
                    setFormData({
                      ...formData,
                      clientId: c.id,
                      clientName: c.name,
                      clientQuery: c.name,
                      birthDate: c.birthDate || '',
                      birthTime: c.birthTime || '',
                      birthPlace: c.birthPlace || '',
                      currentLocation: c.currentLocation || '',
                      emailAddress: c.email || '',
                      smsNumber: c.phone || ''
                    });
                    setOriginalClientData(c);
                    setIsEditLocked(true);
                    setIsNatalExpanded(false);
                    setClientSuggestions([]);
                  }}
                >
                  <div className="font-medium text-sm text-vscode-text">{c.name}</div>
                  <div className="text-[10px] text-vscode-text-muted uppercase tracking-tight">{c.birthPlace || 'Global'}</div>
                </button>
              ))}
            </div>
          )}
        </div>

        {/* Natal Section */}
        <div className="space-y-4">
          <button
            onClick={() => setIsNatalExpanded(!isNatalExpanded)}
            className="flex items-center gap-2 text-[11px] font-medium uppercase tracking-wide text-vscode-text-muted hover:text-vscode-accent transition-colors"
          >
            {isNatalExpanded ? <ChevronDown size={14} /> : <ChevronRight size={14} />}
            Natal Data
          </button>
          
          {isNatalExpanded && (
            <div className="space-y-4 animate-in fade-in slide-in-from-top-2 duration-300">
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className={labelClass}>Birth Date</label>
                  <input type="date" disabled={isEditLocked} value={formData.birthDate} onChange={(e) => handleChange('birthDate', e.target.value)} className={inputClass} />
                </div>
                <div>
                  <label className={labelClass}>Birth Time</label>
                  <input type="time" disabled={isEditLocked} value={formData.birthTime} onChange={(e) => handleChange('birthTime', e.target.value)} className={inputClass} />
                </div>
              </div>
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className={labelClass}>Birth City</label>
                  <input type="text" disabled={isEditLocked} value={formData.birthPlace} onChange={(e) => handleChange('birthPlace', e.target.value)} className={inputClass} placeholder="City, Country" />
                </div>
                <div>
                  <label className={labelClass}>Current City</label>
                  <input type="text" disabled={isEditLocked} value={formData.currentLocation} onChange={(e) => handleChange('currentLocation', e.target.value)} className={inputClass} placeholder="City, Country" />
                </div>
              </div>
              {/* Added Contact Info to Natal Data */}
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className={labelClass}>Email Address</label>
                  <input type="email" disabled={isEditLocked} value={formData.emailAddress} onChange={(e) => handleChange('emailAddress', e.target.value)} className={inputClass} placeholder="client@example.com" />
                </div>
                <div>
                  <label className={labelClass}>SMS Number</label>
                  <input type="text" disabled={isEditLocked} value={formData.smsNumber} onChange={(e) => handleChange('smsNumber', e.target.value.replace(/[^\d+]/g, ''))} className={inputClass} placeholder="+61 400 000 000" />
                </div>
              </div>
            </div>
          )}
        </div>

        {/* Logistics Section */}
        <div className="space-y-4 pt-6 border-t border-vscode-border">
          <label className={labelClass}>Logistics</label>
          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className={labelClass}>Booking Date</label>
              <input type="date" value={formData.bookingDate} onChange={(e) => handleChange('bookingDate', e.target.value)} className={inputClass} />
            </div>
            <div>
              <label className={labelClass}>Booking Time</label>
              <input type="time" value={formData.bookingTime} onChange={(e) => handleChange('bookingTime', e.target.value)} className={inputClass} />
            </div>
          </div>

          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className={labelClass}>Type</label>
              <select value={formData.bookingType} onChange={(e) => handleChange('bookingType', e.target.value)} className={inputClass}>
                {bookingTypes.map(t => <option key={t} value={t}>{t}</option>)}
              </select>
            </div>
            
            <div className="relative">
              <label className={labelClass}>Reminders</label>
              <div className="flex gap-5 px-1 h-[38px] items-center">
                <label className="flex items-center gap-2 cursor-pointer group">
                  <input
                    type="checkbox"
                    checked={formData.smsReminders}
                    onChange={(e) => handleChange('smsReminders', e.target.checked)}
                    className="w-5 h-5 rounded border-vscode-border text-vscode-accent transition-all"
                  />
                  <span className="text-[10px] font-black uppercase opacity-40 group-hover:opacity-100 tracking-tighter">SMS</span>
                </label>
                <label className="flex items-center gap-2 cursor-pointer group">
                  <input
                    type="checkbox"
                    checked={formData.emailReminders}
                    onChange={(e) => handleChange('emailReminders', e.target.checked)}
                    className="w-5 h-5 rounded border-vscode-border text-vscode-accent transition-all"
                  />
                  <span className="text-[10px] font-black uppercase opacity-40 group-hover:opacity-100 tracking-tighter">Email</span>
                </label>
              </div>
            </div>
          </div>

          <div className="space-y-3">
            {formData.smsReminders && (
              <div className="animate-in fade-in slide-in-from-left-2">
                <label className={labelClass}>Mobile Number (Active)</label>
                <input 
                  type="text" 
                  value={formData.smsNumber} 
                  onChange={(e) => handleChange('smsNumber', e.target.value.replace(/[^\d+]/g, ''))}
                  className={inputClass} 
                  placeholder="+61 400 000 000" 
                />
              </div>
            )}
            {formData.emailReminders && (
              <div className="animate-in fade-in slide-in-from-left-2">
                <label className={labelClass}>Email Address (Active)</label>
                <input 
                  type="email" 
                  value={formData.emailAddress} 
                  onChange={(e) => handleChange('emailAddress', e.target.value)}
                  className={inputClass} 
                  placeholder="client@example.com" 
                />
              </div>
            )}
          </div>

          <div>
            <label className={labelClass}>Notes</label>
            <textarea value={formData.notes} onChange={(e) => handleChange('notes', e.target.value)} className={`${inputClass} min-h-[100px] py-2`} placeholder="Objectives..." />
          </div>

          <div className="grid grid-cols-2 gap-4 items-end pt-2">
            <div className="relative">
              <label className={labelClass}>Amount</label>
              <div className="relative flex items-center">
                <span className="absolute left-3 text-vscode-text-muted text-xs">$</span>
                <input 
                  type="text" 
                  value={formData.bookingAmount} 
                  onChange={(e) => handleChange('bookingAmount', e.target.value.replace(/[^\d.]/g, ''))}
                  className={`${inputClass} pl-7 font-mono`} 
                  placeholder="0.00" 
                />
              </div>
            </div>
            <div className="flex items-center justify-end pb-1 pr-1">
              <label className="flex items-center gap-3 cursor-pointer group">
                <span className="text-[10px] font-black uppercase text-vscode-text-muted group-hover:text-vscode-text transition-colors">Paid</span>
                <div className={`w-10 h-5.5 rounded-full relative transition-all duration-300 shadow-inner ${formData.isPaid ? 'bg-vscode-success' : 'bg-vscode-input'}`}>
                  <div className={`absolute top-1 left-1 w-3.5 h-3.5 bg-vscode-text rounded-full transition-transform duration-300 shadow-sm ${formData.isPaid ? 'translate-x-4.5' : ''}`}></div>
                </div>
                <input type="checkbox" className="hidden" checked={formData.isPaid} onChange={(e) => handleChange('isPaid', e.target.checked)} />
              </label>
            </div>
          </div>
        </div>
      </div>

      <div className="p-4 border-t border-vscode-border bg-vscode-panel">
        <button
          disabled={!isFormValid || isSubmitting}
          onClick={() => setShowBookingPreview(true)}
          className="w-full py-2.5 rounded bg-vscode-accent text-white hover:bg-vscode-accent-hover active:scale-[0.98] transition-all font-medium text-xs uppercase tracking-wide disabled:opacity-20"
        >
          {isSubmitting ? 'Processing...' : 'Create Booking'}
        </button>
      </div>

      {showConfirmUpdate && (
        <div className="fixed inset-0 bg-black/80 backdrop-blur-sm flex items-center justify-center z-[200] p-6">
          <div className="bg-vscode-panel rounded border border-vscode-border shadow-2xl max-w-md w-full overflow-hidden">
            <div className="p-6 bg-vscode-sidebar border-b border-vscode-border flex items-center gap-3">
              <div className="w-8 h-8 bg-vscode-accent/20 text-vscode-accent rounded-full flex items-center justify-center">
                <AlertCircle size={18} />
              </div>
              <h3 className="font-medium uppercase tracking-tight text-sm text-vscode-text">
                {formData.clientId ? 'Verify Profile Update' : 'Initialize New Identity'}
              </h3>
            </div>
            
            <div className="p-6 space-y-6">
              {formData.clientId && originalClientData ? (
                <div className="space-y-1">
                  <ComparisonRow label="Name" oldVal={originalClientData.name} newVal={formData.clientName || formData.clientQuery} />
                  <ComparisonRow label="Birth Date" oldVal={originalClientData.birthDate || ''} newVal={formData.birthDate} />
                  <ComparisonRow label="Birth Time" oldVal={originalClientData.birthTime || ''} newVal={formData.birthTime} />
                  <ComparisonRow label="Birth City" oldVal={originalClientData.birthPlace || ''} newVal={formData.birthPlace} />
                  <ComparisonRow label="Current City" oldVal={originalClientData.currentLocation || ''} newVal={formData.currentLocation} />
                  <ComparisonRow label="Email" oldVal={originalClientData.email || ''} newVal={formData.emailAddress} />
                  <ComparisonRow label="Phone" oldVal={originalClientData.phone || ''} newVal={formData.smsNumber} />
                </div>
              ) : (
                <div className="space-y-0.5">
                  <SummaryRow label="Name" value={formData.clientQuery} />
                  <SummaryRow label="Birth Date" value={formData.birthDate} />
                  <SummaryRow label="Birth Time" value={formData.birthTime} />
                  <SummaryRow label="Birth City" value={formData.birthPlace} />
                  <SummaryRow label="Current City" value={formData.currentLocation} />
                  <SummaryRow label="Email" value={formData.emailAddress} />
                  <SummaryRow label="Phone" value={formData.smsNumber} />
                </div>
              )}
              
              <div className="flex gap-3 pt-2">
                <button
                  onClick={() => setShowConfirmUpdate(false)}
                  className="flex-1 py-2.5 text-xs font-medium uppercase tracking-wide text-vscode-text-muted hover:text-vscode-text transition-colors"
                >
                  Cancel
                </button>
                <button
                  onClick={handleUpdateClient}
                  className="flex-1 py-2.5 bg-vscode-accent text-white rounded font-medium text-xs uppercase tracking-wide hover:bg-vscode-accent-hover active:scale-[0.98] transition-all"
                >
                  Confirm Write
                </button>
              </div>
            </div>
          </div>
        </div>
      )}

      {showBookingPreview && (
        <div className="fixed inset-0 bg-black/80 backdrop-blur-md flex items-center justify-center z-[200] p-6">
          <div className="bg-vscode-panel rounded border border-vscode-border shadow-2xl max-w-sm w-full overflow-hidden">
            <div className="px-6 py-4 border-b border-vscode-border flex justify-between items-center bg-vscode-sidebar">
              <span className="font-medium text-xs uppercase text-vscode-text-muted tracking-wide">Preview</span>
              <button onClick={() => setShowBookingPreview(false)} className="p-1 hover:bg-vscode-input rounded-full"><X size={16} className="text-vscode-text" /></button>
            </div>
            <div className="p-8">
              <div className={`p-5 rounded border-2 bg-vscode-bg relative ${
                formData.isPaid ? 'border-vscode-success' : 'border-vscode-error'
              }`}>
                <div className="flex justify-between items-start mb-4">
                  <div>
                    <div className="text-lg font-medium uppercase tracking-tight text-vscode-text">{formData.clientName || formData.clientQuery || 'GUEST'}</div>
                    <div className="text-[10px] font-mono text-vscode-text-muted">{formData.bookingDate} // {formData.bookingTime}</div>
                  </div>
                  <div className="w-3 h-3 rounded-full bg-vscode-accent shadow-[0_0_10px_rgba(0,122,204,0.5)]"></div>
                </div>
                <div className="text-xs space-y-2">
                  <div className="flex gap-2"><span className="text-vscode-text-muted font-medium uppercase text-[9px] w-8">Type</span> <span className="font-medium text-vscode-text">{formData.bookingType}</span></div>
                  <div className="flex gap-2"><span className="text-vscode-text-muted font-medium uppercase text-[9px] w-8">Loc</span> <span className="font-medium truncate text-vscode-text">{formData.currentLocation || 'Melbourne CBD'}</span></div>
                  <div className="flex justify-between items-end mt-6 pt-4 border-t border-vscode-border">
                    <div className="flex flex-col">
                      <span className="text-[8px] font-medium text-vscode-text-muted uppercase">Revenue</span>
                      <span className="font-medium text-sm text-vscode-accent">${formData.bookingAmount}</span>
                    </div>
                    <span className={`text-[9px] font-medium px-2 py-1 rounded uppercase tracking-wide ${
                      formData.isPaid ? 'bg-vscode-success/20 text-vscode-success' : 'bg-vscode-error/20 text-vscode-error'
                    }`}>
                      {formData.isPaid ? 'Paid' : 'Unpaid'}
                    </span>
                  </div>
                </div>
              </div>
              <div className="flex flex-col gap-2 mt-8">
                <button onClick={handleCreateBooking} className="w-full py-3 bg-vscode-accent text-white rounded font-medium text-xs uppercase tracking-wide hover:bg-vscode-accent-hover active:scale-[0.98] transition-all">Confirm & Save</button>
                <button onClick={() => setShowBookingPreview(false)} className="w-full py-2 text-[10px] font-medium uppercase tracking-wide text-vscode-text-muted hover:text-vscode-text transition-colors">Discard</button>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
