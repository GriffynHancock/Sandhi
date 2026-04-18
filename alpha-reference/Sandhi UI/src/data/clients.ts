import { Client } from '../types/client';

export const clientsData: Client[] = [
  {
    id: '1',
    name: 'Griffyn Hancock',
    photo: 'https://images.unsplash.com/photo-1655249493799-9cee4fe983bb?crop=entropy&cs=tinysrgb&fit=max&fm=jpg&ixid=M3w3Nzg4Nzd8MHwxfHNlYXJjaHwxfHxwcm9mZXNzaW9uYWwlMjBoZWFkc2hvdCUyMHBlcnNvbnxlbnwxfHx8fDE3Njg3ODUwMDV8MA&ixlib=rb-4.1.0&q=80&w=1080&utm_source=figma&utm_medium=referral',
    natalSign: 'gemini',
    solarSign: 'scorpio',
    lunarSign: 'gemini',
    category: 'hot',
    birthDate: '15/11/2000',
    birthPlace: 'Canberra ACT',
    currentLocation: 'Melbourne VIC',
    summary: 'Deep, transformative individual with strong emotional intelligence. Currently navigating major life transitions and seeking guidance on relationship dynamics and career direction.',
    upcomingBookings: [
      {
        date: '12/02/2026',
        time: '2:00pm',
        daysAway: 3,
        location: 'Melbourne CBD Office',
        paid: true,
        notes: 'Saturn return follow-up session'
      },
      {
        date: '15/05/2026',
        time: '10:30am',
        daysAway: 95,
        location: 'Online (Zoom)',
        paid: false,
        notes: 'Career direction consultation'
      },
      {
        date: '20/08/2026',
        time: '3:00pm',
        daysAway: 192,
        location: 'Melbourne CBD Office',
        paid: true,
        notes: 'Annual chart review'
      }
    ],
    sessions: [
      {
        date: '10 NOV 25',
        notes: 'Discussed the impact of Saturn return on marriage and long-term commitments. Client is experiencing increased responsibility and maturity in partnership. Saturn is bringing lessons about commitment, boundaries, and the structures needed for a lasting relationship. We explored how this transit is asking them to take marriage more seriously and address any foundational issues.'
      },
      {
        date: '5 MAR 26',
        notes: 'Mercury transit through the 10th house is creating opportunities for business communication and professional networking. Client should focus on clear contracts and documentation during this period. Discussed strategies for leveraging communication skills in their entrepreneurial ventures and the importance of staying adaptable during Mercury retrograde periods.'
      },
      {
        date: '10 NOV 26',
        notes: 'Explored the Ketu-Venus conjunction in the natal chart and its impact on relationships. This placement suggests past-life connections and a tendency to detach from material pleasures in love. We discussed how this creates a pattern of spiritual seeking in relationships and the need to balance detachment with genuine emotional connection. Client gained insight into recurring relationship patterns.'
      }
    ]
  },
  {
    id: '2',
    name: 'Sarah Chen',
    photo: 'https://images.unsplash.com/photo-1573497019940-1c28c88b4f3e?crop=entropy&cs=tinysrgb&fit=max&fm=jpg&ixid=M3w3Nzg4Nzd8MHwxfHNlYXJjaHwxfHxidXNpbmVzcyUyMHdvbWFuJTIwcG9ydHJhaXR8ZW58MXx8fHwxNzY4ODAxOTkyfDA&ixlib=rb-4.1.0&q=80&w=1080&utm_source=figma&utm_medium=referral',
    natalSign: 'libra',
    solarSign: 'virgo',
    lunarSign: 'capricorn',
    category: 'warm',
    birthDate: '3/9/1988',
    birthPlace: 'Sydney NSW',
    currentLocation: 'Sydney NSW',
    summary: 'Analytical and detail-oriented professional seeking clarity on career advancement and work-life balance.',
    sessions: [
      {
        date: '15 JAN 26',
        notes: 'Initial consultation focused on career trajectory and Jupiter transit through the 6th house. Discussed opportunities for growth in daily work routines and health consciousness.'
      }
    ]
  },
  {
    id: '3',
    name: 'Marcus Williams',
    photo: 'https://images.unsplash.com/flagged/photo-1596479042555-9265a7fa7983?crop=entropy&cs=tinysrgb&fit=max&fm=jpg&ixid=M3w3Nzg4Nzd8MHwxfHNlYXJjaHwxfHx5b3VuZyUyMG1hbiUyMHBvcnRyYWl0fGVufDF8fHx8MTc2ODgxMDIwOXww&ixlib=rb-4.1.0&q=80&w=1080&utm_source=figma&utm_medium=referral',
    natalSign: 'leo',
    solarSign: 'leo',
    lunarSign: 'aries',
    category: 'cold',
    birthDate: '28/7/1995',
    birthPlace: 'Brisbane QLD',
    currentLocation: 'Gold Coast QLD',
    summary: 'Creative entrepreneur with bold vision. Seeking guidance on timing for new ventures.',
    sessions: []
  },
  {
    id: '4',
    name: 'Emma Rodriguez',
    photo: 'https://images.unsplash.com/photo-1573497019940-1c28c88b4f3e?crop=entropy&cs=tinysrgb&fit=max&fm=jpg&ixid=M3w3Nzg4Nzd8MHwxfHNlYXJjaHwxfHxidXNpbmVzcyUyMHdvbWFuJTIwcG9ydHJhaXR8ZW58MXx8fHwxNzY4ODAxOTkyfDA&ixlib=rb-4.1.0&q=80&w=1080&utm_source=figma&utm_medium=referral',
    natalSign: 'aquarius',
    solarSign: 'pisces',
    lunarSign: 'cancer',
    category: 'Came to Workshop',
    birthDate: '12/3/1992',
    birthPlace: 'Adelaide SA',
    currentLocation: 'Perth WA',
    summary: 'Intuitive healer navigating spiritual awakening and sensitive to collective energies.',
    sessions: []
  },
  {
    id: '5',
    name: 'David Patel',
    photo: 'https://images.unsplash.com/flagged/photo-1596479042555-9265a7fa7983?crop=entropy&cs=tinysrgb&fit=max&fm=jpg&ixid=M3w3Nzg4Nzd8MHwxfHNlYXJjaHwxfHx5b3VuZyUyMG1hbiUyMHBvcnRyYWl0fGVufDF8fHx8MTc2ODgxMDIwOXww&ixlib=rb-4.1.0&q=80&w=1080&utm_source=figma&utm_medium=referral',
    natalSign: 'taurus',
    solarSign: 'taurus',
    lunarSign: 'virgo',
    category: 'warm',
    birthDate: '19/5/1990',
    birthPlace: 'Melbourne VIC',
    currentLocation: 'Melbourne VIC',
    summary: 'Grounded and practical individual focused on building financial security.',
    sessions: []
  },
  {
    id: '6',
    name: 'Jade Morrison',
    photo: 'https://images.unsplash.com/photo-1655249493799-9cee4fe983bb?crop=entropy&cs=tinysrgb&fit=max&fm=jpg&ixid=M3w3Nzg4Nzd8MHwxfHNlYXJjaHwxfHxwcm9mZXNzaW9uYWwlMjBoZWFkc2hvdCUyMHBlcnNvbnxlbnwxfHx8fDE3Njg3ODUwMDV8MA&ixlib=rb-4.1.0&q=80&w=1080&utm_source=figma&utm_medium=referral',
    natalSign: 'cancer',
    solarSign: 'gemini',
    lunarSign: 'aquarius',
    category: 'hot',
    birthDate: '7/6/1998',
    birthPlace: 'Hobart TAS',
    currentLocation: 'Sydney NSW',
    summary: 'Multi-talented communicator exploring various creative pursuits.',
    sessions: []
  },
  // Cold leads (70%)
  {
    id: '7',
    name: 'Isabella Thompson',
    photo: 'https://images.unsplash.com/photo-1573497019940-1c28c88b4f3e?crop=entropy&cs=tinysrgb&fit=max&fm=jpg&ixid=M3w3Nzg4Nzd8MHwxfHNlYXJjaHwxfHxidXNpbmVzcyUyMHdvbWFuJTIwcG9ydHJhaXR8ZW58MXx8fHwxNzY4ODAxOTkyfDA&ixlib=rb-4.1.0&q=80&w=1080&utm_source=figma&utm_medium=referral',
    natalSign: 'pisces',
    solarSign: 'aries',
    lunarSign: 'gemini',
    category: 'cold',
    birthDate: '21/3/1994',
    birthPlace: 'Perth WA',
    currentLocation: 'Perth WA',
    summary: 'Initial inquiry about birth chart reading. No sessions booked yet.',
    sessions: []
  },
  {
    id: '8',
    name: 'Oliver Zhang',
    photo: 'https://images.unsplash.com/flagged/photo-1596479042555-9265a7fa7983?crop=entropy&cs=tinysrgb&fit=max&fm=jpg&ixid=M3w3Nzg4Nzd8MHwxfHNlYXJjaHwxfHx5b3VuZyUyMG1hbiUyMHBvcnRyYWl0fGVufDF8fHx8MTc2ODgxMDIwOXww&ixlib=rb-4.1.0&q=80&w=1080&utm_source=figma&utm_medium=referral',
    natalSign: 'capricorn',
    solarSign: 'capricorn',
    lunarSign: 'taurus',
    category: 'cold',
    birthDate: '14/1/1991',
    birthPlace: 'Sydney NSW',
    currentLocation: 'Sydney NSW',
    summary: 'Downloaded free birth chart report from website.',
    sessions: []
  },
  {
    id: '9',
    name: 'Sophia Martinez',
    photo: 'https://images.unsplash.com/photo-1573497019940-1c28c88b4f3e?crop=entropy&cs=tinysrgb&fit=max&fm=jpg&ixid=M3w3Nzg4Nzd8MHwxfHNlYXJjaHwxfHxidXNpbmVzcyUyMHdvbWFuJTIwcG9ydHJhaXR8ZW58MXx8fHwxNzY4ODAxOTkyfDA&ixlib=rb-4.1.0&q=80&w=1080&utm_source=figma&utm_medium=referral',
    natalSign: 'libra',
    solarSign: 'libra',
    lunarSign: 'leo',
    category: 'cold',
    birthDate: '30/9/1996',
    birthPlace: 'Melbourne VIC',
    currentLocation: 'Melbourne VIC',
    summary: 'Subscribed to newsletter. Curious about astrology basics.',
    sessions: []
  },
  {
    id: '10',
    name: 'Liam Foster',
    photo: 'https://images.unsplash.com/flagged/photo-1596479042555-9265a7fa7983?crop=entropy&cs=tinysrgb&fit=max&fm=jpg&ixid=M3w3Nzg4Nzd8MHwxfHNlYXJjaHwxfHx5b3VuZyUyMG1hbiUyMHBvcnRyYWl0fGVufDF8fHx8MTc2ODgxMDIwOXww&ixlib=rb-4.1.0&q=80&w=1080&utm_source=figma&utm_medium=referral',
    natalSign: 'sagittarius',
    solarSign: 'sagittarius',
    lunarSign: 'sagittarius',
    category: 'cold',
    birthDate: '8/12/1993',
    birthPlace: 'Brisbane QLD',
    currentLocation: 'Brisbane QLD',
    summary: 'Met at local event. Expressed interest but not committed.',
    sessions: []
  },
  {
    id: '11',
    name: 'Ava Nguyen',
    photo: 'https://images.unsplash.com/photo-1573497019940-1c28c88b4f3e?crop=entropy&cs=tinysrgb&fit=max&fm=jpg&ixid=M3w3Nzg4Nzd8MHwxfHNlYXJjaHwxfHxidXNpbmVzcyUyMHdvbWFuJTIwcG9ydHJhaXR8ZW58MXx8fHwxNzY4ODAxOTkyfDA&ixlib=rb-4.1.0&q=80&w=1080&utm_source=figma&utm_medium=referral',
    natalSign: 'cancer',
    solarSign: 'cancer',
    lunarSign: 'scorpio',
    category: 'cold',
    birthDate: '25/6/1997',
    birthPlace: 'Adelaide SA',
    currentLocation: 'Adelaide SA',
    summary: 'Follow on social media. Likes posts occasionally.',
    sessions: []
  },
  {
    id: '12',
    name: 'Noah Jackson',
    photo: 'https://images.unsplash.com/flagged/photo-1596479042555-9265a7fa7983?crop=entropy&cs=tinysrgb&fit=max&fm=jpg&ixid=M3w3Nzg4Nzd8MHwxfHNlYXJjaHwxfHx5b3VuZyUyMG1hbiUyMHBvcnRyYWl0fGVufDF8fHx8MTc2ODgxMDIwOXww&ixlib=rb-4.1.0&q=80&w=1080&utm_source=figma&utm_medium=referral',
    natalSign: 'aquarius',
    solarSign: 'aquarius',
    lunarSign: 'libra',
    category: 'cold',
    birthDate: '3/2/1989',
    birthPlace: 'Hobart TAS',
    currentLocation: 'Hobart TAS',
    summary: 'Friend referral. Hasn\'t made contact yet.',
    sessions: []
  },
  {
    id: '13',
    name: 'Mia Anderson',
    photo: 'https://images.unsplash.com/photo-1573497019940-1c28c88b4f3e?crop=entropy&cs=tinysrgb&fit=max&fm=jpg&ixid=M3w3Nzg4Nzd8MHwxfHNlYXJjaHwxfHxidXNpbmVzcyUyMHdvbWFuJTIwcG9ydHJhaXR8ZW58MXx8fHwxNzY4ODAxOTkyfDA&ixlib=rb-4.1.0&q=80&w=1080&utm_source=figma&utm_medium=referral',
    natalSign: 'taurus',
    solarSign: 'taurus',
    lunarSign: 'cancer',
    category: 'cold',
    birthDate: '10/5/1995',
    birthPlace: 'Gold Coast QLD',
    currentLocation: 'Gold Coast QLD',
    summary: 'Website visitor. Browsed services page.',
    sessions: []
  },
  {
    id: '14',
    name: 'Ethan Cooper',
    photo: 'https://images.unsplash.com/flagged/photo-1596479042555-9265a7fa7983?crop=entropy&cs=tinysrgb&fit=max&fm=jpg&ixid=M3w3Nzg4Nzd8MHwxfHNlYXJjaHwxfHx5b3VuZyUyMG1hbiUyMHBvcnRyYWl0fGVufDF8fHx8MTc2ODgxMDIwOXww&ixlib=rb-4.1.0&q=80&w=1080&utm_source=figma&utm_medium=referral',
    natalSign: 'gemini',
    solarSign: 'gemini',
    lunarSign: 'virgo',
    category: 'cold',
    birthDate: '5/6/1992',
    birthPlace: 'Darwin NT',
    currentLocation: 'Darwin NT',
    summary: 'Attended free webinar. Hasn\'t engaged since.',
    sessions: []
  },
  {
    id: '15',
    name: 'Charlotte Lee',
    photo: 'https://images.unsplash.com/photo-1655249493799-9cee4fe983bb?crop=entropy&cs=tinysrgb&fit=max&fm=jpg&ixid=M3w3Nzg4Nzd8MHwxfHNlYXJjaHwxfHxwcm9mZXNzaW9uYWwlMjBoZWFkc2hvdCUyMHBlcnNvbnxlbnwxfHx8fDE3Njg3ODUwMDV8MA&ixlib=rb-4.1.0&q=80&w=1080&utm_source=figma&utm_medium=referral',
    natalSign: 'virgo',
    solarSign: 'virgo',
    lunarSign: 'aquarius',
    category: 'cold',
    birthDate: '18/9/1990',
    birthPlace: 'Canberra ACT',
    currentLocation: 'Canberra ACT',
    summary: 'Asked basic questions via email. Not responded to follow-up.',
    sessions: []
  },
  {
    id: '16',
    name: 'James Wilson',
    photo: 'https://images.unsplash.com/flagged/photo-1596479042555-9265a7fa7983?crop=entropy&cs=tinysrgb&fit=max&fm=jpg&ixid=M3w3Nzg4Nzd8MHwxfHNlYXJjaHwxfHx5b3VuZyUyMG1hbiUyMHBvcnRyYWl0fGVufDF8fHx8MTc2ODgxMDIwOXww&ixlib=rb-4.1.0&q=80&w=1080&utm_source=figma&utm_medium=referral',
    natalSign: 'scorpio',
    solarSign: 'scorpio',
    lunarSign: 'capricorn',
    category: 'cold',
    birthDate: '2/11/1988',
    birthPlace: 'Townsville QLD',
    currentLocation: 'Townsville QLD',
    summary: 'Inquired about pricing. No booking made.',
    sessions: []
  },
  {
    id: '17',
    name: 'Amelia Brown',
    photo: 'https://images.unsplash.com/photo-1573497019940-1c28c88b4f3e?crop=entropy&cs=tinysrgb&fit=max&fm=jpg&ixid=M3w3Nzg4Nzd8MHwxfHNlYXJjaHwxfHxidXNpbmVzcyUyMHdvbWFuJTIwcG9ydHJhaXR8ZW58MXx8fHwxNzY4ODAxOTkyfDA&ixlib=rb-4.1.0&q=80&w=1080&utm_source=figma&utm_medium=referral',
    natalSign: 'leo',
    solarSign: 'leo',
    lunarSign: 'pisces',
    category: 'cold',
    birthDate: '12/8/1994',
    birthPlace: 'Newcastle NSW',
    currentLocation: 'Newcastle NSW',
    summary: 'Added to mailing list from pop-up form.',
    sessions: []
  },
  {
    id: '18',
    name: 'Lucas White',
    photo: 'https://images.unsplash.com/flagged/photo-1596479042555-9265a7fa7983?crop=entropy&cs=tinysrgb&fit=max&fm=jpg&ixid=M3w3Nzg4Nzd8MHwxfHNlYXJjaHwxfHx5b3VuZyUyMG1hbiUyMHBvcnRyYWl0fGVufDF8fHx8MTc2ODgxMDIwOXww&ixlib=rb-4.1.0&q=80&w=1080&utm_source=figma&utm_medium=referral',
    natalSign: 'pisces',
    solarSign: 'pisces',
    lunarSign: 'taurus',
    category: 'cold',
    birthDate: '28/2/1991',
    birthPlace: 'Wollongong NSW',
    currentLocation: 'Wollongong NSW',
    summary: 'Social media connection. Minimal engagement.',
    sessions: []
  },
  {
    id: '19',
    name: 'Harper Taylor',
    photo: 'https://images.unsplash.com/photo-1655249493799-9cee4fe983bb?crop=entropy&cs=tinysrgb&fit=max&fm=jpg&ixid=M3w3Nzg4Nzd8MHwxfHNlYXJjaHwxfHxwcm9mZXNzaW9uYWwlMjBoZWFkc2hvdCUyMHBlcnNvbnxlbnwxfHx8fDE3Njg3ODUwMDV8MA&ixlib=rb-4.1.0&q=80&w=1080&utm_source=figma&utm_medium=referral',
    natalSign: 'aries',
    solarSign: 'aries',
    lunarSign: 'sagittarius',
    category: 'cold',
    birthDate: '17/4/1996',
    birthPlace: 'Geelong VIC',
    currentLocation: 'Geelong VIC',
    summary: 'Found through Google search. Visited once.',
    sessions: []
  },
  {
    id: '20',
    name: 'Benjamin Harris',
    photo: 'https://images.unsplash.com/flagged/photo-1596479042555-9265a7fa7983?crop=entropy&cs=tinysrgb&fit=max&fm=jpg&ixid=M3w3Nzg4Nzd8MHwxfHNlYXJjaHwxfHx5b3VuZyUyMG1hbiUyMHBvcnRyYWl0fGVufDF8fHx8MTc2ODgxMDIwOXww&ixlib=rb-4.1.0&q=80&w=1080&utm_source=figma&utm_medium=referral',
    natalSign: 'libra',
    solarSign: 'libra',
    lunarSign: 'gemini',
    category: 'cold',
    birthDate: '22/10/1993',
    birthPlace: 'Cairns QLD',
    currentLocation: 'Cairns QLD',
    summary: 'Sent inquiry form. Awaiting response.',
    sessions: []
  },
  {
    id: '21',
    name: 'Emily Roberts',
    photo: 'https://images.unsplash.com/photo-1573497019940-1c28c88b4f3e?crop=entropy&cs=tinysrgb&fit=max&fm=jpg&ixid=M3w3Nzg4Nzd8MHwxfHNlYXJjaHwxfHxidXNpbmVzcyUyMHdvbWFuJTIwcG9ydHJhaXR8ZW58MXx8fHwxNzY4ODAxOTkyfDA&ixlib=rb-4.1.0&q=80&w=1080&utm_source=figma&utm_medium=referral',
    natalSign: 'capricorn',
    solarSign: 'capricorn',
    lunarSign: 'virgo',
    category: 'cold',
    birthDate: '11/1/1987',
    birthPlace: 'Ballarat VIC',
    currentLocation: 'Ballarat VIC',
    summary: 'Viewed Instagram stories. No direct contact.',
    sessions: []
  },
  {
    id: '22',
    name: 'Alexander Kim',
    photo: 'https://images.unsplash.com/flagged/photo-1596479042555-9265a7fa7983?crop=entropy&cs=tinysrgb&fit=max&fm=jpg&ixid=M3w3Nzg4Nzd8MHwxfHNlYXJjaHwxfHx5b3VuZyUyMG1hbiUyMHBvcnRyYWl0fGVufDF8fHx8MTc2ODgxMDIwOXww&ixlib=rb-4.1.0&q=80&w=1080&utm_source=figma&utm_medium=referral',
    natalSign: 'sagittarius',
    solarSign: 'sagittarius',
    lunarSign: 'aries',
    category: 'cold',
    birthDate: '4/12/1989',
    birthPlace: 'Toowoomba QLD',
    currentLocation: 'Toowoomba QLD',
    summary: 'Downloaded free guide. Not engaged further.',
    sessions: []
  },
  {
    id: '23',
    name: 'Grace Mitchell',
    photo: 'https://images.unsplash.com/photo-1655249493799-9cee4fe983bb?crop=entropy&cs=tinysrgb&fit=max&fm=jpg&ixid=M3w3Nzg4Nzd8MHwxfHNlYXJjaHwxfHxwcm9mZXNzaW9uYWwlMjBoZWFkc2hvdCUyMHBlcnNvbnxlbnwxfHx8fDE3Njg3ODUwMDV8MA&ixlib=rb-4.1.0&q=80&w=1080&utm_source=figma&utm_medium=referral',
    natalSign: 'cancer',
    solarSign: 'cancer',
    lunarSign: 'pisces',
    category: 'cold',
    birthDate: '19/7/1998',
    birthPlace: 'Launceston TAS',
    currentLocation: 'Launceston TAS',
    summary: 'Newsletter subscriber. Low open rate.',
    sessions: []
  },
  {
    id: '24',
    name: 'Daniel Scott',
    photo: 'https://images.unsplash.com/flagged/photo-1596479042555-9265a7fa7983?crop=entropy&cs=tinysrgb&fit=max&fm=jpg&ixid=M3w3Nzg4Nzd8MHwxfHNlYXJjaHwxfHx5b3VuZyUyMG1hbiUyMHBvcnRyYWl0fGVufDF8fHx8MTc2ODgxMDIwOXww&ixlib=rb-4.1.0&q=80&w=1080&utm_source=figma&utm_medium=referral',
    natalSign: 'aquarius',
    solarSign: 'aquarius',
    lunarSign: 'scorpio',
    category: 'cold',
    birthDate: '27/1/1992',
    birthPlace: 'Albury NSW',
    currentLocation: 'Albury NSW',
    summary: 'Met at networking event. Took business card.',
    sessions: []
  },
  // Warm leads (15%)
  {
    id: '25',
    name: 'Victoria Wong',
    photo: 'https://images.unsplash.com/photo-1573497019940-1c28c88b4f3e?crop=entropy&cs=tinysrgb&fit=max&fm=jpg&ixid=M3w3Nzg4Nzd8MHwxfHNlYXJjaHwxfHxidXNpbmVzcyUyMHdvbWFuJTIwcG9ydHJhaXR8ZW58MXx8fHwxNzY4ODAxOTkyfDA&ixlib=rb-4.1.0&q=80&w=1080&utm_source=figma&utm_medium=referral',
    natalSign: 'taurus',
    solarSign: 'taurus',
    lunarSign: 'libra',
    category: 'warm',
    birthDate: '8/5/1991',
    birthPlace: 'Sydney NSW',
    currentLocation: 'Sydney NSW',
    summary: 'Had initial consultation. Considering ongoing sessions.',
    sessions: [
      {
        date: '18 DEC 25',
        notes: 'Initial birth chart reading. Strong interest in understanding Venus placements and relationship patterns.'
      }
    ]
  },
  {
    id: '26',
    name: 'Ryan Murphy',
    photo: 'https://images.unsplash.com/flagged/photo-1596479042555-9265a7fa7983?crop=entropy&cs=tinysrgb&fit=max&fm=jpg&ixid=M3w3Nzg4Nzd8MHwxfHNlYXJjaHwxfHx5b3VuZyUyMG1hbiUyMHBvcnRyYWl0fGVufDF8fHx8MTc2ODgxMDIwOXww&ixlib=rb-4.1.0&q=80&w=1080&utm_source=figma&utm_medium=referral',
    natalSign: 'gemini',
    solarSign: 'gemini',
    lunarSign: 'leo',
    category: 'warm',
    birthDate: '13/6/1994',
    birthPlace: 'Melbourne VIC',
    currentLocation: 'Melbourne VIC',
    summary: 'Regular email engagement. Booked second session.',
    sessions: [
      {
        date: '2 JAN 26',
        notes: 'Career consultation focused on Mercury retrograde timing and professional communication strategies.'
      }
    ]
  },
  {
    id: '27',
    name: 'Rachel Green',
    photo: 'https://images.unsplash.com/photo-1655249493799-9cee4fe983bb?crop=entropy&cs=tinysrgb&fit=max&fm=jpg&ixid=M3w3Nzg4Nzd8MHwxfHNlYXJjaHwxfHxwcm9mZXNzaW9uYWwlMjBoZWFkc2hvdCUyMHBlcnNvbnxlbnwxfHx8fDE3Njg3ODUwMDV8MA&ixlib=rb-4.1.0&q=80&w=1080&utm_source=figma&utm_medium=referral',
    natalSign: 'scorpio',
    solarSign: 'scorpio',
    lunarSign: 'virgo',
    category: 'warm',
    birthDate: '9/11/1986',
    birthPlace: 'Brisbane QLD',
    currentLocation: 'Brisbane QLD',
    summary: 'Participated in group workshop. Interested in private sessions.',
    sessions: []
  },
  {
    id: '28',
    name: 'Matthew Barnes',
    photo: 'https://images.unsplash.com/flagged/photo-1596479042555-9265a7fa7983?crop=entropy&cs=tinysrgb&fit=max&fm=jpg&ixid=M3w3Nzg4Nzd8MHwxfHNlYXJjaHwxfHx5b3VuZyUyMG1hbiUyMHBvcnRyYWl0fGVufDF8fHx8MTc2ODgxMDIwOXww&ixlib=rb-4.1.0&q=80&w=1080&utm_source=figma&utm_medium=referral',
    natalSign: 'pisces',
    solarSign: 'pisces',
    lunarSign: 'sagittarius',
    category: 'warm',
    birthDate: '16/3/1993',
    birthPlace: 'Perth WA',
    currentLocation: 'Perth WA',
    summary: 'Actively engaging with content. Requested session info.',
    sessions: []
  },
  // Custom categories
  {
    id: '29',
    name: 'Chloe Anderson',
    photo: 'https://images.unsplash.com/photo-1573497019940-1c28c88b4f3e?crop=entropy&cs=tinysrgb&fit=max&fm=jpg&ixid=M3w3Nzg4Nzd8MHwxfHNlYXJjaHwxfHxidXNpbmVzcyUyMHdvbWFuJTIwcG9ydHJhaXR8ZW58MXx8fHwxNzY4ODAxOTkyfDA&ixlib=rb-4.1.0&q=80&w=1080&utm_source=figma&utm_medium=referral',
    natalSign: 'leo',
    solarSign: 'leo',
    lunarSign: 'libra',
    category: 'High Profile',
    birthDate: '1/8/1985',
    birthPlace: 'Sydney NSW',
    currentLocation: 'Sydney NSW',
    summary: 'Well-known yoga instructor. Requires discretion and flexible scheduling.',
    sessions: [
      {
        date: '12 DEC 25',
        notes: 'Confidential session regarding public image and upcoming book launch timing.'
      }
    ]
  },
  {
    id: '30',
    name: 'Thomas Reid',
    photo: 'https://images.unsplash.com/flagged/photo-1596479042555-9265a7fa7983?crop=entropy&cs=tinysrgb&fit=max&fm=jpg&ixid=M3w3Nzg4Nzd8MHwxfHNlYXJjaHwxfHx5b3VuZyUyMG1hbiUyMHBvcnRyYWl0fGVufDF8fHx8MTc2ODgxMDIwOXww&ixlib=rb-4.1.0&q=80&w=1080&utm_source=figma&utm_medium=referral',
    natalSign: 'capricorn',
    solarSign: 'capricorn',
    lunarSign: 'cancer',
    category: 'Local',
    birthDate: '6/1/1990',
    birthPlace: 'Melbourne VIC',
    currentLocation: 'Melbourne VIC',
    summary: 'Local community member. Neighbors with shared interests.',
    sessions: []
  }
];