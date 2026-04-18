/**
 * ⚠️ ATTENTION LLM AGENTS ⚠️
 * This file has a recurring bun build issue where it reports "Unexpected end of file before a closing div tag"
 * when the JSX divs are actually properly closed. DO NOT attempt to fix by rearranging JSX structure
 * 1. Check that all divs are closed.
 * 4. Check that ALL DIVS are CLOSED!!!
 */
import React, { useState, useEffect } from 'react';
import { Plus, ChevronDown, ChevronUp, Trash2, Link2, Link2Off, Check, AlertCircle, Clock, Search, RefreshCw, Send, Activity, Inbox, FlaskConical, X, Ban } from 'lucide-react';
import { Dialog, DialogTrigger, DialogContent, DialogClose, DialogTitle, DialogDescription } from './ui/dialog';
import { Table, TableHeader, TableBody, TableRow, TableCell } from './ui/table';
import { Sheet, SheetTrigger, SheetContent, SheetClose } from './ui/sheet';
import { Card, CardHeader, CardTitle, CardDescription, CardContent } from './ui/card';
import { Button } from './ui/button';
import { Checkbox } from './ui/checkbox';
import { Carousel, CarouselContent, CarouselItem, CarouselPrevious, CarouselNext } from './ui/carousel';
import { useComms } from '../contexts/CommsContext';
import { Planet, Operator, DenominatorCategory, TimeUnit, ZodiacSign, Template, EventConfig, Routine } from '../types/comms';
import { previewQueue, enqueueMessages, getCommsStatus, processQueue, fetchCommsLogs, fetchQueuedMessages, cancelQueuedMessage, sendTestMessage, CommsStatus, CommsLog, QueuedMessage } from '../lib/api';

const planets: { symbol: string; name: Planet }[] = [
  { symbol: '☉', name: 'Sun' },
  { symbol: '☽', name: 'Moon' },
  { symbol: '☿', name: 'Mercury' },
  { symbol: '♀', name: 'Venus' },
  { symbol: '♂', name: 'Mars' },
  { symbol: '♃', name: 'Jupiter' },
  { symbol: '♄', name: 'Saturn' },
  { symbol: '☊', name: 'Rahu' },
  { symbol: '☋', name: 'Ketu' },
  { symbol: '♅', name: 'Uranus' },
  { symbol: '♆', name: 'Neptune' },
  { symbol: '♇', name: 'Pluto' },
];

const operators: { name: Operator; label: string }[] = [
  { name: 'transit', label: 'Transit (→)' },
  { name: 'conjunction', label: 'Conjunction (⚭)' },
  { name: 'retrograde', label: 'Retrograde (℞)' },
  { name: 'return', label: 'Return' },
];

const operatorSymbols: Record<Operator, string> = {
  transit: '→',
  conjunction: '⚭',
  retrograde: '℞',
  return: '＋', // Fullwidth plus for return/natal
};

const zodiacSigns: ZodiacSign[] = [
  'Aries', 'Taurus', 'Gemini', 'Cancer', 'Leo', 'Virgo',
  'Libra', 'Scorpio', 'Sagittarius', 'Capricorn', 'Aquarius', 'Pisces',
];

const houses = Array.from({ length: 12 }, (_, i) => i + 1);

const templates: { id: Template; name: string }[] = [
  { id: 'saturn-return-1', name: 'Saturn Return' },
  { id: 'good-omen-1', name: 'Good Omen' },
  { id: 'bad-omen-1', name: 'Bad Omen' },
  { id: 'marriage-1', name: 'Marriage' },
  { id: 'business-1', name: 'Business' },
  { id: 'transformation-1', name: 'Transformation' },
  { id: 'blocked-energy-1', name: 'Blocked Energy' },
  { id: 'sade-sati-1', name: 'Sade Sati' },
  { id: 'custom', name: 'Custom' },
];

interface CommsContentProps {
  selectedClientIds: string[];
}

interface MessagePreview {
  clientId: number;
  clientName: string;
  eventDescription: string;
  eventDate: string;
  scheduledFor: string;
  subject: string;
  body: string;
  templateId: string;
  eventConfig: any;
}

function buildPreview(event: EventConfig): string {
  let templateName = templates.find(t => t.id === event.templateId)?.name || 'Message';
  if (event.templateId === 'custom' && event.customContent) {
    // If it's a custom template, try to use the last part of the comma-separated rule label if it exists
    const parts = event.customContent.split(',').map(p => p.trim());
    if (parts.length > 1) {
      templateName = parts[parts.length - 1];
    } else {
      templateName = event.customContent.substring(0, 30);
      if (event.customContent.length > 30) templateName += '...';
    }
  }

  const operatorLabel = event.operator === 'conjunction' ? 'conjoins' : 
                       event.operator === 'transit' ? 'transits' : 
                       event.operator === 'retrograde' ? 'goes retrograde' : 
                       'returns to natal position';
  
  let target = '';
  if (event.denominatorValue) {
    if (event.operator === 'transit' && event.denominatorCategory === 'planet' && event.houseOffset) {
      const ordinals: Record<number, string> = { 1: '1st', 2: '2nd', 3: '3rd' };
      const houseStr = ordinals[event.houseOffset] || `${event.houseOffset}th`;
      target = ` ${houseStr} from ${event.denominatorValue}`;
    } else {
      target = ` ${event.denominatorValue}`;
    }
  }

  const unit = Math.abs(event.tOffsetValue) === 1 ? event.tOffsetUnit.replace(/s$/, '') : event.tOffsetUnit;
  const timeStr = `${Math.abs(event.tOffsetValue)} ${unit}`;
  
  return `"${templateName}" will be sent ${timeStr} before ${event.planet} ${operatorLabel}${target}`;
}


export function CommsContent({ selectedClientIds }: CommsContentProps) {
  const {
    events,
    setEvents,
    eventGroups,
    setEventGroups,
    routineGroups,
    setRoutineGroups,
    nextId,
    setNextId,
    addEvent,
    removeEvent,
    updateEvent
  } = useComms();

  // --- Group Linking UI State ---
  const [showLinkDialog, setShowLinkDialog] = useState(false);
  const [linkTitle, setLinkTitle] = useState('');
  const [linkDescription, setLinkDescription] = useState('');
  const [selectedEventIds, setSelectedEventIds] = useState<number[]>([]);

  // --- Routines UI State ---
  const [showRoutines, setShowRoutines] = useState(false);
  const [expandedRoutines, setExpandedRoutines] = useState<Record<string, boolean>>({});
  const [selectedRoutines, setSelectedRoutines] = useState<Record<string, boolean>>({});
  
  // --- Preview Dialog State ---
  const [showPreviewDialog, setShowPreviewDialog] = useState(false);
  const [previews, setPreviews] = useState<MessagePreview[]>([]);
  const [tickedPreviews, setTickedPreviews] = useState<Record<number, boolean>>({});
  const [durationValue, setDurationValue] = useState(2);
  const [durationUnit, setDurationUnit] = useState<string>('years');

  // Collapsible Active Groups State
  const [collapsedActiveGroups, setCollapsedActiveGroups] = useState<Record<string, boolean>>({});

  const [isLoading, setIsLoading] = useState(false);
  const [isConfirming, setIsConfirming] = useState(false);
  const [successMessage, setSuccessMessage] = useState('');

  // Comms Status & Logs State
  const [commsStatus, setCommsStatus] = useState<CommsStatus | null>(null);
  const [commsLogs, setCommsLogs] = useState<CommsLog[]>([]);
  const [isLoadingStatus, setIsLoadingStatus] = useState(false);
  const [isProcessingQueue, setIsProcessingQueue] = useState(false);
  const [showLogs, setShowLogs] = useState(false);

  // Queue Browser State
  const [showQueueBrowser, setShowQueueBrowser] = useState(false);
  const [queuedMessages, setQueuedMessages] = useState<QueuedMessage[]>([]);
  const [isLoadingQueue, setIsLoadingQueue] = useState(false);
  const [queueStatusFilter, setQueueStatusFilter] = useState<string>('queued');
  const [cancellingIds, setCancellingIds] = useState<Set<number>>(new Set());

  // Test Send State
  const [showTestSend, setShowTestSend] = useState(false);
  const [testChannel, setTestChannel] = useState<'email' | 'sms'>('email');
  const [testRecipient, setTestRecipient] = useState('');
  const [testSubject, setTestSubject] = useState('Sandhi Test Message');
  const [testBody, setTestBody] = useState('This is a test message from Sandhi to verify your communications pipeline is working correctly.');
  const [testDryRun, setTestDryRun] = useState(false);
  const [isSendingTest, setIsSendingTest] = useState(false);
  const [testResult, setTestResult] = useState<{ success: boolean; message: string } | null>(null);

  const fetchPreviews = async () => {
    if (selectedClientIds.length === 0 || events.length === 0) return;

    setIsLoading(true);
    try {
      const eventConfigs = events.map(e => ({
        planet: e.planet,
        operator: e.operator,
        targetType: e.denominatorCategory,
        target: e.denominatorValue,
        houseOffset: e.houseOffset,
        tOffsetValue: e.tOffsetValue,
        tOffsetUnit: e.tOffsetUnit,
        templateId: e.templateId,
      }));

      const result = await previewQueue(
        selectedClientIds.map(id => parseInt(id)), 
        eventConfigs,
        durationValue,
        durationUnit
      );
      
      // Sort previews by scheduled date
      const sortedPreviews = [...result.previews].sort((a, b) => 
        new Date(a.scheduledFor).getTime() - new Date(b.scheduledFor).getTime()
      );
      
      setPreviews(sortedPreviews);
      
      // Initialize all previews as ticked
      const initialTicked: Record<number, boolean> = {};
      sortedPreviews.forEach((_: any, index: number) => {
        initialTicked[index] = true;
      });
      setTickedPreviews(initialTicked);
    } catch (error) {
      alert(`Error: ${error instanceof Error ? error.message : String(error)}`);
    } finally {
      setIsLoading(false);
    }
  };

  const handleOpenPreview = async () => {
    if (selectedClientIds.length === 0) {
      alert('Please select at least one client');
      return;
    }

    if (events.length === 0) {
      alert('Please configure at least one event');
      return;
    }

    await fetchPreviews();
    setShowPreviewDialog(true);
  };

  const handleConfirmSend = async () => {
    const selectedPreviews = previews.filter((_, index) => tickedPreviews[index]);

    if (selectedPreviews.length === 0) {
      alert('Please select at least one preview to send');
      return;
    }

    setIsConfirming(true);
    try {
      let totalQueued = 0;

      // Group by client for efficiency
      const clientEvents: Record<number, any[]> = {};
      selectedPreviews.forEach(p => {
        if (!clientEvents[p.clientId]) clientEvents[p.clientId] = [];
        clientEvents[p.clientId].push({ ...p.eventConfig, eventDate: p.eventDate, scheduledFor: p.scheduledFor });
      });

      for (const [clientId, clientEventList] of Object.entries(clientEvents)) {
        const result = await enqueueMessages([parseInt(clientId)], clientEventList);
        totalQueued += result.queuedCount;
      }

      setSuccessMessage(`✓ Queued ${totalQueued} messages`);
      setShowPreviewDialog(false);
      setTimeout(() => setSuccessMessage(''), 3000);

      // Refresh status after enqueueing
      await fetchStatus();
    } catch (error) {
      alert(`Error: ${error instanceof Error ? error.message : String(error)}`);
    } finally {
      setIsConfirming(false);
    }
  };

  const fetchStatus = async () => {
    setIsLoadingStatus(true);
    try {
      const status = await getCommsStatus();
      setCommsStatus(status);
    } catch (error) {
      console.error('Failed to fetch comms status:', error);
    } finally {
      setIsLoadingStatus(false);
    }
  };

  const fetchLogs = async () => {
    try {
      const logs = await fetchCommsLogs(20);
      setCommsLogs(logs);
    } catch (error) {
      console.error('Failed to fetch comms logs:', error);
    }
  };

  const openQueueBrowser = async () => {
    setShowQueueBrowser(true);
    setIsLoadingQueue(true);
    try {
      const msgs = await fetchQueuedMessages({ status: queueStatusFilter, limit: 100 });
      setQueuedMessages(msgs);
    } catch (error) {
      console.error('Failed to fetch queue:', error);
    } finally {
      setIsLoadingQueue(false);
    }
  };

  const refreshQueueBrowser = async () => {
    setIsLoadingQueue(true);
    try {
      const msgs = await fetchQueuedMessages({ status: queueStatusFilter, limit: 100 });
      setQueuedMessages(msgs);
    } catch (error) {
      console.error('Failed to refresh queue:', error);
    } finally {
      setIsLoadingQueue(false);
    }
  };

  const handleCancelMessage = async (messageId: number) => {
    setCancellingIds(prev => new Set(prev).add(messageId));
    try {
      await cancelQueuedMessage(messageId);
      setQueuedMessages(msgs => msgs.filter(m => m.id !== messageId));
      await fetchStatus();
    } catch (error) {
      console.error('Failed to cancel message:', error);
    } finally {
      setCancellingIds(prev => {
        const next = new Set(prev);
        next.delete(messageId);
        return next;
      });
    }
  };

  const handleTestSend = async () => {
    if (!testRecipient.trim()) return;
    setIsSendingTest(true);
    setTestResult(null);
    try {
      const result = await sendTestMessage({
        channel: testChannel,
        recipient: testRecipient.trim(),
        subject: testChannel === 'email' ? testSubject : undefined,
        body: testBody,
        dry_run: testDryRun,
      });
      setTestResult({ success: result.success, message: `${testDryRun ? '[DRY RUN] ' : ''}${result.status} — Provider ID: ${result.provider_id}` });
    } catch (error) {
      setTestResult({ success: false, message: error instanceof Error ? error.message : String(error) });
    } finally {
      setIsSendingTest(false);
    }
  };

  const handleProcessQueue = async () => {
    setIsProcessingQueue(true);
    try {
      const result = await processQueue(false, 10);
      setSuccessMessage(`✓ Processed ${result.processed} messages (${result.sent} sent, ${result.failed} failed)`);
      setTimeout(() => setSuccessMessage(''), 5000);
      await fetchStatus();
      await fetchLogs();
    } catch (error) {
      alert(`Error: ${error instanceof Error ? error.message : String(error)}`);
    } finally {
      setIsProcessingQueue(false);
    }
  };

  // Fetch status and logs on mount
  useEffect(() => {
    fetchStatus();
    fetchLogs();
  }, []);

  const getDenominatorOptions = (operator: Operator) => {
    if (operator === 'retrograde' || operator === 'return') return null;
    if (operator === 'conjunction') return { planets: true, houses: false, signs: false };
    return { planets: true, houses: true, signs: true };
  };

  const inputClass =
    'px-3 py-2 rounded border border-vscode-border bg-vscode-input text-vscode-text focus:outline-none focus:ring-1 focus:ring-vscode-accent text-sm transition-all';

  return (
    <div className="h-full flex flex-col bg-vscode-bg font-sans">
      {/* Header */}
      <div className="p-4 border-b border-vscode-border flex justify-between items-center bg-vscode-panel">
        <div className="flex gap-2 items-center">
          <Button variant="outline" size="sm" onClick={() => setShowRoutines(true)}>
            <span className="font-medium">Routines</span>
          </Button>
        </div>
        <h2 className="text-xs font-medium uppercase tracking-wide text-vscode-text-muted">Event Configuration</h2>
        <div className="flex gap-2 items-center">
          <Button variant="ghost" size="icon" onClick={() => setShowLinkDialog(true)} title="Link selected queues">
            <Link2 />
          </Button>
          <Button variant="ghost" size="icon" onClick={openQueueBrowser} title="Browse message queue">
            <Inbox size={18} />
          </Button>
          <Button variant="ghost" size="icon" onClick={() => { setTestResult(null); setShowTestSend(true); }} title="Test communications">
            <FlaskConical size={18} />
          </Button>

          {successMessage && <span className="text-xs text-vscode-success font-medium">{successMessage}</span>}
          <Button
            onClick={handleOpenPreview}
            disabled={isLoading || selectedClientIds.length === 0}
            className="px-4 py-2 rounded text-xs font-medium uppercase tracking-wide bg-vscode-accent text-white hover:bg-vscode-accent-hover disabled:opacity-50 transition-all"
          >
            {isLoading ? 'Processing...' : 'Review and Send'}
          </Button>
        </div>
      </div>

      {/* Review & Send Preview Dialog */}
      <Dialog open={showPreviewDialog} onOpenChange={setShowPreviewDialog}>
        <DialogContent className="max-w-[66vw] w-[66vw] sm:max-w-none p-0 bg-vscode-panel border-vscode-border shadow-2xl overflow-hidden rounded mx-auto">
          <div className="p-6 border-b border-vscode-border flex items-center justify-between">
            <div>
              <DialogTitle className="text-2xl font-medium tracking-tight text-vscode-text uppercase">Message Preview Queue</DialogTitle>
              <DialogDescription className="text-sm text-vscode-text-muted">Review and verify astrological event triggers before enqueuing</DialogDescription>
            </div>
            <div className="flex items-center gap-4">
               <div className="text-right">
                  <div className="text-xs font-medium text-vscode-text-muted uppercase tracking-widest">Total Selection</div>
                  <div className="text-lg font-medium text-vscode-accent">{Object.values(tickedPreviews).filter(Boolean).length} / {previews.length}</div>
               </div>
               <DialogClose asChild>
                  <Button variant="ghost" size="icon" className="rounded-full">×</Button>
               </DialogClose>
            </div>
          </div>

          <div className="p-8 bg-vscode-bg min-h-[500px] flex items-center justify-center relative">
            {isLoading ? (
              <div className="text-vscode-text-muted font-medium uppercase tracking-widest animate-pulse">Calculating Projections...</div>
            ) : previews.length === 0 ? (
              <div className="text-vscode-text-muted font-medium uppercase tracking-widest">No events found in this range</div>
            ) : (
              <Carousel className="w-full max-w-4xl mx-auto">
                <CarouselContent>
                  {previews.map((preview, index) => (
                    <CarouselItem key={index}>
                      <div className="p-1">
                        <Card className="border-vscode-border shadow-2xl bg-vscode-sidebar overflow-hidden rounded">
                          <div className="bg-vscode-accent/10 p-4 border-b border-vscode-accent/20 flex justify-between items-center">
                            <div className="flex items-center gap-3">
                              <div className="bg-vscode-accent text-white p-2 rounded">
                                <AlertCircle size={18} />
                              </div>
                              <div>
                                <div className="text-[10px] font-medium uppercase tracking-widest text-vscode-accent">Natural Language Logic</div>
                                <div className="text-sm font-medium text-vscode-text">{preview.eventDescription}</div>
                              </div>
                            </div>
                            <div className="flex items-center gap-3 bg-vscode-panel p-2 rounded border border-vscode-border">
                              <span className="text-[10px] font-medium uppercase tracking-widest text-vscode-text-muted">Queue This</span>
                              <Checkbox
                                checked={tickedPreviews[index]}
                                onCheckedChange={(checked) => setTickedPreviews(prev => ({ ...prev, [index]: !!checked }))}
                                className="h-5 w-5 border-vscode-accent text-vscode-accent"
                              />
                            </div>
                          </div>
                          <CardContent className="p-8 space-y-6">
                            <div className="grid grid-cols-2 gap-8">
                              <div>
                                 <label className="text-[10px] font-medium uppercase tracking-[0.2em] text-vscode-text-muted block mb-2">Recipient</label>
                                 <div className="text-xl font-medium text-vscode-text">{preview.clientName}</div>
                              </div>
                              <div>
                                 <label className="text-[10px] font-medium uppercase tracking-[0.2em] text-vscode-text-muted block mb-2">Scheduled Delivery</label>
                                 <div className="text-xl font-medium text-vscode-accent">
                                    {new Date(preview.scheduledFor).toLocaleDateString('en-AU', { day: '2-digit', month: 'short', year: 'numeric' })}
                                 </div>
                              </div>
                            </div>

                            <div className="space-y-4 pt-4 border-t border-vscode-border">
                               <div>
                                  <label className="text-[10px] font-medium uppercase tracking-[0.2em] text-vscode-text-muted block mb-2">Email Subject</label>
                                  <div className="p-3 bg-vscode-input rounded border border-vscode-border text-sm font-medium text-vscode-text">
                                     {preview.subject}
                                  </div>
                               </div>
                               <div>
                                  <label className="text-[10px] font-medium uppercase tracking-[0.2em] text-vscode-text-muted block mb-2">Message Body</label>
                                  <div className="p-6 bg-vscode-input rounded border border-vscode-border text-sm leading-relaxed font-serif italic text-vscode-text min-h-[150px]">
                                     {preview.body}
                                  </div>
                               </div>
                            </div>
                          </CardContent>
                        </Card>
                      </div>
                    </CarouselItem>
                  ))}
                </CarouselContent>
                <CarouselPrevious className="-left-16 h-12 w-12" />
                <CarouselNext className="-right-16 h-12 w-12" />
              </Carousel>
            )}
          </div>

          <div className="p-6 border-t border-vscode-border bg-vscode-panel flex justify-between items-center">
            <div className="flex gap-6 items-center">
               <div className="flex items-center gap-3 bg-vscode-input px-4 py-2 rounded border border-vscode-border">
                  <Clock size={14} className="text-vscode-text-muted" />
                  <span className="text-[10px] font-medium uppercase tracking-widest text-vscode-text-muted">Scan Range</span>
                  <input
                    type="number"
                    value={durationValue}
                    onChange={e => setDurationValue(parseInt(e.target.value) || 1)}
                    className="w-12 bg-transparent border-none text-sm font-medium text-vscode-accent focus:outline-none"
                  />
                  <select
                    value={durationUnit}
                    onChange={e => setDurationUnit(e.target.value)}
                    className="bg-transparent border-none text-[10px] font-medium uppercase tracking-widest text-vscode-text-muted focus:outline-none cursor-pointer"
                  >
                    <option value="days">Days</option>
                    <option value="months">Months</option>
                    <option value="years">Years</option>
                  </select>
               </div>

               <Button
                 variant="outline"
                 size="sm"
                 onClick={fetchPreviews}
                 disabled={isLoading}
                 className="h-9 px-4 rounded border-vscode-accent/20 bg-vscode-accent/10 text-vscode-accent font-medium uppercase tracking-widest text-[10px] hover:bg-vscode-accent hover:text-white transition-all flex items-center gap-2"
               >
                 <Search size={14} />
                 Scan
               </Button>
            </div>
            <div className="flex gap-3">
              <Button variant="ghost" onClick={() => setShowPreviewDialog(false)} className="px-6 font-medium uppercase tracking-widest text-xs text-vscode-text-muted hover:text-vscode-text">Cancel</Button>
              <Button
                onClick={handleConfirmSend}
                disabled={isConfirming || Object.values(tickedPreviews).filter(Boolean).length === 0}
                className="bg-vscode-accent text-white hover:bg-vscode-accent-hover px-8 py-2 rounded font-medium uppercase tracking-[0.2em] text-xs transition-all flex items-center gap-2 disabled:opacity-50"
              >
                {isConfirming ? 'Deploying...' : <><Check size={16} /> Accept & Enqueue</>}
              </Button>
            </div>
          </div>
        </DialogContent>
      </Dialog>

      {/* Link Group Dialog */}
      <Dialog open={showLinkDialog} onOpenChange={setShowLinkDialog}>
        <DialogContent className="max-w-2xl bg-vscode-panel border-vscode-border shadow-2xl">
          <DialogTitle className="text-lg font-medium mb-2 text-vscode-text">Link Queues into Group</DialogTitle>
          <DialogDescription className="hidden">Describe the purpose of this group and title it.</DialogDescription>
          <div className="space-y-4">
            <div>
              <label className="block text-xs font-medium mb-1 uppercase text-vscode-text-muted">Group Title</label>
              <input value={linkTitle} onChange={e => setLinkTitle(e.target.value)} className="w-full border border-vscode-border rounded px-3 py-2 text-sm bg-vscode-input text-vscode-text placeholder:text-vscode-text-muted focus:outline-none focus:ring-1 focus:ring-vscode-accent" placeholder="e.g., Weekly Forecast Logic" />
            </div>
            <div>
              <label className="block text-xs font-medium mb-1 uppercase text-vscode-text-muted">Description</label>
              <textarea value={linkDescription} onChange={e => setLinkDescription(e.target.value)} className="w-full border border-vscode-border rounded px-3 py-2 text-sm bg-vscode-input text-vscode-text placeholder:text-vscode-text-muted focus:outline-none focus:ring-1 focus:ring-vscode-accent" placeholder="Describe the purpose of this group..." />
            </div>
          </div>
          <div className="flex justify-end gap-2 mt-6">
            <DialogClose asChild>
              <Button variant="ghost" onClick={() => {
                setLinkTitle(''); setLinkDescription(''); setSelectedEventIds([]);
              }} className="text-vscode-text-muted hover:text-vscode-text">Cancel</Button>
            </DialogClose>
            <Button
              variant="default"
              disabled={!linkTitle.trim() || selectedEventIds.length < 2}
              onClick={() => {
                // 1. Create the Event Group (Active Pipeline)
                setEventGroups(groups => [
                  ...groups,
                  { id: `group-${Date.now()}`, title: linkTitle, description: linkDescription, eventIds: [...selectedEventIds] }
                ]);

                // 2. Create the Saved Routine (Persistent Library)
                const selectedEvents = events.filter(e => selectedEventIds.includes(e.id));
                const newRoutine: Routine = {
                  id: `routine-${Date.now()}`,
                  title: linkTitle,
                  description: linkDescription,
                  rules: selectedEvents.map((ev, i) => ({
                    id: `rule-${Date.now()}-${i}`,
                    label: buildPreview(ev), // Save the natural language preview as the rule label
                    config: ev // Optionally save the full config if we want better restoration later
                  }))
                };
                setRoutineGroups(prev => [...prev, newRoutine]);

                // Reset UI
                setLinkTitle(''); setLinkDescription(''); setSelectedEventIds([]);
                setShowLinkDialog(false);
              }}
              className="bg-vscode-accent text-white hover:bg-vscode-accent-hover disabled:opacity-50"
            >
              Link Selected ({selectedEventIds.length})
            </Button>
          </div>
        </DialogContent>
      </Dialog>

      {/* Routines Dialog */}
      <Dialog open={showRoutines} onOpenChange={setShowRoutines}>
        <DialogContent className="max-w-[90vw] w-[1200px] h-[85vh] p-0 flex flex-col bg-vscode-bg border-vscode-border shadow-2xl overflow-hidden rounded-xl">
          <div className="p-6 border-b border-vscode-border flex items-center justify-between bg-vscode-sidebar">
            <div>
              <DialogTitle className="text-2xl font-bold tracking-tight text-vscode-text">Saved Routines</DialogTitle>
              <DialogDescription className="text-sm text-vscode-text-muted">Import pre-configured astrological rulesets</DialogDescription>
            </div>
            <DialogClose asChild>
              <Button variant="ghost" size="icon" className="rounded-full hover:bg-vscode-input text-vscode-text-muted">
                ×
              </Button>
            </DialogClose>
          </div>

          <div className="flex-1 overflow-auto p-8 bg-vscode-bg">
            <div className="border border-vscode-border rounded-xl overflow-hidden shadow-sm bg-vscode-sidebar">
              <Table>
                <TableHeader className="bg-vscode-panel">
                  <TableRow className="border-b border-vscode-border hover:bg-transparent">
                    <TableCell className="w-12 pl-6"></TableCell>
                    <TableCell className="w-12"></TableCell>
                    <TableCell className="font-semibold text-xs uppercase tracking-wider text-vscode-text-muted py-4">Routine Title</TableCell>
                    <TableCell className="font-semibold text-xs uppercase tracking-wider text-vscode-text-muted py-4">Description</TableCell>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {routineGroups.map(group => (
                    <React.Fragment key={group.id}>
                      <TableRow className="hover:bg-vscode-panel cursor-pointer border-b border-vscode-border group transition-colors" onClick={() => setExpandedRoutines(prev => ({ ...prev, [group.id]: !prev[group.id] }))}>
                        <TableCell onClick={e => e.stopPropagation()} className="py-4 pl-6">
                          <Checkbox
                            checked={!!selectedRoutines[group.id]}
                            onCheckedChange={checked => setSelectedRoutines(r => ({ ...r, [group.id]: !!checked }))}
                            className="h-5 w-5 border-vscode-border data-[state=checked]:bg-vscode-accent data-[state=checked]:border-vscode-accent"
                          />
                        </TableCell>
                        <TableCell className="py-4">
                          {expandedRoutines[group.id] ? <ChevronUp size={20} className="text-vscode-accent" /> : <ChevronDown size={20} className="text-vscode-text-muted group-hover:text-vscode-text transition-colors" />}
                        </TableCell>
                        <TableCell className="font-medium text-vscode-text py-4 text-base">{group.title}</TableCell>
                        <TableCell className="text-sm text-vscode-text-muted py-4">{group.description}</TableCell>
                      </TableRow>
                      {expandedRoutines[group.id] && (
                        <TableRow className="bg-vscode-bg">
                          <TableCell colSpan={4} className="p-0">
                            <div className="py-6 px-16 space-y-4 border-b border-vscode-border">
                              <h4 className="text-xs font-bold uppercase tracking-widest text-vscode-text-muted mb-2">Included Rules</h4>
                              <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                                {group.rules.map(rule => (
                                  <div key={rule.id} className="text-sm font-mono text-vscode-text bg-vscode-input p-3 rounded-lg border border-vscode-border shadow-sm">
                                    {rule.label}
                                  </div>
                                ))}
                              </div>
                            </div>
                          </TableCell>
                        </TableRow>
                      )}
                    </React.Fragment>
                  ))}
                </TableBody>
              </Table>
            </div>
          </div>

          <div className="p-6 border-t border-vscode-border bg-vscode-sidebar flex justify-end gap-3">
            <DialogClose asChild>
              <Button variant="ghost" onClick={() => { setSelectedRoutines({}); setExpandedRoutines({}); }} className="px-6 font-semibold text-vscode-text-muted hover:bg-vscode-input hover:text-vscode-text">Cancel</Button>
            </DialogClose>
            <Button
              variant="default"
              className="bg-vscode-accent text-white hover:bg-vscode-accent-hover px-8 py-2 rounded-md font-semibold shadow-md transition-all"
              onClick={() => {
                const selected = routineGroups.filter(g => selectedRoutines[g.id]);
                if (selected.length > 0) {
                  const newEvents: EventConfig[] = [];
                  const newGroups: { title: string; description: string; eventIds: number[] }[] = [];
                  let currentNextId = nextId;

                  selected.forEach(routine => {
                    const routineEventIds: number[] = [];
                    routine.rules.forEach(rule => {
                      const parts = rule.label.split(',').map(p => p.trim());
                      const planet = (planets.find(p => parts[0].includes(p.name))?.name || 'Jupiter') as Planet;
                      const operator = (operators.find(o => parts[1].toLowerCase().includes(o.name))?.name || 'transit') as Operator;
                      
                      const newEvent: EventConfig = {
                        id: currentNextId++,
                        planet,
                        operator,
                        denominatorCategory: null,
                        denominatorValue: null,
                        isNatal: false,
                        houseOffset: null,
                        tOffsetValue: -1,
                        tOffsetUnit: 'months',
                        templateId: 'custom',
                        customContent: rule.label,
                        expanded: false,
                      };
                      
                      if (operator === 'transit' || operator === 'conjunction') {
                        const targetPart = parts.find(p => planets.some(pl => p.includes(pl.name)) && p !== parts[0]);
                        if (targetPart) {
                          const targetPlanet = planets.find(pl => targetPart.includes(pl.name));
                          if (targetPlanet) {
                            newEvent.denominatorCategory = 'planet';
                            newEvent.denominatorValue = targetPlanet.name;
                          }
                        }
                        
                        const housePart = parts.find(p => p.toLowerCase().includes('from'));
                        if (housePart) {
                          const houseMatch = housePart.match(/(\d+)/);
                          if (houseMatch) {
                            newEvent.houseOffset = parseInt(houseMatch[1]);
                          }
                        }
                      }

                      const tPart = parts.find(p => p.startsWith('T-'));
                      if (tPart) {
                        const tMatch = tPart.match(/T-\s*(\d+)\s*(\w+)/);
                        if (tMatch) {
                          newEvent.tOffsetValue = -parseInt(tMatch[1]);
                          const unit = tMatch[2].toLowerCase();
                          newEvent.tOffsetUnit = unit.includes('year') ? 'years' : unit.includes('month') ? 'months' : 'days';
                        }
                      }
                      newEvents.push(newEvent);
                      routineEventIds.push(newEvent.id);
                    });

                    newGroups.push({
                      title: routine.title,
                      description: routine.description,
                      eventIds: routineEventIds
                    });
                  });

                  setEvents(prev => [...prev, ...newEvents]);
                  setNextId(currentNextId);
                  setEventGroups(prev => [
                    ...prev,
                    ...newGroups.map((g, i) => ({
                      id: `group-${Date.now()}-${i}`,
                      ...g
                    }))
                  ]);
                }
                setSelectedRoutines({});
                setExpandedRoutines({});
                setShowRoutines(false);
              }}
              disabled={Object.values(selectedRoutines).every(v => !v)}
            >
              Import Selected Routines
            </Button>
          </div>
        </DialogContent>
      </Dialog>

      {/* Queue Browser Dialog */}
      <Dialog open={showQueueBrowser} onOpenChange={setShowQueueBrowser}>
        <DialogContent className="max-w-[80vw] w-[900px] h-[80vh] p-0 flex flex-col bg-vscode-panel border-vscode-border shadow-2xl overflow-hidden rounded">
          <div className="p-5 border-b border-vscode-border flex items-center justify-between bg-vscode-sidebar">
            <div>
              <DialogTitle className="text-lg font-medium tracking-tight text-vscode-text uppercase">Message Queue</DialogTitle>
              <DialogDescription className="text-xs text-vscode-text-muted">All scheduled and queued communications</DialogDescription>
            </div>
            <div className="flex items-center gap-3">
              {/* Status filter */}
              <div className="flex rounded border border-vscode-border overflow-hidden text-[10px] font-bold uppercase tracking-wider">
                {['queued', 'sent', 'failed', 'cancelled'].map(status => (
                  <button
                    key={status}
                    onClick={async () => {
                      setQueueStatusFilter(status);
                      setIsLoadingQueue(true);
                      try {
                        const msgs = await fetchQueuedMessages({ status, limit: 100 });
                        setQueuedMessages(msgs);
                      } catch (e) {
                        console.error(e);
                      } finally {
                        setIsLoadingQueue(false);
                      }
                    }}
                    className={`px-3 py-1.5 transition-colors ${queueStatusFilter === status ? 'bg-vscode-accent text-white' : 'bg-vscode-input text-vscode-text-muted hover:text-vscode-text'}`}
                  >
                    {status}
                  </button>
                ))}
              </div>
              <Button variant="ghost" size="icon" onClick={refreshQueueBrowser} disabled={isLoadingQueue} className="h-8 w-8">
                <RefreshCw size={14} className={isLoadingQueue ? 'animate-spin' : ''} />
              </Button>
              <DialogClose asChild>
                <Button variant="ghost" size="icon" className="h-8 w-8">
                  <X size={16} />
                </Button>
              </DialogClose>
            </div>
          </div>

          <div className="flex-1 overflow-auto custom-scrollbar">
            {isLoadingQueue ? (
              <div className="flex items-center justify-center h-full text-vscode-text-muted text-xs uppercase tracking-widest animate-pulse">
                Loading queue...
              </div>
            ) : queuedMessages.length === 0 ? (
              <div className="flex flex-col items-center justify-center h-full gap-3 text-vscode-text-muted">
                <Inbox size={32} className="opacity-30" />
                <span className="text-xs uppercase tracking-widest">No {queueStatusFilter} messages</span>
              </div>
            ) : (
              <table className="w-full text-xs">
                <thead className="sticky top-0 bg-vscode-panel border-b border-vscode-border z-10">
                  <tr>
                    <th className="px-4 py-3 text-left text-[10px] font-bold uppercase tracking-wider text-vscode-text-muted">Client</th>
                    <th className="px-4 py-3 text-left text-[10px] font-bold uppercase tracking-wider text-vscode-text-muted">Subject</th>
                    <th className="px-4 py-3 text-left text-[10px] font-bold uppercase tracking-wider text-vscode-text-muted">Template</th>
                    <th className="px-4 py-3 text-left text-[10px] font-bold uppercase tracking-wider text-vscode-text-muted">Scheduled</th>
                    <th className="px-4 py-3 text-left text-[10px] font-bold uppercase tracking-wider text-vscode-text-muted">Status</th>
                    <th className="px-4 py-3 text-center text-[10px] font-bold uppercase tracking-wider text-vscode-text-muted">Action</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-vscode-border">
                  {queuedMessages.map(msg => (
                    <tr key={msg.id} className="hover:bg-vscode-panel transition-colors">
                      <td className="px-4 py-3 font-medium text-vscode-text">{msg.clientName}</td>
                      <td className="px-4 py-3 text-vscode-text-muted max-w-[220px] truncate" title={msg.subject}>{msg.subject}</td>
                      <td className="px-4 py-3">
                        <span className="px-2 py-0.5 rounded bg-vscode-accent/10 text-vscode-accent font-mono text-[10px]">{msg.template}</span>
                      </td>
                      <td className="px-4 py-3 text-vscode-text-muted font-mono text-[10px]">
                        {msg.scheduledFor
                          ? new Date(msg.scheduledFor).toLocaleDateString('en-AU', { day: '2-digit', month: 'short', year: 'numeric' })
                          : '—'}
                      </td>
                      <td className="px-4 py-3">
                        <span className={`px-2 py-0.5 rounded text-[10px] font-bold uppercase tracking-wider ${
                          msg.status === 'sent' ? 'bg-vscode-success/20 text-vscode-success'
                          : msg.status === 'failed' ? 'bg-vscode-error/20 text-vscode-error'
                          : msg.status === 'cancelled' ? 'bg-vscode-text-muted/20 text-vscode-text-muted'
                          : 'bg-vscode-accent/10 text-vscode-accent'
                        }`}>
                          {msg.status}
                        </span>
                      </td>
                      <td className="px-4 py-3 text-center">
                        {msg.status === 'queued' && (
                          <Button
                            variant="ghost"
                            size="icon"
                            className="h-7 w-7 hover:bg-vscode-error/10 hover:text-vscode-error transition-colors"
                            title="Cancel message"
                            disabled={cancellingIds.has(msg.id)}
                            onClick={() => handleCancelMessage(msg.id)}
                          >
                            {cancellingIds.has(msg.id) ? <RefreshCw size={12} className="animate-spin" /> : <Ban size={12} />}
                          </Button>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </div>

          <div className="p-4 border-t border-vscode-border bg-vscode-sidebar flex justify-between items-center">
            <span className="text-[10px] text-vscode-text-muted uppercase tracking-wider">{queuedMessages.length} message{queuedMessages.length !== 1 ? 's' : ''}</span>
            <DialogClose asChild>
              <Button variant="ghost" size="sm" className="text-vscode-text-muted hover:text-vscode-text text-xs">Close</Button>
            </DialogClose>
          </div>
        </DialogContent>
      </Dialog>

      {/* Test Send Dialog */}
      <Dialog open={showTestSend} onOpenChange={setShowTestSend}>
        <DialogContent className="max-w-lg w-full p-0 bg-vscode-panel border-vscode-border shadow-2xl overflow-hidden rounded">
          <div className="p-5 border-b border-vscode-border flex items-center justify-between bg-vscode-sidebar">
            <div>
              <DialogTitle className="text-lg font-medium tracking-tight text-vscode-text uppercase flex items-center gap-2">
                <FlaskConical size={18} className="text-vscode-accent" />
                Test Communications
              </DialogTitle>
              <DialogDescription className="text-xs text-vscode-text-muted">Send a test message to verify your pipeline</DialogDescription>
            </div>
            <DialogClose asChild>
              <Button variant="ghost" size="icon" className="h-8 w-8">
                <X size={16} />
              </Button>
            </DialogClose>
          </div>

          <div className="p-6 space-y-5">
            {/* Channel selector */}
            <div>
              <label className="block text-[10px] font-bold uppercase tracking-wider text-vscode-text-muted mb-2">Channel</label>
              <div className="flex rounded border border-vscode-border overflow-hidden text-xs font-bold uppercase tracking-wider">
                <button
                  onClick={() => setTestChannel('email')}
                  className={`flex-1 py-2 transition-colors ${testChannel === 'email' ? 'bg-vscode-accent text-white' : 'bg-vscode-input text-vscode-text-muted hover:text-vscode-text'}`}
                >
                  Email
                </button>
                <button
                  onClick={() => setTestChannel('sms')}
                  className={`flex-1 py-2 transition-colors ${testChannel === 'sms' ? 'bg-vscode-accent text-white' : 'bg-vscode-input text-vscode-text-muted hover:text-vscode-text'}`}
                >
                  SMS
                </button>
              </div>
            </div>

            {/* Recipient */}
            <div>
              <label className="block text-[10px] font-bold uppercase tracking-wider text-vscode-text-muted mb-2">
                {testChannel === 'email' ? 'Email Address' : 'Phone Number'}
              </label>
              <input
                type={testChannel === 'email' ? 'email' : 'tel'}
                value={testRecipient}
                onChange={e => setTestRecipient(e.target.value)}
                placeholder={testChannel === 'email' ? 'you@example.com' : '+61400000000'}
                className="w-full px-3 py-2 rounded border border-vscode-border bg-vscode-input text-vscode-text placeholder:text-vscode-text-disabled focus:outline-none focus:ring-1 focus:ring-vscode-accent text-sm"
              />
            </div>

            {/* Subject (email only) */}
            {testChannel === 'email' && (
              <div>
                <label className="block text-[10px] font-bold uppercase tracking-wider text-vscode-text-muted mb-2">Subject</label>
                <input
                  type="text"
                  value={testSubject}
                  onChange={e => setTestSubject(e.target.value)}
                  className="w-full px-3 py-2 rounded border border-vscode-border bg-vscode-input text-vscode-text placeholder:text-vscode-text-disabled focus:outline-none focus:ring-1 focus:ring-vscode-accent text-sm"
                />
              </div>
            )}

            {/* Body */}
            <div>
              <label className="block text-[10px] font-bold uppercase tracking-wider text-vscode-text-muted mb-2">Message Body</label>
              <textarea
                value={testBody}
                onChange={e => setTestBody(e.target.value)}
                rows={4}
                className="w-full px-3 py-2 rounded border border-vscode-border bg-vscode-input text-vscode-text placeholder:text-vscode-text-disabled focus:outline-none focus:ring-1 focus:ring-vscode-accent text-sm resize-none font-mono"
              />
            </div>

            {/* Dry Run toggle */}
            <div className="flex items-center justify-between p-3 bg-vscode-input rounded border border-vscode-border">
              <div>
                <div className="text-xs font-bold uppercase tracking-wider text-vscode-text">Dry Run</div>
                <div className="text-[10px] text-vscode-text-muted">Validate without actually sending</div>
              </div>
              <button
                onClick={() => setTestDryRun(v => !v)}
                className={`relative w-10 h-5 rounded-full transition-colors ${testDryRun ? 'bg-vscode-accent' : 'bg-vscode-border'}`}
              >
                <span className={`absolute top-0.5 w-4 h-4 rounded-full bg-vscode-text transition-all ${testDryRun ? 'left-5' : 'left-0.5'}`} />
              </button>
            </div>

            {/* Result */}
            {testResult && (
              <div className={`flex items-start gap-3 p-4 rounded border ${testResult.success ? 'bg-vscode-success/10 border-vscode-success/30' : 'bg-vscode-error/10 border-vscode-error/30'}`}>
                {testResult.success
                  ? <Check size={16} className="text-vscode-success mt-0.5 flex-shrink-0" />
                  : <AlertCircle size={16} className="text-vscode-error mt-0.5 flex-shrink-0" />}
                <span className={`text-xs font-mono break-all ${testResult.success ? 'text-vscode-success' : 'text-vscode-error'}`}>
                  {testResult.message}
                </span>
              </div>
            )}
          </div>

          <div className="p-5 border-t border-vscode-border bg-vscode-sidebar flex justify-end gap-3">
            <DialogClose asChild>
              <Button variant="ghost" size="sm" className="text-vscode-text-muted hover:text-vscode-text text-xs">Close</Button>
            </DialogClose>
            <Button
              onClick={handleTestSend}
              disabled={isSendingTest || !testRecipient.trim()}
              className="bg-vscode-accent text-white hover:bg-vscode-accent-hover px-6 text-xs font-bold uppercase tracking-wider flex items-center gap-2 disabled:opacity-50"
            >
              {isSendingTest ? (
                <><RefreshCw size={12} className="animate-spin" /> Sending...</>
              ) : (
                <><Send size={12} /> {testDryRun ? 'Dry Run' : 'Send Test'}</>
              )}
            </Button>
          </div>
        </DialogContent>
      </Dialog>

      {/* Events Table */}
      <div className="flex-1 overflow-auto p-6 space-y-4 custom-scrollbar bg-vscode-bg">
        {/* Queue Status Panel */}
        {commsStatus && (
          <div className="bg-vscode-sidebar border border-vscode-border rounded p-4 mb-4">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-6">
                {/* Provider Health */}
                <div className="flex items-center gap-4">
                  <div className="flex items-center gap-2">
                    <div className={`w-2 h-2 rounded-full ${commsStatus.providers.email.valid ? 'bg-vscode-success' : 'bg-vscode-error'}`} />
                    <span className="text-xs font-bold uppercase tracking-wider opacity-60">Email</span>
                    <span className="text-[10px] text-vscode-text-muted">({commsStatus.providers.email.provider})</span>
                  </div>
                  <div className="flex items-center gap-2">
                    <div className={`w-2 h-2 rounded-full ${commsStatus.providers.sms.valid ? 'bg-vscode-success' : 'bg-vscode-error'}`} />
                    <span className="text-xs font-bold uppercase tracking-wider opacity-60">SMS</span>
                    <span className="text-[10px] text-vscode-text-muted">({commsStatus.providers.sms.provider})</span>
                  </div>
                </div>

                {/* Queue Stats */}
                <div className="flex items-center gap-3">
                  <div className="flex items-center gap-1.5 bg-vscode-accent/10 px-2.5 py-1 rounded">
                    <span className="text-[10px] font-bold uppercase tracking-wider text-vscode-accent">Queued</span>
                    <span className="text-xs font-black text-vscode-accent">{commsStatus.queue.queued}</span>
                  </div>
                  <div className="flex items-center gap-1.5 bg-vscode-success/10 px-2.5 py-1 rounded">
                    <span className="text-[10px] font-bold uppercase tracking-wider text-vscode-success">Sent</span>
                    <span className="text-xs font-black text-vscode-success">{commsStatus.queue.sent}</span>
                  </div>
                  <div className="flex items-center gap-1.5 bg-vscode-error/10 px-2.5 py-1 rounded">
                    <span className="text-[10px] font-bold uppercase tracking-wider text-vscode-error">Failed</span>
                    <span className="text-xs font-black text-vscode-error">{commsStatus.queue.failed}</span>
                  </div>
                </div>
              </div>

              {/* Actions */}
              <div className="flex items-center gap-2">
                <Button
                  variant="ghost"
                  size="icon"
                  onClick={fetchStatus}
                  disabled={isLoadingStatus}
                  className="h-8 w-8"
                  title="Refresh status"
                >
                  <RefreshCw size={14} className={isLoadingStatus ? 'animate-spin' : ''} />
                </Button>
                <Button
                  variant="ghost"
                  size="icon"
                  onClick={() => setShowLogs(!showLogs)}
                  className="h-8 w-8"
                  title="Toggle logs"
                >
                  <Activity size={14} />
                </Button>
                <Button
                  variant="default"
                  size="sm"
                  onClick={handleProcessQueue}
                  disabled={isProcessingQueue || commsStatus.queue.queued === 0}
                  className="bg-vscode-accent text-white hover:bg-vscode-accent-hover px-4 py-1.5 text-xs font-bold uppercase tracking-wider"
                >
                  {isProcessingQueue ? (
                    <>
                      <RefreshCw size={12} className="mr-1.5 animate-spin" />
                      Processing...
                    </>
                  ) : (
                    <>
                      <Send size={12} className="mr-1.5" />
                      Process Queue
                    </>
                  )}
                </Button>
              </div>
            </div>
          </div>
        )}

        {/* Delivery Logs */}
        {showLogs && commsLogs.length > 0 && (
          <div className="bg-vscode-sidebar border border-vscode-border rounded overflow-hidden mb-4">
            <div className="p-3 bg-vscode-panel border-b border-vscode-border">
              <h3 className="text-xs font-medium uppercase tracking-wide text-vscode-text-muted">Recent Delivery Logs</h3>
            </div>
            <div className="overflow-x-auto">
              <table className="w-full text-xs">
                <thead className="bg-vscode-panel">
                  <tr>
                    <th className="px-3 py-2 text-left text-[10px] font-bold uppercase tracking-wider opacity-60">Time</th>
                    <th className="px-3 py-2 text-left text-[10px] font-bold uppercase tracking-wider opacity-60">Channel</th>
                    <th className="px-3 py-2 text-left text-[10px] font-bold uppercase tracking-wider opacity-60">Recipient</th>
                    <th className="px-3 py-2 text-left text-[10px] font-bold uppercase tracking-wider opacity-60">Status</th>
                    <th className="px-3 py-2 text-left text-[10px] font-bold uppercase tracking-wider opacity-60">Provider</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-vscode-border">
                  {commsLogs.map(log => (
                    <tr key={log.id} className="hover:bg-vscode-panel">
                      <td className="px-3 py-2 text-vscode-text-muted">
                        {new Date(log.created_at).toLocaleString('en-AU', {
                          month: 'short',
                          day: 'numeric',
                          hour: '2-digit',
                          minute: '2-digit'
                        })}
                      </td>
                      <td className="px-3 py-2">
                        <span className={`inline-flex items-center px-2 py-0.5 rounded text-[10px] font-bold uppercase tracking-wider ${
                          log.channel === 'email'
                            ? 'bg-vscode-link/20 text-vscode-link'
                            : 'bg-vscode-accent/20 text-vscode-accent'
                        }`}>
                          {log.channel}
                        </span>
                      </td>
                      <td className="px-3 py-2 font-mono text-vscode-text">{log.recipient}</td>
                      <td className="px-3 py-2">
                        <span className={`inline-flex items-center px-2 py-0.5 rounded text-[10px] font-bold uppercase tracking-wider ${
                          log.status === 'sent'
                            ? 'bg-vscode-success/20 text-vscode-success'
                            : log.status === 'failed'
                            ? 'bg-vscode-error/20 text-vscode-error'
                            : 'bg-vscode-accent/20 text-vscode-accent'
                        }`}>
                          {log.status}
                        </span>
                      </td>
                      <td className="px-3 py-2 text-vscode-text-muted font-mono text-[10px]">{log.provider_id}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        )}

        {/* Render event groups first */}
        {eventGroups.map(group => {
          const isCollapsed = collapsedActiveGroups[group.id];
          return (
            <Card key={group.id} className="mb-4 border-2 border-vscode-accent relative overflow-hidden group shadow-lg">
              <div className="absolute top-0 left-0 w-1 h-full bg-vscode-accent" />
              <CardHeader className="pb-2 pt-3 pl-4 pr-4 cursor-pointer hover:bg-vscode-panel transition-colors"
                onClick={() => setCollapsedActiveGroups(prev => ({ ...prev, [group.id]: !prev[group.id] }))}
              >
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-2">
                    {/* Collapsible Caret - Accent Highlighted */}
                    <div className="p-1 rounded bg-vscode-accent/10 text-vscode-accent transition-colors">
                      {isCollapsed ? <ChevronDown size={16} /> : <ChevronUp size={16} />}
                    </div>

                    {/* Ungroup button */}
                    <Button
                      variant="ghost"
                      size="icon"
                      className="h-7 w-7 text-vscode-text-muted hover:text-vscode-error hover:bg-vscode-error/10 transition-colors"
                      title="Ungroup these events"
                      onClick={(e) => {
                        e.stopPropagation();
                        setEventGroups(gs => gs.filter(g => g.id !== group.id));
                      }}
                    >
                      <Link2Off size={14} />
                    </Button>
                    <span className="font-black uppercase tracking-widest text-vscode-accent text-xs">{group.title}</span>
                    <span className="text-[10px] bg-vscode-accent/10 text-vscode-accent px-2 py-0.5 rounded-full font-bold">
                      {group.eventIds.length} QUEUES
                    </span>
                  </div>
                </div>
                {!isCollapsed && <CardDescription className="text-xs mt-1 ml-10">{group.description}</CardDescription>}
              </CardHeader>

              {!isCollapsed && (
                <div className="px-6 pb-4 pt-2 ml-10 animate-in slide-in-from-top-2 duration-200">
                  <div className="space-y-2 border-l-2 border-vscode-border pl-4 ml-1">
                    {group.eventIds.map(eid => {
                      const ev = events.find(e => e.id === eid);
                      return ev ? (
                        <div key={eid} className="group/item flex items-center gap-3 py-1 border-b border-vscode-border last:border-0">
                          <Checkbox
                            checked={selectedEventIds.includes(ev.id)}
                            onCheckedChange={checked => {
                              setSelectedEventIds(ids => checked ? [...ids, ev.id] : ids.filter(id => id !== ev.id));
                            }}
                            className="h-4 w-4 border-vscode-accent data-[state=checked]:bg-vscode-accent"
                          />
                          <span className="text-sm italic font-serif text-vscode-text-muted flex-1">{buildPreview(ev)}</span>
                          <Button
                            variant="ghost"
                            size="icon"
                            className="h-6 w-6 opacity-0 group-hover/item:opacity-100 transition-opacity"
                            onClick={() => removeEvent(eid)}
                          >
                            <Trash2 size={12} className="text-vscode-text-muted hover:text-vscode-error" />
                          </Button>
                        </div>
                      ) : null;
                    })}
                  </div>
                </div>
              )}
            </Card>
          );
        })}
        
        {/* Render ungrouped events */}
        {events.filter(ev => !eventGroups.some(g => g.eventIds.includes(ev.id))).map((event, index) => (
          <EventRow
            key={event.id}
            event={event}
            index={index}
            isSelected={selectedEventIds.includes(event.id)}
            onToggleSelection={(selected) => {
              setSelectedEventIds(ids => selected ? [...ids, event.id] : ids.filter(id => id !== event.id));
            }}
            onUpdate={(updates) => updateEvent(event.id, updates)}
            onRemove={() => removeEvent(event.id)}
            denominatorOptions={getDenominatorOptions(event.operator)}
            inputClass={inputClass}
          />
        ))}

        {/* Add Event Button */}
        <button
          onClick={addEvent}
          className="w-full p-6 border-2 border-dashed border-vscode-border rounded-2xl opacity-40 hover:opacity-100 hover:border-vscode-accent hover:bg-vscode-accent/5 transition-all flex flex-col items-center justify-center gap-2 group"
        >
          <div className="p-2 rounded-full bg-vscode-input group-hover:bg-vscode-accent group-hover:text-white transition-colors">
            <Plus size={20} />
          </div>
          <span className="text-xs font-black uppercase tracking-[0.2em]">Add Manual Configuration</span>
        </button>
      </div>
    </div>
  );
}

interface EventRowProps {
  event: EventConfig;
  index: number;
  isSelected: boolean;
  onToggleSelection: (selected: boolean) => void;
  onUpdate: (updates: Partial<EventConfig>) => void;
  onRemove: () => void;
  denominatorOptions: { planets: boolean; houses: boolean; signs: boolean } | null;
  inputClass: string;
}

function EventRow({
  event,
  index,
  isSelected,
  onToggleSelection,
  onUpdate,
  onRemove,
  denominatorOptions,
  inputClass,
}: EventRowProps) {
  return (
    <div className="border border-vscode-border rounded overflow-hidden bg-vscode-sidebar relative group">
      <div className="overflow-x-auto">
        <div className="p-4 bg-vscode-panel flex items-center gap-3 min-w-max">
          {/* Checkbox for linking in main table */}
          <Checkbox
            checked={isSelected}
            onCheckedChange={(checked) => onToggleSelection(!!checked)}
            className="h-4 w-4 border-vscode-accent data-[state=checked]:bg-vscode-accent mr-1"
          />

          <div className="w-8 text-center flex-shrink-0 text-xs font-bold opacity-40">{index + 1}</div>
          <span className="text-vscode-accent font-bold mr-1" style={{ fontSize: '1.5em', verticalAlign: 'middle', lineHeight: 1 }}>
            {planets.find(p => p.name === event.planet)?.symbol}
          </span>
          <select value={event.planet} onChange={e => onUpdate({ planet: e.target.value as Planet })} className={inputClass}>
            {planets.map(p => (
              <option key={p.name} value={p.name}>{p.name}</option>
            ))}
          </select>
          <span className="text-vscode-accent font-bold mr-1" style={{ fontSize: event.operator === 'conjunction' || event.operator === 'return' ? '1.7em' : '1.5em', verticalAlign: 'middle', lineHeight: 1 }}>
            {operatorSymbols[event.operator]}
          </span>
          <select value={event.operator} onChange={e => {
            const op = e.target.value as Operator;
            onUpdate({
              operator: op,
              denominatorCategory: op === 'retrograde' || op === 'return' ? null : event.denominatorCategory,
              houseOffset: op === 'retrograde' || op === 'return' ? null : event.houseOffset ?? 1,
            });
          }} className={inputClass}>
            {operators.map(op => (
              <option key={op.name} value={op.name}>{op.label.replace(/\s*\([^)]*\)/, '')}</option>
            ))}
          </select>
          {denominatorOptions && (
            <div className="flex items-center gap-2">
              {event.operator === 'transit' && event.denominatorCategory === 'planet' && (
                <select value={String(event.houseOffset ?? 1)} onChange={e => onUpdate({ houseOffset: parseInt(e.target.value) })} className={inputClass}>
                  {houses.map(h => (
                    <option key={h} value={String(h)}>{`${h}${h === 1 ? 'st' : h === 2 ? 'nd' : h === 3 ? 'rd' : 'th'} from`}</option>
                  ))}
                </select>
              )}
              {event.denominatorCategory === 'planet' && event.denominatorValue && (
                <span className="text-vscode-accent font-bold mr-1" style={{ fontSize: '1.5em', verticalAlign: 'middle', lineHeight: 1 }}>
                  {planets.find(p => p.name === event.denominatorValue)?.symbol}
                </span>
              )}
              <select
                value={event.denominatorCategory && event.denominatorValue ? `${event.denominatorCategory}:${event.denominatorValue}` : ''}
                onChange={e => {
                  const val = e.target.value;
                  if (!val) return onUpdate({ denominatorCategory: null, denominatorValue: null, isNatal: false, houseOffset: null });
                  const [cat, v] = val.split(':');
                  const catTyped = cat as DenominatorCategory;
                  onUpdate({ denominatorCategory: catTyped, denominatorValue: v, isNatal: false, houseOffset: catTyped === 'planet' ? 1 : null });
                }}
                className={inputClass}
              >
                <option value="">Select...</option>
                {denominatorOptions.planets && (
                  <optgroup label="Planets">
                    {planets.map(p => (
                      <option key={`planet:${p.name}`} value={`planet:${p.name}`}>{'＋ ' + p.name}</option>
                    ))}
                  </optgroup>
                )}
                {denominatorOptions.signs && (
                  <optgroup label="Signs">
                    {zodiacSigns.map(s => (
                      <option key={`sign:${s}`} value={`sign:${s}`}>{s}</option>
                    ))}
                  </optgroup>
                )}
                {denominatorOptions.houses && (
                  <optgroup label="Houses">
                    {houses.map(h => (
                      <option key={`house:${h}`} value={`house:${h}`}>{`${h}${h === 1 ? 'st' : h === 2 ? 'nd' : h === 3 ? 'rd' : 'th'}`}</option>
                    ))}
                  </optgroup>
                )}
              </select>
            </div>
          )}
          <div className="flex items-center gap-2">
            <span className="text-xs opacity-60">T-</span>
            <input type="text" inputMode="numeric" pattern="[0-9]*" value={String(Math.abs(event.tOffsetValue))} onChange={e => {
              const val = e.target.value.replace(/[^0-9]/g, '');
              onUpdate({ tOffsetValue: -(parseInt(val) || 0) });
            }} placeholder="0" className={inputClass} style={{ width: '2.5em', minWidth: '2.5em', textAlign: 'center' }} />
            <select value={event.tOffsetUnit} onChange={e => onUpdate({ tOffsetUnit: e.target.value as TimeUnit })} className={inputClass}>
              {[{ value: 'days', label: 'Days' }, { value: 'months', label: 'Months' }, { value: 'years', label: 'Years' }].map(unit => (
                <option key={unit.value} value={unit.value}>{unit.label}</option>
              ))}
            </select>
            <select value={event.templateId} onChange={e => onUpdate({ templateId: e.target.value as Template })} className={inputClass}>
              {templates.map(t => (
                <option key={t.id} value={t.id}>{t.name}</option>
              ))}
            </select>
            <button onClick={() => onUpdate({ expanded: !event.expanded })} className="p-1 hover:bg-vscode-active rounded transition-colors">
              {event.expanded ? <ChevronUp size={18} className="text-vscode-text" /> : <ChevronDown size={18} className="text-vscode-text" />}
            </button>
            <button onClick={onRemove} className="p-1 hover:bg-vscode-error/20 rounded transition-colors opacity-0 group-hover:opacity-100 transition-opacity">
              <Trash2 size={16} className="text-vscode-error" />
            </button>
          </div>
        </div>
      </div>
      <div className="px-4 pb-2">
        <div className="text-sm font-serif italic text-vscode-link" style={{ fontWeight: 600 }}>
          {buildPreview(event)}
        </div>
      </div>
      {event.expanded && (
        <div className="p-4 bg-vscode-bg border-t border-vscode-border">
          {event.templateId === 'custom' ? (
            <textarea value={event.customContent} onChange={(e) => onUpdate({ customContent: e.target.value })} placeholder="Write a custom message..." className="w-full h-32 px-3 py-2 rounded border border-vscode-border bg-vscode-input text-vscode-text focus:ring-1 focus:ring-vscode-accent font-mono text-xs resize-none" />
          ) : (
            <div className="text-xs text-vscode-text-muted bg-vscode-panel p-3 rounded">
              <strong>Template:</strong> {event.templateId}<br />
              <em>(Preview will be shown when event is queued)</em>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
