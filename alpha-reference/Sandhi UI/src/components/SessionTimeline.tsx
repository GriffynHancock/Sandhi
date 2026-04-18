import React from 'react';

export interface Session {
  date: string;
  notes: string;
}

interface SessionTimelineProps {
  sessions: Session[];
}

export function SessionTimeline({ sessions }: SessionTimelineProps) {
  return (
    <div className="space-y-8">
      {sessions.map((session, index) => (
        <div key={index} className="flex gap-6">
          {/* Timeline column */}
          <div className="flex flex-col items-center">
            <div className="w-20 h-20 rounded-full bg-vscode-accent text-white text-xs flex items-center justify-center flex-shrink-0">
              <span className="text-center px-2">
                {session.date}
              </span>
            </div>
            {index < sessions.length - 1 && (
              <div className="w-0.5 h-full min-h-[80px] bg-vscode-border my-2" />
            )}
          </div>

          {/* Notes column */}
          <div className="flex-1 pt-4">
            <p className="text-vscode-text-muted leading-relaxed">
              {session.notes}
            </p>
          </div>
        </div>
      ))}
    </div>
  );
}
