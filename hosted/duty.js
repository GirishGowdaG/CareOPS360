// Fictional staff schedules. All times are wall-clock times in India.
// Calendar arithmetic uses UTC midnight so a browser's time zone never moves a shift.
const oneDay = 86400000;
const serial = day => Date.parse(day + 'T00:00:00Z') / oneDay;
const offset = (day, n) => new Date((serial(day) + n) * oneDay).toISOString().slice(0, 10);
const pad = n => String(n).padStart(2, '0');
const clock = minutes => pad(Math.floor(minutes / 60) % 24) + ':' + pad(minutes % 60);
export const shifts = ['Morning', 'Evening', 'Night', 'Day off'];
const names = ['Anu', 'Dev', 'Sara', 'Ravi', 'Neha', 'Sam', 'Isha', 'Arun'];
export const dutyTabs = ['My duty', 'Duty roster', 'Attendance', 'Assigned patients', 'Daily tasks', 'Handover'];
export const newDuty = () => ({shift: 0, member: 0, tab: dutyTabs[0], records: {}});
export const waiting = {phase: 'Ready', done: []};

function slot(day, shift) {
  if (shift === 3) return {day, shift, label: shifts[shift]};
  const start = 360 + shift * 480;
  return {day, shift, label: shifts[shift], start, from: clock(start), to: clock(start + 480),
    endDay: offset(day, shift === 2 ? 1 : 0)};
}

// Four two-person teams each rotate through two mornings, evenings, nights and days off.
function rotation(site, day) {
  return Math.floor(((serial(day) + Number(site.slice(1))) % 8) / 2);
}

function person(site, day, shift, member) {
  const team = (shift - rotation(site, day) + 4) % 4;
  const index = team * 2 + member;
  return {id: site + '-S' + pad(index + 1), name: names[index], team, member};
}

function assignment(row, member) {
  // Recreate the closing beds in pipeline.network.generate for a planning exercise.
  // Split alternating beds between the two coordinators on each shift.
  const work = ['Check report collection status', 'Review the visit file index',
    'Confirm reception paperwork', 'Check the transport request'];
  return Array.from({length: row.occupied}, (_, i) => {
    const n = row.admissions - row.occupied + i + 1;
    return {id: row.site + '-P' + pad(n), bed: 'B' + pad((n - 1) % 10 + 1), action: work[(n + Math.floor(i / 2)) % work.length]};
  }).filter((_, i) => i % 2 === member);
}

export function plan(row, day, shift, member) {
  const site = row.site;
  const staff = person(site, day, shift, member);
  const current = slot(day, shift);
  const nextShift = (shift + 1) % 3;
  const next = person(site, current.endDay, nextShift, member);
  const rosterDay = delta => {
    const date = offset(day, delta);
    return slot(date, (rotation(site, date) + staff.team) % 4);
  };
  const roster = Array.from({length: 7}, (_, i) => rosterDay(i));
  const history = Array.from({length: 7}, (_, i) => {
    const entry = rosterDay(-1 - i);
    if (entry.shift === 3) return {...entry, status: entry.label, minutes: 0};
    const late = (serial(entry.day) + staff.team + member) % 5 === 0 ? 10 : 0;
    return {...entry, arrival: clock(entry.start + late), status: late ? 'Late' : 'Present', minutes: 480 - late};
  });
  const patients = assignment(row, member);
  function task(id, title, detail, minutes) {
    return {id, title, detail, time: clock(current.start + minutes),
      tomorrow: current.start + minutes >= 1440};
  }
  const tasks = [
    task('brief', 'Review the shift briefing', site + ' · ' + row.occupied + ' occupied beds', 15),
    ...patients.map((p, i) => task(p.id, p.action, p.id + ' · Bed ' + p.bed, 60 + 45 * i)),
    member === 0
      ? task('stock', row.units ? 'Review the stock count' : 'Flag empty stock for review', 'Item X · ' + row.units + (row.units === 1 ? ' unit' : ' units'), 330)
      : task('lab', 'Review the lab turnaround list', row.over_four + ' tests over four hours', 330),
    task('log', 'Update the ward summary', 'Prepare notes for ' + next.name, 435)
  ];
  return {key: [day, site, shift, staff.id].join('/'), staff, current, next, patients, tasks, roster, history,
    team: [0, 1].map(m => person(site, day, shift, m))};
}

// Only a simulated shift can be updated. A signed-off list stays frozen until reopened.
export function transition(record, action, tasks) {
  switch (action) {
    case 'start':
      return record.phase === 'Ready' ? {...record, phase: 'On duty'} : record;
    case 'handover':
      return record.phase === 'On duty' ? {...record, phase: 'Handed over'} : record;
    case 'reopen':
      return record.phase === 'Handed over' ? {...record, phase: 'On duty'} : record;
    case 'finish':
      return record.phase === 'Handed over' ? {...record, phase: 'Complete'} : record;
    default:
      if (record.phase !== 'On duty' || !tasks.some(t => t.id === action)) return record;
      return {...record, done: record.done.includes(action)
        ? record.done.filter(id => id !== action) : [...record.done, action]};
  }
}
