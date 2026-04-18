import React, { useEffect, useRef, useState } from 'react';
import { Clock, Mail, Ban, RefreshCw, Pencil, Check, X, Trash2, Plus, GripVertical, ChevronDown, ChevronRight } from 'lucide-react';
import GridLayout, { Layout } from 'react-grid-layout';
import 'react-grid-layout/css/styles.css';
import 'react-resizable/css/styles.css';
import { Client } from '../types/client';
import { AstroSignIcon } from './AstroSignIcon';
import { SessionTimeline } from './SessionTimeline';
import {
  fetchQueuedMessages,
  cancelQueuedMessage,
  QueuedMessage,
  updateClient,
  uploadClientPhoto,
  uploadClientChart,
  deleteClientChart,
  assetUrl,
} from '../lib/api';

function useSessionBool(key: string, initial: boolean): [boolean, (v: boolean) => void] {
  const [v, setV] = useState<boolean>(() => {
    try { const s = sessionStorage.getItem(key); return s === null ? initial : s === '1'; } catch { return initial; }
  });
  const set = (next: boolean) => { setV(next); try { sessionStorage.setItem(key, next ? '1' : '0'); } catch {} };
  return [v, set];
}

function Section({ id, title, children, defaultOpen = true, right }: { id: string; title: string; children: React.ReactNode; defaultOpen?: boolean; right?: React.ReactNode }) {
  const [open, setOpen] = useSessionBool(`sandhi.section.${id}`, defaultOpen);
  return (
    <div className="mb-8">
      <div className="flex items-center justify-between mb-4 cursor-pointer select-none" onClick={() => setOpen(!open)}>
        <h3 className="text-xs font-medium uppercase tracking-wide text-vscode-text-muted flex items-center gap-2">
          {open ? <ChevronDown size={12} /> : <ChevronRight size={12} />}
          {title}
        </h3>
        {right && <div onClick={(e) => e.stopPropagation()}>{right}</div>}
      </div>
      {open && <div>{children}</div>}
    </div>
  );
}

interface ClientProfileProps {
  client: Client | null;
  scrollToUpcoming?: boolean;
  onScrollComplete?: () => void;
  onClientUpdated?: () => void;
}

export function ClientProfile({ client, scrollToUpcoming, onScrollComplete, onClientUpdated }: ClientProfileProps) {
  const upcomingRef = useRef<HTMLDivElement>(null);
  const containerRef = useRef<HTMLDivElement>(null);

  const [queuedMessages, setQueuedMessages] = useState<QueuedMessage[]>([]);
  const [isLoadingComms, setIsLoadingComms] = useState(false);
  const [cancellingIds, setCancellingIds] = useState<Set<number>>(new Set());

  const [editingDetails, setEditingDetails] = useState(false);
  const [editingCharts, setEditingCharts] = useState(false);
  const [draftClient, setDraftClient] = useState<Partial<Client>>({});
  const [draftCharts, setDraftCharts] = useState<string[]>([]);
  const [draftCols, setDraftCols] = useState<number>(12);
  const [draftLayout, setDraftLayout] = useState<Layout[]>([]);
  const [chartContainerW, setChartContainerW] = useState<number>(1000);
  const chartEditRef = useRef<HTMLDivElement>(null);
  const [savingDetails, setSavingDetails] = useState(false);
  const [uploadingPhoto, setUploadingPhoto] = useState(false);
  const [uploadingChart, setUploadingChart] = useState(false);
  const photoInputRef = useRef<HTMLInputElement>(null);
  const chartInputRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    setEditingDetails(false);
    setEditingCharts(false);
    setDraftClient({});
    setDraftCharts([]);
    setDraftLayout([]);
  }, [client?.id]);

  useEffect(() => {
    const el = chartEditRef.current;
    if (!el) return;
    const ro = new ResizeObserver(entries => {
      for (const e of entries) {
        const w = e.contentRect.width;
        if (w > 0) setChartContainerW(w);
      }
    });
    ro.observe(el);
    const initW = el.getBoundingClientRect().width;
    if (initW > 0) setChartContainerW(initW);
    return () => ro.disconnect();
  }, [editingCharts, client?.id]);

  const sizeForImage = (url: string, cols: number, containerW: number): Promise<{ w: number; h: number }> => {
    return new Promise((resolve) => {
      const img = new Image();
      img.onload = () => {
        const w = 6;
        const pxW = (containerW / cols) * w;
        const pxH = pxW * (img.naturalHeight / img.naturalWidth);
        const h = Math.max(3, Math.round(pxH / 40));
        resolve({ w, h });
      };
      img.onerror = () => resolve({ w: 6, h: 6 });
      img.src = url;
    });
  };

  const handlePhotoPick = () => photoInputRef.current?.click();

  const handlePhotoUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    e.target.value = '';
    if (!file || !client) return;
    setUploadingPhoto(true);
    try {
      await uploadClientPhoto(client.id, file);
      onClientUpdated?.();
    } catch (err) {
      console.error('Photo upload failed:', err);
      alert('Photo upload failed');
    } finally {
      setUploadingPhoto(false);
    }
  };

  const buildDefaultLayout = (urls: string[], cols: number): Layout[] => {
    const itemW = Math.max(3, Math.floor(cols / 2));
    const itemH = 6;
    return urls.map((u, i) => ({
      i: u,
      x: (i * itemW) % cols,
      y: Math.floor((i * itemW) / cols) * itemH,
      w: itemW,
      h: itemH,
    }));
  };

  const handleEnterChartEdit = () => {
    const urls = client?.charts ? [...client.charts] : [];
    setDraftCharts(urls);
    const grid = (client as any)?.chartGrid || {};
    const cols = grid.cols || 12;
    setDraftCols(cols);
    const saved: Layout[] = Array.isArray(grid.layout) ? grid.layout : [];
    const merged: Layout[] = urls.map((u, i) => {
      const prev = saved.find(l => l.i === u);
      return prev || buildDefaultLayout([u], cols)[0] || { i: u, x: (i * 6) % cols, y: Math.floor(i / 2) * 6, w: 6, h: 6 };
    });
    setDraftLayout(merged);
    setEditingCharts(true);
  };

  const handleCancelChartEdit = () => {
    setEditingCharts(false);
    setDraftCharts([]);
    setDraftLayout([]);
  };

  const handleAddChart = () => chartInputRef.current?.click();

  const uploadChartFile = async (file: File) => {
    if (!client) return;
    const ok = file.type.startsWith('image/') || file.type === 'application/pdf';
    if (!ok) { alert(`Unsupported file: ${file.type || file.name}`); return; }
    setUploadingChart(true);
    try {
      const res = await uploadClientChart(client.id, file);
      setDraftCharts(res.charts);
      const known = new Set(draftLayout.map(l => l.i));
      const additions = res.charts.filter(u => !known.has(u));
      const sized = await Promise.all(additions.map(u => sizeForImage(assetUrl(u) || u, draftCols, chartContainerW || 1000)));
      setDraftLayout(prev => {
        let yMax = prev.reduce((m, l) => Math.max(m, l.y + l.h), 0);
        const adds: Layout[] = additions.map((u, idx) => ({ i: u, x: (idx * 6) % draftCols, y: yMax, w: sized[idx].w, h: sized[idx].h }));
        return [...prev, ...adds];
      });
    } catch (err) {
      console.error('Chart upload failed:', err);
      alert('Chart upload failed');
    } finally {
      setUploadingChart(false);
    }
  };

  const handleChartUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const files = Array.from(e.target.files || []);
    e.target.value = '';
    for (const f of files) await uploadChartFile(f);
  };

  const handleFileDrop = async (e: React.DragEvent) => {
    e.preventDefault();
    const files = Array.from(e.dataTransfer.files || []);
    if (files.length === 0) return;
    if (!editingCharts) handleEnterChartEdit();
    for (const f of files) await uploadChartFile(f);
  };

  const handleRemoveChart = async (url: string) => {
    if (!client) return;
    try {
      const res = await deleteClientChart(client.id, url);
      setDraftCharts(res.charts);
      setDraftLayout(prev => prev.filter(l => l.i !== url));
    } catch (err) {
      console.error('Chart delete failed:', err);
    }
  };

  const handleChartDrop = (targetIdx: number) => {
    if (dragIndex === null || dragIndex === targetIdx) return;
    setDraftCharts(prev => {
      const next = [...prev];
      const [moved] = next.splice(dragIndex, 1);
      next.splice(targetIdx, 0, moved);
      return next;
    });
    setDragIndex(null);
  };

  const handleSaveCharts = async () => {
    if (!client) return;
    try {
      const layout = draftLayout
        .filter(l => draftCharts.includes(l.i))
        .map(l => ({ i: l.i, x: l.x, y: l.y, w: l.w, h: l.h }));
      await updateClient(client.id, { charts: draftCharts, chartGrid: { cols: draftCols, layout } } as any);
      setEditingCharts(false);
      onClientUpdated?.();
    } catch (err) {
      console.error('Failed to save chart order:', err);
    }
  };

  const handleEnterDetailsEdit = () => {
    if (!client) return;
    setDraftClient({
      name: client.name,
      email: client.email,
      phone: client.phone,
      birthDate: client.birthDate,
      birthTime: client.birthTime,
      birthPlace: client.birthPlace,
      currentLocation: client.currentLocation,
      summary: client.summary,
    });
    setEditingDetails(true);
  };

  const handleCancelDetails = () => {
    setEditingDetails(false);
    setDraftClient({});
  };

  const handleSaveDetails = async () => {
    if (!client) return;
    setSavingDetails(true);
    try {
      const changed: Partial<Client> = {};
      (Object.keys(draftClient) as (keyof Client)[]).forEach((k) => {
        if (draftClient[k] !== (client as any)[k]) (changed as any)[k] = draftClient[k];
      });
      const birthChanged = ['birthDate','birthTime','birthPlace'].some(k => k in changed);
      if (birthChanged) {
        try {
          const resp = await fetch(`${(import.meta as any).env.VITE_API_BASE || 'http://localhost:8001/api'}/clients/${client.id}/comms-impact`);
          const impact = await resp.json();
          const msg = `Birth data changed.\n\n• ${impact.future} future queued comms will be recalculated.\n• ${impact.past} past comms already sent — those were scheduled against the old chart and may have gone at the wrong time.\n\nContinue?`;
          if (!window.confirm(msg)) { setSavingDetails(false); return; }
        } catch (e) { console.warn('impact fetch failed', e); }
      }
      if (Object.keys(changed).length > 0) {
        await updateClient(client.id, changed);
        onClientUpdated?.();
      }
      setEditingDetails(false);
    } catch (err) {
      console.error('Save failed:', err);
      alert('Save failed');
    } finally {
      setSavingDetails(false);
    }
  };

  useEffect(() => {
    if (!client) { setQueuedMessages([]); return; }
    setIsLoadingComms(true);
    fetchQueuedMessages({ clientId: parseInt(client.id), limit: 50 })
      .then(msgs => setQueuedMessages(msgs))
      .catch(err => console.error('Failed to load client comms:', err))
      .finally(() => setIsLoadingComms(false));
  }, [client?.id]);

  const handleCancelMessage = async (messageId: number) => {
    setCancellingIds(prev => new Set(prev).add(messageId));
    try {
      await cancelQueuedMessage(messageId);
      setQueuedMessages(msgs => msgs.filter(m => m.id !== messageId));
    } catch (err) {
      console.error('Failed to cancel:', err);
    } finally {
      setCancellingIds(prev => { const n = new Set(prev); n.delete(messageId); return n; });
    }
  };

  useEffect(() => {
    if (scrollToUpcoming && client && upcomingRef.current && containerRef.current) {
      const timer = setTimeout(() => {
        const element = upcomingRef.current;
        const container = containerRef.current;
        
        if (element && container) {
          // Scroll to the top of the section minus 20px
          const targetY = element.offsetTop - 20;
          
          container.scrollTo({
            top: targetY,
            behavior: 'smooth'
          });
        }
        
        if (onScrollComplete) onScrollComplete();
      }, 150);
      return () => clearTimeout(timer);
    }
  }, [scrollToUpcoming, client, onScrollComplete]);

  if (!client) {
    return (
      <div className="flex items-center justify-center h-full text-vscode-text-muted bg-vscode-bg font-sans uppercase tracking-wide font-medium opacity-20 text-4xl">
        Select Identity
      </div>
    );
  }

  return (
    <div
      ref={containerRef}
      className="h-full overflow-y-auto p-8 bg-vscode-bg custom-scrollbar font-sans relative"
    >
      {/* Details edit pencil / save-cancel (top-right of page) */}
      <div className="absolute top-6 right-8 flex gap-2 z-10">
        {editingDetails ? (
          <>
            <button
              onClick={handleSaveDetails}
              disabled={savingDetails}
              className="p-2 rounded bg-vscode-success/10 text-vscode-success hover:bg-vscode-success/20 border border-vscode-success/40"
              title="Save client details"
            >
              <Check size={16} />
            </button>
            <button
              onClick={handleCancelDetails}
              className="p-2 rounded bg-vscode-panel text-vscode-text-muted hover:bg-vscode-input border border-vscode-border"
              title="Cancel"
            >
              <X size={16} />
            </button>
          </>
        ) : (
          <button
            onClick={handleEnterDetailsEdit}
            className="p-2 rounded bg-vscode-panel text-vscode-text-muted hover:bg-vscode-input border border-vscode-border"
            title="Edit all client details"
          >
            <Pencil size={16} />
          </button>
        )}
      </div>

      <input ref={photoInputRef} type="file" accept="image/*" className="hidden" onChange={handlePhotoUpload} />
      <input ref={chartInputRef} type="file" accept="image/*,application/pdf" multiple className="hidden" onChange={handleChartUpload} />

      {/* Top Block */}
      <div className="mb-12">
        <div className="flex gap-10 mb-8 items-start">
          <div className="flex flex-col items-center gap-4">
            <div className="relative group">
              <img
                src={assetUrl(client.photo) || `https://api.dicebear.com/7.x/avataaars/svg?seed=${client.name.replace(' ', '')}`}
                alt={client.name}
                className="w-40 h-40 rounded-full object-cover border-2 border-vscode-border"
              />
              <button
                onClick={handlePhotoPick}
                disabled={uploadingPhoto}
                className="absolute top-1 right-1 p-1.5 rounded-full bg-vscode-panel/90 text-vscode-text-muted hover:bg-vscode-accent hover:text-white border border-vscode-border opacity-0 group-hover:opacity-100 transition-opacity"
                title="Upload profile photo"
              >
                {uploadingPhoto ? <RefreshCw size={14} className="animate-spin" /> : <Pencil size={14} />}
              </button>
            </div>
            <div className="flex flex-col gap-1 text-vscode-text text-lg font-mono leading-tight">
              <div className="flex items-center gap-2"><span className="w-4 text-center">☉</span><span className="opacity-40">-</span><AstroSignIcon sign={client.solarSign || 'aries'} size={22} /><span className="text-xs uppercase tracking-wide opacity-60">{client.solarSign}</span></div>
              <div className="flex items-center gap-2"><span className="w-4 text-center">+</span><span className="opacity-40">-</span><AstroSignIcon sign={client.natalSign || 'aries'} size={22} /><span className="text-xs uppercase tracking-wide opacity-60">{client.natalSign}</span></div>
              <div className="flex items-center gap-2"><span className="w-4 text-center">☽</span><span className="opacity-40">-</span><AstroSignIcon sign={client.lunarSign || 'aries'} size={22} /><span className="text-xs uppercase tracking-wide opacity-60">{client.lunarSign}</span></div>
            </div>
          </div>
          <div className="flex-1 pt-2">
            <div className="mb-6">
              {editingDetails ? (
                <input
                  value={draftClient.name ?? ''}
                  onChange={(e) => setDraftClient(d => ({ ...d, name: e.target.value }))}
                  className="mb-2 text-4xl font-medium tracking-tight uppercase text-vscode-text bg-vscode-input border border-vscode-border rounded px-2 py-1 w-full max-w-xl"
                />
              ) : (
                <div className="mb-2 text-4xl font-medium tracking-tight uppercase text-vscode-text">{client.name}</div>
              )}

              {editingDetails ? (
                <div className="flex gap-3 mb-4">
                  <input
                    value={draftClient.email ?? ''}
                    onChange={(e) => setDraftClient(d => ({ ...d, email: e.target.value }))}
                    placeholder="email"
                    className="text-xs bg-vscode-input border border-vscode-border rounded px-2 py-1 text-vscode-text"
                  />
                  <input
                    value={draftClient.phone ?? ''}
                    onChange={(e) => setDraftClient(d => ({ ...d, phone: e.target.value }))}
                    placeholder="phone"
                    className="text-xs bg-vscode-input border border-vscode-border rounded px-2 py-1 text-vscode-text"
                  />
                </div>
              ) : (
                <div className="flex gap-4 mb-4">
                  {client.email && (
                    <div className="text-[10px] font-medium uppercase tracking-wide bg-vscode-accent/10 text-vscode-link px-2 py-1 rounded border border-vscode-accent/20">
                      {client.email}
                    </div>
                  )}
                  {client.phone && (
                    <div className="text-[10px] font-medium uppercase tracking-wide bg-vscode-panel text-vscode-text-muted px-2 py-1 rounded border border-vscode-border">
                      {client.phone}
                    </div>
                  )}
                </div>
              )}

              {editingDetails ? (
                <div className="grid grid-cols-2 gap-3 mb-4 max-w-2xl">
                  <input
                    type="date"
                    value={draftClient.birthDate ?? ''}
                    onChange={(e) => setDraftClient(d => ({ ...d, birthDate: e.target.value }))}
                    className="text-xs bg-vscode-input border border-vscode-border rounded px-2 py-1 text-vscode-text"
                  />
                  <input
                    type="time"
                    value={draftClient.birthTime ?? ''}
                    onChange={(e) => setDraftClient(d => ({ ...d, birthTime: e.target.value }))}
                    className="text-xs bg-vscode-input border border-vscode-border rounded px-2 py-1 text-vscode-text"
                  />
                  <input
                    value={draftClient.birthPlace ?? ''}
                    onChange={(e) => setDraftClient(d => ({ ...d, birthPlace: e.target.value }))}
                    placeholder="birth place (City, Country)"
                    className="text-xs bg-vscode-input border border-vscode-border rounded px-2 py-1 text-vscode-text"
                  />
                  <input
                    value={draftClient.currentLocation ?? ''}
                    onChange={(e) => setDraftClient(d => ({ ...d, currentLocation: e.target.value }))}
                    placeholder="current location"
                    className="text-xs bg-vscode-input border border-vscode-border rounded px-2 py-1 text-vscode-text"
                  />
                </div>
              ) : (
                <div className="text-vscode-text-muted mb-4 text-xs font-medium uppercase tracking-wide flex gap-2 items-center">
                  <span>Born {(client as any).birthDateDisplay || client.birthDate}</span>
                  <span className="opacity-30">|</span>
                  <span>{client.birthPlace}</span>
                  <span className="opacity-30">|</span>
                  <span className="text-vscode-accent">{client.currentLocation}</span>
                </div>
              )}

              {editingDetails ? (
                <textarea
                  value={draftClient.summary ?? ''}
                  onChange={(e) => setDraftClient(d => ({ ...d, summary: e.target.value }))}
                  rows={3}
                  placeholder="summary"
                  className="text-sm bg-vscode-input border border-vscode-border rounded px-3 py-2 text-vscode-text w-full max-w-2xl"
                />
              ) : (
                <p className="text-vscode-text leading-relaxed text-sm max-w-2xl border-l-2 border-vscode-border pl-6 italic">
                  {client.summary}
                </p>
              )}
            </div>
          </div>
        </div>

        <Section id="chart" title="Chart">
        <div
          className="w-full bg-vscode-sidebar rounded overflow-hidden border border-vscode-border relative group"
          onDragOver={(e) => { if (e.dataTransfer.types?.includes('Files')) e.preventDefault(); }}
          onDrop={handleFileDrop}
        >
          {/* Chart edit toolbar */}
          <div className="absolute top-3 right-3 z-10 flex gap-2">
            {editingCharts ? (
              <>
                <button
                  onClick={handleAddChart}
                  disabled={uploadingChart}
                  className="p-2 rounded bg-vscode-panel/95 text-vscode-text hover:bg-vscode-accent hover:text-white border border-vscode-border"
                  title="Add chart image"
                >
                  {uploadingChart ? <RefreshCw size={14} className="animate-spin" /> : <Plus size={14} />}
                </button>
                <button
                  onClick={handleSaveCharts}
                  className="p-2 rounded bg-vscode-success/10 text-vscode-success hover:bg-vscode-success/20 border border-vscode-success/40"
                  title="Save chart arrangement"
                >
                  <Check size={14} />
                </button>
                <button
                  onClick={handleCancelChartEdit}
                  className="p-2 rounded bg-vscode-panel/95 text-vscode-text-muted hover:bg-vscode-input border border-vscode-border"
                  title="Cancel"
                >
                  <X size={14} />
                </button>
              </>
            ) : (
              <button
                onClick={handleEnterChartEdit}
                className="p-2 rounded bg-vscode-panel/95 text-vscode-text-muted hover:bg-vscode-accent hover:text-white border border-vscode-border opacity-0 group-hover:opacity-100 transition-opacity"
                title="Edit chart images"
              >
                <Pencil size={14} />
              </button>
            )}
          </div>

          {editingCharts ? (
            <div className="p-6" ref={chartEditRef}>
              {draftCharts.length === 0 ? (
                <div className="text-center py-20 text-vscode-text-muted text-xs uppercase tracking-wide">
                  No chart images. Click + to add.
                </div>
              ) : (
                <GridLayout
                  className="layout"
                  layout={draftLayout}
                  cols={draftCols}
                  rowHeight={40}
                  width={chartContainerW}
                  margin={[12, 12]}
                  onLayoutChange={(l) => setDraftLayout(l)}
                  draggableHandle=".chart-drag-handle"
                  compactType="vertical"
                  resizeHandles={['s','w','e','n','sw','nw','se','ne']}
                >
                  {draftCharts.map((url) => (
                    <div key={url} className="relative rounded-xl border-2 border-vscode-border overflow-hidden bg-vscode-panel">
                      <img src={assetUrl(url)} alt={url} className="w-full h-full object-contain pointer-events-none" />
                      <div className="chart-drag-handle absolute top-2 left-2 p-1 rounded bg-vscode-panel/90 text-vscode-text-muted border border-vscode-border cursor-grab active:cursor-grabbing">
                        <GripVertical size={12} />
                      </div>
                      <button
                        onClick={() => handleRemoveChart(url)}
                        className="absolute top-2 right-2 p-1.5 rounded bg-vscode-error/10 text-vscode-error hover:bg-vscode-error hover:text-white border border-vscode-error/40"
                        title="Remove chart"
                      >
                        <Trash2 size={12} />
                      </button>
                    </div>
                  ))}
                </GridLayout>
              )}
            </div>
          ) : (client.charts && client.charts.length > 0) ? (
            <div className="p-6" ref={chartEditRef}>
              {(() => {
                const grid = (client as any).chartGrid as { cols?: number; layout?: Layout[] } | undefined;
                const cols = grid?.cols || 12;
                const saved = Array.isArray(grid?.layout) ? grid!.layout! : [];
                const layout: Layout[] = client.charts.map((u, i) => {
                  const prev = saved.find(l => l.i === u);
                  return prev || { i: u, x: (i * 6) % cols, y: Math.floor(i / 2) * 6, w: 6, h: 6 };
                });
                return (
                  <GridLayout
                    className="layout"
                    layout={layout}
                    cols={cols}
                    rowHeight={40}
                    width={chartContainerW}
                    margin={[12, 12]}
                    isDraggable={false}
                    isResizable={false}
                    compactType="vertical"
                  >
                    {client.charts.map((url) => (
                      <div key={url} className="rounded-xl overflow-hidden bg-vscode-panel border border-vscode-border">
                        <img src={assetUrl(url)} alt={url} className="w-full h-full object-contain" />
                      </div>
                    ))}
                  </GridLayout>
                );
              })()}
            </div>
          ) : (
            <div className="w-full h-[500px] flex items-center justify-center text-vscode-text-muted text-sm uppercase tracking-widest opacity-40">
              No chart images — hover and click the pencil to add
            </div>
          )}
        </div>
        </Section>
      </div>

      {/* Upcoming Bookings Block */}
      {client.upcomingBookings && client.upcomingBookings.length > 0 && (
        <div ref={upcomingRef}>
        <Section id="upcoming" title="Upcoming Sessions">
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
            {client.upcomingBookings.map((booking, index) => (
              <div key={index} className={`p-6 rounded border bg-vscode-panel relative transition-all ${
                booking.paid ? 'border-vscode-success/50' : 'border-vscode-error/50'
              }`}>
                <div className="flex justify-between items-start mb-4">
                  <div>
                    <div className="text-sm font-medium uppercase tracking-tight text-vscode-text">{booking.date}</div>
                    <div className="text-[10px] font-mono text-vscode-text-muted">{booking.time} · {booking.daysAway} days remaining</div>
                  </div>
                  <div className={`w-3 h-3 rounded-full ${booking.paid ? 'bg-vscode-success' : 'bg-vscode-error'} animate-pulse`}></div>
                </div>
                <div className="text-xs space-y-2">
                  <div className="flex gap-2"><span className="text-vscode-text-muted font-medium uppercase text-[9px] w-10">Type</span> <span className="font-medium text-vscode-text">{booking.service_type || booking.notes}</span></div>
                  <div className="flex gap-2"><span className="text-vscode-text-muted font-medium uppercase text-[9px] w-10">Venue</span> <span className="font-medium truncate text-vscode-text">{booking.location}</span></div>
                  {booking.notes && (
                    <div className="flex gap-2 mt-2 pt-2 border-t border-vscode-border italic text-vscode-text-muted">
                      <span className="font-medium uppercase text-[9px] w-10 shrink-0">Notes</span>
                      <span className="leading-tight">{booking.notes}</span>
                    </div>
                  )}
                  <div className="flex justify-between items-end mt-6 pt-4 border-t border-vscode-border">
                    <span className="italic text-vscode-text-muted text-[10px] truncate max-w-[120px]">Confirmed Session</span>
                    <span className={`text-[9px] font-medium px-3 py-1 rounded uppercase tracking-wide ${
                      booking.paid ? 'bg-vscode-success/20 text-vscode-success' : 'bg-vscode-error/20 text-vscode-error'
                    }`}>
                      {booking.paid ? 'Paid' : 'Unpaid'}
                    </span>
                  </div>
                </div>
              </div>
            ))}
          </div>
        </Section>
        </div>
      )}

      <Section id="sessions" title="Session Notes">
        {client.sessions.length > 0 ? (
          <SessionTimeline sessions={client.sessions} />
        ) : (
          <div className="text-center py-10 text-vscode-text-muted uppercase font-medium tracking-wide border border-dashed border-vscode-border rounded">No session notes yet.</div>
        )}
      </Section>

      {/* Queued Communications Block */}
      {(isLoadingComms || queuedMessages.length > 0) && (
        <Section id="queued" title="Queued Communications">
          {isLoadingComms ? (
            <div className="text-[10px] text-vscode-text-muted uppercase tracking-widest animate-pulse py-4">Loading...</div>
          ) : (
            <div className="space-y-2">
              {queuedMessages.map(msg => (
                <div key={msg.id} className="flex items-start gap-4 p-4 bg-vscode-sidebar rounded border border-vscode-border group hover:border-vscode-border transition-colors">
                  <div className={`p-2 rounded flex-shrink-0 ${msg.template?.includes('email') || !msg.template?.includes('sms') ? 'bg-vscode-accent/10 text-vscode-accent' : 'bg-vscode-success/10 text-vscode-success'}`}>
                    <Mail size={12} />
                  </div>
                  <div className="flex-1 min-w-0">
                    <div className="flex items-center gap-2 mb-1">
                      <span className="text-xs font-medium text-vscode-text truncate">{msg.subject}</span>
                      <span className="text-[9px] font-mono px-1.5 py-0.5 rounded bg-vscode-input text-vscode-text-muted flex-shrink-0">{msg.template}</span>
                    </div>
                    <div className="flex items-center gap-3 text-[10px] text-vscode-text-muted">
                      <span className="flex items-center gap-1">
                        <Clock size={9} />
                        {msg.scheduledFor
                          ? new Date(msg.scheduledFor).toLocaleDateString('en-AU', { day: '2-digit', month: 'short', year: 'numeric' })
                          : 'Unscheduled'}
                      </span>
                      <span className={`px-1.5 py-0.5 rounded text-[9px] font-bold uppercase tracking-wider ${
                        msg.status === 'queued' ? 'bg-vscode-accent/10 text-vscode-accent'
                        : msg.status === 'sent' ? 'bg-vscode-success/10 text-vscode-success'
                        : msg.status === 'failed' ? 'bg-vscode-error/10 text-vscode-error'
                        : 'bg-vscode-input text-vscode-text-muted'
                      }`}>
                        {msg.status}
                      </span>
                    </div>
                  </div>
                  {msg.status === 'queued' && (
                    <button
                      onClick={() => handleCancelMessage(msg.id)}
                      disabled={cancellingIds.has(msg.id)}
                      className="opacity-0 group-hover:opacity-100 transition-opacity p-1.5 rounded hover:bg-vscode-error/10 hover:text-vscode-error text-vscode-text-muted flex-shrink-0"
                      title="Cancel message"
                    >
                      {cancellingIds.has(msg.id)
                        ? <RefreshCw size={12} className="animate-spin" />
                        : <Ban size={12} />}
                    </button>
                  )}
                </div>
              ))}
            </div>
          )}
        </Section>
      )}

      {/* Interactions Block */}
      {client.interactions && client.interactions.length > 0 && (
        <Section id="interactions" title="Interaction Timeline">
          <div className="space-y-4">
            {client.interactions.map((interaction, index) => (
              <div key={index} className="p-4 bg-vscode-sidebar rounded border border-vscode-border flex gap-4 items-start">
                <div className={`px-2 py-1 rounded text-[8px] font-medium uppercase tracking-tight ${
                  interaction.type === 'Email' ? 'bg-vscode-accent text-white' :
                  interaction.type === 'Call' ? 'bg-vscode-success text-white' :
                  interaction.type === 'Note' ? 'bg-vscode-warning text-black' :
                  'bg-vscode-panel text-vscode-text'
                }`}>
                  {interaction.type}
                </div>
                <div className="flex-1">
                  <p className="text-xs text-vscode-text mb-1">{interaction.content}</p>
                  <div className="text-[9px] text-vscode-text-muted font-mono uppercase">{(interaction as any).timestamp || (interaction as any).created_at}</div>
                </div>
              </div>
            ))}
          </div>
        </Section>
      )}
    </div>
  );
}