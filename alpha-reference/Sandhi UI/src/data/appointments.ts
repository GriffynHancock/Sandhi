export interface Appointment {
  clientId: string;
  clientName: string;
  time: string;
  color: 'orange' | 'blue' | 'green' | 'purple';
}

export interface MonthData {
  [day: number]: Appointment[];
}

// February 2026 (28 days, starts on Sunday)
export const februaryAppointments: MonthData = {
  4: [
    { clientId: '1', clientName: 'Griffyn Hancock', time: '10:00am', color: 'orange' },
    { clientId: '25', clientName: 'Victoria Wong', time: '2:30pm', color: 'blue' }
  ],
  5: [
    { clientId: '6', clientName: 'Jade Morrison', time: '11:00am', color: 'orange' }
  ],
  6: [
    { clientId: '2', clientName: 'Sarah Chen', time: '3:00pm', color: 'blue' },
    { clientId: '29', clientName: 'Chloe Anderson', time: '5:00pm', color: 'purple' }
  ],
  7: [
    { clientId: '26', clientName: 'Ryan Murphy', time: '1:00pm', color: 'green' }
  ],
  8: [], // Sunday - no appointments
  11: [
    { clientId: '1', clientName: 'Griffyn Hancock', time: '9:30am', color: 'orange' }
  ],
  12: [
    { clientId: '25', clientName: 'Victoria Wong', time: '12:00pm', color: 'blue' },
    { clientId: '3', clientName: 'Marcus Williams', time: '4:00pm', color: 'green' }
  ],
  13: [
    { clientId: '6', clientName: 'Jade Morrison', time: '10:30am', color: 'orange' }
  ],
  14: [
    { clientId: '2', clientName: 'Sarah Chen', time: '2:00pm', color: 'blue' }
  ],
  15: [], // Sunday - no appointments
  18: [
    { clientId: '29', clientName: 'Chloe Anderson', time: '11:00am', color: 'purple' },
    { clientId: '26', clientName: 'Ryan Murphy', time: '3:00pm', color: 'green' }
  ],
  19: [
    { clientId: '1', clientName: 'Griffyn Hancock', time: '10:00am', color: 'orange' }
  ],
  20: [
    { clientId: '6', clientName: 'Jade Morrison', time: '1:30pm', color: 'orange' },
    { clientId: '25', clientName: 'Victoria Wong', time: '4:00pm', color: 'blue' }
  ],
  21: [
    { clientId: '2', clientName: 'Sarah Chen', time: '9:00am', color: 'blue' }
  ],
  22: [], // Sunday - no appointments
  25: [
    { clientId: '26', clientName: 'Ryan Murphy', time: '2:00pm', color: 'green' }
  ],
  26: [
    { clientId: '1', clientName: 'Griffyn Hancock', time: '11:30am', color: 'orange' },
    { clientId: '29', clientName: 'Chloe Anderson', time: '3:30pm', color: 'purple' }
  ],
  27: [
    { clientId: '6', clientName: 'Jade Morrison', time: '10:00am', color: 'orange' }
  ],
  28: [
    { clientId: '25', clientName: 'Victoria Wong', time: '1:00pm', color: 'blue' },
    { clientId: '3', clientName: 'Marcus Williams', time: '4:30pm', color: 'green' }
  ]
};

// March 2026 (31 days, starts on Sunday)
export const marchAppointments: MonthData = {
  4: [
    { clientId: '2', clientName: 'Sarah Chen', time: '10:30am', color: 'blue' },
    { clientId: '26', clientName: 'Ryan Murphy', time: '2:00pm', color: 'green' }
  ],
  5: [
    { clientId: '1', clientName: 'Griffyn Hancock', time: '11:00am', color: 'orange' }
  ],
  6: [
    { clientId: '6', clientName: 'Jade Morrison', time: '9:30am', color: 'orange' },
    { clientId: '29', clientName: 'Chloe Anderson', time: '3:00pm', color: 'purple' }
  ],
  7: [
    { clientId: '25', clientName: 'Victoria Wong', time: '1:30pm', color: 'blue' }
  ],
  8: [], // Sunday - no appointments
  11: [
    { clientId: '1', clientName: 'Griffyn Hancock', time: '10:00am', color: 'orange' },
    { clientId: '3', clientName: 'Marcus Williams', time: '2:30pm', color: 'green' }
  ],
  12: [
    { clientId: '26', clientName: 'Ryan Murphy', time: '11:30am', color: 'green' }
  ],
  13: [
    { clientId: '2', clientName: 'Sarah Chen', time: '3:00pm', color: 'blue' }
  ],
  14: [
    { clientId: '6', clientName: 'Jade Morrison', time: '10:00am', color: 'orange' },
    { clientId: '25', clientName: 'Victoria Wong', time: '4:00pm', color: 'blue' }
  ],
  15: [], // Sunday - no appointments
  18: [
    { clientId: '29', clientName: 'Chloe Anderson', time: '9:00am', color: 'purple' }
  ],
  19: [
    { clientId: '1', clientName: 'Griffyn Hancock', time: '2:00pm', color: 'orange' },
    { clientId: '26', clientName: 'Ryan Murphy', time: '5:00pm', color: 'green' }
  ],
  20: [
    { clientId: '6', clientName: 'Jade Morrison', time: '11:00am', color: 'orange' }
  ],
  21: [
    { clientId: '2', clientName: 'Sarah Chen', time: '10:30am', color: 'blue' },
    { clientId: '3', clientName: 'Marcus Williams', time: '3:30pm', color: 'green' }
  ],
  22: [], // Sunday - no appointments
  25: [
    { clientId: '25', clientName: 'Victoria Wong', time: '1:00pm', color: 'blue' }
  ],
  26: [
    { clientId: '1', clientName: 'Griffyn Hancock', time: '9:30am', color: 'orange' },
    { clientId: '29', clientName: 'Chloe Anderson', time: '2:30pm', color: 'purple' }
  ],
  27: [
    { clientId: '26', clientName: 'Ryan Murphy', time: '11:00am', color: 'green' }
  ],
  28: [
    { clientId: '6', clientName: 'Jade Morrison', time: '4:00pm', color: 'orange' }
  ],
  29: [], // Sunday - no appointments
};
