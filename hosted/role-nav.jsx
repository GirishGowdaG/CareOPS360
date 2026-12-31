import React from 'react';

export const staffSections = {
  'My duty':['My duty'],
  'Patients':['Assigned patients'],
  'Tasks':['Daily tasks'],
  'Schedule':['Duty roster','Attendance'],
  'Handover':['Handover']
};
export const patientSections = {
  Home:['Overview'],
  Visits:['Appointments','File progress'],
  Records:['Reports','Prescriptions','Treatment history'],
  Bills:['Bills'],
  Help:['Help desk']
};

export function RoleNav({label,sections,tab,open}) {
  const group = Object.values(sections).find(tabs=>tabs.includes(tab));
  return <>
    <nav className="role-nav" aria-label={label}>
      {Object.entries(sections).map(([name,tabs])=>
        <button key={name} aria-pressed={group===tabs} onClick={()=>open(tabs[0])}>{name}</button>)}
    </nav>
    {group.length>1 && <div role="group" aria-label="Section details" className="role-details">
      {group.map(t=><button key={t} aria-pressed={tab===t} onClick={()=>open(t)}>{t}</button>)}
    </div>}
  </>;
}
