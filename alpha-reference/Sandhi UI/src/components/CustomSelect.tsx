import React, { useState, useRef, useEffect } from 'react';
import { createPortal } from 'react-dom';
import { ChevronRight } from 'lucide-react';

interface Option {
  value: string;
  label: string;
  symbol?: string;
}

interface Props {
  options: Option[];
  value: string;
  onChange: (value: string) => void;
  placeholder?: string;
  minimalist?: boolean;
  className?: string;
  title?: string;
}

export function CustomSelect({
  options,
  value,
  onChange,
  placeholder = 'Select...',
  minimalist = false,
  className = '',
  title,
}: Props) {
  const [open, setOpen] = useState(false);
  const ref = useRef<HTMLDivElement>(null);
  const buttonRef = useRef<HTMLButtonElement>(null);
  const [dropdownStyles, setDropdownStyles] = useState<Record<string, string>>({});
    const [buttonWidth, setButtonWidth] = useState<number | null>(null);

  useEffect(() => {
    // Intentionally left blank: we compute precise pixel positions in the main compute effect below
  }, [open]);

  const currentLabel = (() => {
    const opt = options.find(o => o.value === value);
    if (!opt) return value || placeholder;
    return opt.symbol ? `${opt.symbol} ${opt.label}` : opt.label;
  })();

  // Close dropdown when clicking outside
  useEffect(() => {
    const handleClickOutside = (e: MouseEvent) => {
      if (ref.current && !ref.current.contains(e.target as Node)) {
        setOpen(false);
      }
    };

    if (open) {
      document.addEventListener('mousedown', handleClickOutside);
      return () => document.removeEventListener('mousedown', handleClickOutside);
    }
  }, [open]);

  useEffect(() => {
    const compute = () => {
      if (buttonRef.current) {
        const rect = buttonRef.current.getBoundingClientRect();
        setButtonWidth(rect.width);
        const spaceBelow = window.innerHeight - rect.bottom;
        const left = `${rect.left}px`;
        const estimatedH = 320;

        // If we have enough space below, place dropdown below the button.
        if (spaceBelow >= estimatedH) {
          const top = `${rect.bottom + 4}px`;
          setDropdownStyles({ left, top });
        } else {
          // Otherwise place above the button and try to keep at least 8px from top
          const topPx = Math.max(8, rect.top - estimatedH - 4);
          setDropdownStyles({ left, top: `${topPx}px` });
        }
      }
    };

    if (open) compute();
    window.addEventListener('resize', compute);
    return () => window.removeEventListener('resize', compute);
  }, [open]);

  return (
    <div ref={ref} className={`relative inline-block text-left ${className}`}>
      <button
        ref={buttonRef}
        onClick={() => setOpen(!open)}
        title={title}
        className="px-3 py-2 text-left rounded border border-vscode-border bg-vscode-input text-vscode-text hover:bg-vscode-panel inline-flex items-center justify-between text-sm transition-colors"
        style={{ minWidth: 0 }}
      >
        <span className="truncate">{currentLabel}</span>
        <ChevronRight size={14} className={`flex-shrink-0 transition-transform ${open ? 'rotate-90' : ''}`} />
      </button>

      {open && createPortal(
        <div
          className="fixed max-h-64 overflow-auto rounded bg-vscode-panel border border-vscode-border shadow-2xl p-1"
          style={{
            left: dropdownStyles.left,
            top: dropdownStyles.top,
            minWidth: buttonWidth ? `${buttonWidth}px` : 'max-content',
            zIndex: 99999,
          }}
        >
          {options.map((o) => (
            <div
              key={o.value}
              onClick={() => {
                onChange(o.value);
                setOpen(false);
              }}
              className="flex items-center gap-2 p-2 hover:bg-vscode-active rounded cursor-pointer text-sm text-vscode-text"
            >
              {o.symbol && <span className="w-5 text-center flex-shrink-0">{o.symbol}</span>}
              <span className="flex-1">{o.label}</span>
            </div>
          ))}
        </div>,
        document.body
      )}
    </div>
  );
}
