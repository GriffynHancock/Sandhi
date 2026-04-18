import React, { useState, useRef, useEffect } from 'react';
import { createPortal } from 'react-dom';
import { ChevronRight } from 'lucide-react';

type Option = {
  value: string;
  label: string;
  symbol?: string;
};

type Group = {
  key: string;
  label: string;
  options: Option[];
};

interface Props {
  groups: Group[];
  value: string;
  onChange: (value: string) => void;
  onToggleNatal?: (value: string) => void; // optional callback for natal toggle
  placeholder?: string;
  className?: string;
}

export function GroupedDropdown({ groups, value, onChange, onToggleNatal, placeholder = 'Select...', className = '' }: Props) {
  const [open, setOpen] = useState(false);
  const [expanded, setExpanded] = useState<Record<string, boolean>>(() => {
    const init: Record<string, boolean> = {};
    groups.forEach(g => init[g.key] = false); // Start collapsed
    return init;
  });
  const ref = useRef<HTMLDivElement>(null);
  const buttonRef = useRef<HTMLButtonElement>(null);
  const [buttonWidth, setButtonWidth] = useState<number | null>(null);
  const [dropdownStyles, setDropdownStyles] = useState<Record<string, string>>({});

  useEffect(() => {
    const compute = () => {
      const el = buttonRef.current || ref.current;
      if (el) {
        const rect = el.getBoundingClientRect();
        setButtonWidth(rect.width);
        const spaceBelow = window.innerHeight - rect.bottom;
        const left = `${rect.left}px`;
        const estimatedH = 360;

        // If there's ample space below, show dropdown below the button
        if (spaceBelow >= estimatedH) {
          setDropdownStyles({ left, top: `${rect.bottom + 4}px` });
        } else {
          // Otherwise place above, keeping a small margin from the top
          const topPx = Math.max(8, rect.top - estimatedH - 4);
          setDropdownStyles({ left, top: `${topPx}px` });
        }
      }
    };
    if (open) compute();
    window.addEventListener('resize', compute);
    return () => window.removeEventListener('resize', compute);
  }, [open]);

  const currentLabel = (() => {
    if (!value) return placeholder;
    const [cat, val] = value.split(':');
    const g = groups.find(g => g.key === cat);
    const o = g?.options.find(o => o.value === val);
    return o ? (o.symbol ? `${o.symbol} ${o.label}` : o.label) : placeholder;
  })();

  return (
    <div ref={ref} className={`relative inline-block text-left ${className}`}>
      <button
        ref={buttonRef}
        onClick={() => setOpen(!open)}
        className="px-3 py-2 text-left rounded border border-vscode-border bg-vscode-input text-vscode-text hover:bg-vscode-panel inline-flex items-center justify-between transition-colors"
        style={{ minWidth: 0 }}
      >
        <span className="truncate text-sm">{currentLabel}</span>
        <ChevronRight size={14} className={`flex-shrink-0 transition-transform ${open ? 'rotate-90' : ''}`} />
      </button>

      {open && createPortal(
        <div
          className={`fixed max-h-80 overflow-auto rounded bg-vscode-panel border border-vscode-border shadow-2xl p-2`}
          style={{ ...dropdownStyles, minWidth: buttonWidth ? `${buttonWidth}px` : undefined, zIndex: 99999 }}
        >
          {groups.map((g) => (
            <div key={g.key} className="mb-2">
              <div
                className="cursor-pointer text-xs font-medium uppercase tracking-wide text-vscode-text-muted px-2 py-2 hover:text-vscode-text flex items-center justify-between"
                onClick={() => setExpanded(s => ({ ...s, [g.key]: !s[g.key] }))}
              >
                <span>{g.label}</span>
                <span className="text-lg">＋</span>
              </div>
              {expanded[g.key] !== false && (
                <div className="px-2">
                  {g.options.map((o) => (
                    <div
                      key={o.value}
                      onClick={() => { onChange(`${g.key}:${o.value}`); setOpen(false); }}
                      className="flex items-center justify-between gap-2 p-2 mb-1 hover:bg-vscode-active rounded cursor-pointer"
                    >
                      <div className="flex items-center gap-2 flex-1">
                        {o.symbol && <span className="w-5 text-center text-sm flex-shrink-0">{o.symbol}</span>}
                        <span className="text-sm truncate flex-1 text-vscode-text">{o.label}</span>
                      </div>
                      {g.key === 'planet' && onToggleNatal && (
                        <button
                          onClick={(ev) => { ev.stopPropagation(); onToggleNatal(`${g.key}:${o.value}`); }}
                          className="text-xl select-none px-2 hover:opacity-80 flex-shrink-0"
                          title="Toggle natal"
                        >
                          ＋
                        </button>
                      )}
                    </div>
                  ))}
                </div>
              )}
            </div>
          ))}
        </div>,
        document.body
      )}
    </div>
  );
}
