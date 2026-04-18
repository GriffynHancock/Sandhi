import React from 'react';

export type ZodiacSign = 'aries' | 'taurus' | 'gemini' | 'cancer' | 'leo' | 'virgo' | 
  'libra' | 'scorpio' | 'sagittarius' | 'capricorn' | 'aquarius' | 'pisces';

interface AstroSignIconProps {
  sign: ZodiacSign;
  size?: number;
}

const zodiacSymbols: Record<ZodiacSign, string> = {
  aries: '♈',
  taurus: '♉',
  gemini: '♊',
  cancer: '♋',
  leo: '♌',
  virgo: '♍',
  libra: '♎',
  scorpio: '♏',
  sagittarius: '♐',
  capricorn: '♑',
  aquarius: '♒',
  pisces: '♓'
};

export function AstroSignIcon({ sign, size = 24 }: AstroSignIconProps) {
  return (
    <div 
      className="flex items-center justify-center rounded-full bg-zinc-100 dark:bg-zinc-800"
      style={{ width: size, height: size }}
      title={sign.charAt(0).toUpperCase() + sign.slice(1)}
    >
      <span style={{ fontSize: size * 0.6 }}>
        {zodiacSymbols[sign]}
      </span>
    </div>
  );
}
