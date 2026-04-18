export type Planet = 'Sun' | 'Moon' | 'Mercury' | 'Venus' | 'Mars' | 'Jupiter' | 'Saturn' | 'Rahu' | 'Ketu' | 'Uranus' | 'Neptune' | 'Pluto';
export type Operator = 'transit' | 'conjunction' | 'retrograde' | 'return';
export type DenominatorCategory = 'planet' | 'house' | 'sign';
export type TimeUnit = 'days' | 'months' | 'years';
export type ZodiacSign = 'Aries' | 'Taurus' | 'Gemini' | 'Cancer' | 'Leo' | 'Virgo' | 'Libra' | 'Scorpio' | 'Sagittarius' | 'Capricorn' | 'Aquarius' | 'Pisces';
export type Template = 'saturn-return-1' | 'good-omen-1' | 'bad-omen-1' | 'marriage-1' | 'business-1' | 'transformation-1' | 'blocked-energy-1' | 'sade-sati-1' | 'custom';

export interface EventConfig {
  id: number;
  planet: Planet;
  operator: Operator;
  denominatorCategory: DenominatorCategory | null;
  denominatorValue: string | null;
  isNatal: boolean;
  houseOffset: number | null;
  tOffsetValue: number;
  tOffsetUnit: TimeUnit;
  templateId: Template;
  customContent: string;
  expanded: boolean;
}

export interface EventGroup {
  id: string;
  title: string;
  description: string;
  eventIds: number[];
}

export interface RoutineRule {
  id: string;
  label: string; // The natural language-ish description
  // Real config would go here too if we want to import it properly
  config?: Partial<EventConfig>;
}

export interface Routine {
  id: string;
  title: string;
  description: string;
  rules: RoutineRule[];
}
