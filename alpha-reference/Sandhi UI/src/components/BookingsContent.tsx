import React, { useState, useEffect } from 'react';
import { ChevronLeft, ChevronRight, Settings, RefreshCw, X } from 'lucide-react';
import { fetchAppointments, getSystemTime } from '../lib/api';
import { MonthData, Appointment } from '../types/client';

interface BookingsContentProps {
  onSelectClient: (clientId: string) => void;
  refreshKey: number;
  onRefresh: () => void;
}

const MONTH_NAMES = [
  'January', 'February', 'March', 'April', 'May', 'June',
  'July', 'August', 'September', 'October', 'November', 'December'
];

function getDaysInMonth(month: number, year: number): number {
  return new Date(year, month, 0).getDate();
}

// Returns 0=Mon … 6=Sun for the first day of the month
function getFirstDayOfWeek(month: number, year: number): number {
  const jsDay = new Date(year, month - 1, 1).getDay(); // 0=Sun
  return jsDay === 0 ? 6 : jsDay - 1; // convert to Mon-based
}

export function BookingsContent({ onSelectClient, refreshKey, onRefresh }: BookingsContentProps) {
  const now = new Date();
  const [currentMonth, setCurrentMonth] = useState(now.getMonth() + 1); // 1-based
  const [currentYear, setCurrentYear] = useState(now.getFullYear());
  const [monthData, setMonthData] = useState<MonthData>({});
  const [showSettings, setShowSettings] = useState(false);
  const [isRefreshing, setIsRefreshing] = useState(false);
  const [todayDay, setTodayDay] = useState<number | null>(null);
  const [todayMonth, setTodayMonth] = useState<number>(now.getMonth() + 1);
  const [todayYear, setTodayYear] = useState<number>(now.getFullYear());
  const [colors, setColors] = useState({
    orange: 'var(--color-brand-orange)',
    blue: 'var(--color-brand-blue)',
    green: 'var(--color-brand-green)',
    purple: 'var(--color-brand-purple)',
    gray: 'var(--color-vscode-text-muted)',
  });

  useEffect(() => {
    const loadSystemTime = async () => {
      try {
        const systemTime = await getSystemTime();
        setTodayDay(systemTime.day);
        setTodayMonth(systemTime.month);
        setTodayYear(systemTime.year);
        // Navigate to actual current month on load
        setCurrentMonth(systemTime.month);
        setCurrentYear(systemTime.year);
      } catch (err) {
        console.error("Failed to fetch system time", err);
        setTodayDay(now.getDate());
      }
    };
    loadSystemTime();
  }, []);

  useEffect(() => {
    const loadAppointments = async () => {
      try {
        const data = await fetchAppointments(currentMonth, currentYear);
        setMonthData(data);
      } catch (err) {
        console.error("Failed to fetch appointments", err);
      }
    };
    loadAppointments();
  }, [currentMonth, currentYear, refreshKey]);

  const goToPrevMonth = () => {
    if (currentMonth === 1) {
      setCurrentMonth(12);
      setCurrentYear(y => y - 1);
    } else {
      setCurrentMonth(m => m - 1);
    }
  };

  const goToNextMonth = () => {
    if (currentMonth === 12) {
      setCurrentMonth(1);
      setCurrentYear(y => y + 1);
    } else {
      setCurrentMonth(m => m + 1);
    }
  };

  const goToToday = () => {
    setCurrentMonth(todayMonth);
    setCurrentYear(todayYear);
  };

  const handleRefresh = () => {
    setIsRefreshing(true);
    onRefresh();
    setTimeout(() => setIsRefreshing(false), 800);
  };

  const isCurrentMonth = currentMonth === todayMonth && currentYear === todayYear;
  const daysInMonth = getDaysInMonth(currentMonth, currentYear);
  const firstDayOfWeek = getFirstDayOfWeek(currentMonth, currentYear);

  const renderCalendarDays = () => {
    const weekDays = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'];
    const cells = [];

    // Empty cells before first day
    for (let i = 0; i < firstDayOfWeek; i++) {
      cells.push(
        <div key={`empty-${i}`} className="aspect-auto bg-vscode-sidebar border border-vscode-border opacity-20 rounded min-h-[120px]" />
      );
    }

    for (let day = 1; day <= daysInMonth; day++) {
      const appointments = monthData[day] || [];
      const isToday = isCurrentMonth && todayDay !== null && day === todayDay;
      const isWeekend = ((firstDayOfWeek + day - 1) % 7) >= 5; // Sat=5, Sun=6

      cells.push(
        <div
          key={day}
          className={`border border-vscode-border rounded p-2 min-h-[120px] transition-all ${
            isToday ? 'ring-1 ring-vscode-accent bg-vscode-active/20' : isWeekend ? 'bg-vscode-bg' : 'bg-vscode-panel'
          }`}
        >
          <div className={`text-sm font-medium mb-2 ${isToday ? 'text-vscode-accent font-bold' : 'text-vscode-text-muted'}`}>
            {day}
            {isToday && <span className="ml-1 text-[9px] uppercase tracking-widest text-vscode-accent opacity-70">Today</span>}
          </div>
          <div className="space-y-1">
            {appointments.map((apt, idx) => (
              <button
                key={idx}
                onClick={() => onSelectClient(apt.clientId)}
                className="w-full text-left text-[10px] sm:text-xs hover:bg-vscode-active rounded px-1.5 py-1 transition-colors"
              >
                <span style={{ color: colors[apt.color as keyof typeof colors] || colors.gray }}>● </span>
                <span className="font-medium text-vscode-text">{apt.clientName}</span>
                <span className="opacity-50 ml-1 text-vscode-text-muted">· {apt.time}</span>
              </button>
            ))}
          </div>
        </div>
      );
    }

    return (
      <div className="flex flex-col h-full">
        <div className="grid grid-cols-7 gap-2 mb-4">
          {weekDays.map(day => (
            <div key={day} className="text-center font-medium text-[10px] uppercase tracking-wide text-vscode-text-muted py-2">
              {day}
            </div>
          ))}
        </div>
        <div className="grid grid-cols-7 gap-2 auto-rows-fr">
          {cells}
        </div>
      </div>
    );
  };

  return (
    <div className={`h-full flex flex-col bg-vscode-bg transition-opacity duration-300 ${isRefreshing ? 'opacity-50' : 'opacity-100'}`}>
      <div className="p-6 bg-vscode-panel border-b border-vscode-border flex items-center justify-between">
        <button
          onClick={goToPrevMonth}
          className="p-2 hover:bg-vscode-input rounded transition-all text-vscode-text-muted hover:text-vscode-text"
        >
          <ChevronLeft size={20} />
        </button>

        <div className="text-center flex items-center gap-4">
          <div className="text-2xl font-medium tracking-tight text-vscode-text">
            {MONTH_NAMES[currentMonth - 1]}{' '}
            <span className="font-light opacity-50 tracking-tighter">{currentYear}</span>
          </div>
          {!isCurrentMonth && (
            <button
              onClick={goToToday}
              className="text-[10px] font-medium uppercase tracking-widest text-vscode-accent border border-vscode-accent/30 px-2 py-1 rounded hover:bg-vscode-accent hover:text-white transition-all"
            >
              Today
            </button>
          )}
        </div>

        <div className="flex items-center gap-2">
          <button
            onClick={handleRefresh}
            className="p-2 hover:bg-vscode-input rounded transition-colors text-vscode-text-muted hover:text-vscode-text"
          >
            <RefreshCw size={20} className={isRefreshing ? 'animate-spin' : ''} />
          </button>
          <button
            onClick={() => setShowSettings(true)}
            className="p-2 hover:bg-vscode-input rounded transition-colors text-vscode-text-muted hover:text-vscode-text"
          >
            <Settings size={20} />
          </button>
          <button
            onClick={goToNextMonth}
            className="p-2 hover:bg-vscode-input rounded transition-all text-vscode-text-muted hover:text-vscode-text"
          >
            <ChevronRight size={20} />
          </button>
        </div>
      </div>

      <div className="flex-1 overflow-y-auto p-6 custom-scrollbar">{renderCalendarDays()}</div>

      {showSettings && (
        <div className="fixed inset-0 bg-black/80 backdrop-blur-sm flex items-center justify-center z-50 p-8">
          <div className="bg-vscode-panel rounded shadow-2xl max-w-md w-full overflow-hidden border border-vscode-border">
            <div className="p-4 border-b border-vscode-border flex justify-between items-center bg-vscode-sidebar">
              <h2 className="text-lg font-medium tracking-tight text-vscode-text">Settings</h2>
              <button onClick={() => setShowSettings(false)} className="p-2 hover:bg-vscode-input rounded transition-colors">
                <X size={20} className="text-vscode-text" />
              </button>
            </div>
            <div className="p-6 space-y-6">
              <div>
                <h3 className="text-xs font-medium uppercase tracking-wide text-vscode-text-muted mb-4">Appointment Colors</h3>
                <div className="space-y-3">
                  {Object.entries(colors).filter(([k]) => k !== 'gray').map(([cat, color]) => (
                    <div key={cat} className="flex items-center justify-between">
                      <span className="capitalize font-medium text-vscode-text">{cat}</span>
                      <input
                        type="color"
                        value={color.startsWith('var') ? '#007acc' : color}
                        onChange={(e) => setColors({ ...colors, [cat]: e.target.value })}
                        className="w-12 h-8 rounded cursor-pointer border-0"
                      />
                    </div>
                  ))}
                </div>
              </div>
              <div className="pt-4 border-t border-vscode-border space-y-3">
                <button className="w-full px-4 py-2.5 rounded border border-vscode-border hover:bg-vscode-input font-medium text-sm transition-all text-vscode-text">
                  Connect Calendly
                </button>
                <button className="w-full px-4 py-2.5 rounded border border-vscode-border hover:bg-vscode-input font-medium text-sm transition-all text-vscode-text">
                  Connect MailChimp
                </button>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
