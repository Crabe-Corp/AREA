import { useState } from 'react';

type IntervalUnit = 'seconds' | 'minutes' | 'hours' | 'days' | 'weeks' | 'months' | 'cron';

interface ScheduleTriggerInspectorProps {
  action: string;
  target: string;
  locale: 'fr' | 'en';
  onChange: (nextAction: 'cron' | 'interval', nextTarget: string) => void;
}

const WEEKDAYS_FR = ['Dimanche', 'Lundi', 'Mardi', 'Mercredi', 'Jeudi', 'Vendredi', 'Samedi'];
const WEEKDAYS_EN = ['Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday'];

function inferInitialUnit(action: string, target: string): IntervalUnit {
  if (action === 'interval') return 'seconds';
  const parts = target.trim().split(/\s+/);
  if (parts.length !== 5) return 'days';
  const [min, hour, dom, mon, dow] = parts;
  if (min.startsWith('*/') && hour === '*' && dom === '*' && mon === '*' && dow === '*') return 'minutes';
  if (hour.startsWith('*/') && dom === '*' && mon === '*' && dow === '*') return 'hours';
  if (dom.startsWith('*/') && mon === '*' && dow === '*') return 'days';
  if (dom === '*' && mon === '*' && /^[0-6]$/.test(dow)) return 'weeks';
  if (/^\d+$/.test(dom) && mon === '*' && dow === '*') return 'months';
  return 'cron';
}

export function ScheduleTriggerInspector({
  action,
  target,
  locale,
  onChange,
}: ScheduleTriggerInspectorProps) {
  const isEn = locale === 'en';
  const [unit, setUnit] = useState<IntervalUnit>(() => inferInitialUnit(action, target));
  const [every, setEvery] = useState<number>(() => {
    if (action === 'interval') {
      const parsed = Number.parseInt(target, 10);
      return Number.isFinite(parsed) && parsed > 0 ? parsed : 30;
    }
    const match = target.match(/\*\/(\d+)/);
    return match ? Math.max(1, Number.parseInt(match[1], 10)) : 1;
  });
  const [hour, setHour] = useState<number>(9);
  const [minute, setMinute] = useState<number>(0);
  const [weekday, setWeekday] = useState<number>(1);
  const [dayOfMonth, setDayOfMonth] = useState<number>(1);

  function emit(
    nextUnit: IntervalUnit,
    nextEvery: number,
    nextHour: number,
    nextMinute: number,
    nextWeekday: number,
    nextDom: number,
  ) {
    const safeEvery = Math.max(1, Math.floor(nextEvery || 1));
    const safeHour = Math.min(23, Math.max(0, Math.floor(nextHour || 0)));
    const safeMin = Math.min(59, Math.max(0, Math.floor(nextMinute || 0)));
    const safeDom = Math.min(31, Math.max(1, Math.floor(nextDom || 1)));

    if (nextUnit === 'seconds') {
      onChange('interval', String(safeEvery));
      return;
    }
    if (nextUnit === 'minutes') {
      onChange('cron', `*/${Math.min(59, safeEvery)} * * * *`);
      return;
    }
    if (nextUnit === 'hours') {
      onChange('cron', `${safeMin} */${Math.min(23, safeEvery)} * * *`);
      return;
    }
    if (nextUnit === 'days') {
      onChange('cron', `${safeMin} ${safeHour} */${Math.min(31, safeEvery)} * *`);
      return;
    }
    if (nextUnit === 'weeks') {
      onChange('cron', `${safeMin} ${safeHour} * * ${nextWeekday}`);
      return;
    }
    if (nextUnit === 'months') {
      onChange('cron', `${safeMin} ${safeHour} ${safeDom} * *`);
      return;
    }
    onChange('cron', target.trim().split(/\s+/).length === 5 ? target.trim() : '0 9 * * 1-5');
  }

  const weekdays = isEn ? WEEKDAYS_EN : WEEKDAYS_FR;

  return (
    <div style={{ display: 'grid', gap: 12 }}>
      <div className="studio-field-section" style={{ marginBottom: 0 }}>
        <label className="form-label" htmlFor="sched-unit">
          {isEn ? 'Trigger Interval' : 'Intervalle de déclenchement'}
        </label>
        <select
          id="sched-unit"
          className="form-select"
          value={unit}
          onChange={(e) => {
            const next = e.target.value as IntervalUnit;
            setUnit(next);
            const nextEvery = next === 'seconds' && every < 5 ? 30 : every;
            setEvery(nextEvery);
            emit(next, nextEvery, hour, minute, weekday, dayOfMonth);
          }}
        >
          <option value="seconds">{isEn ? 'Seconds' : 'Secondes'}</option>
          <option value="minutes">{isEn ? 'Minutes' : 'Minutes'}</option>
          <option value="hours">{isEn ? 'Hours' : 'Heures'}</option>
          <option value="days">{isEn ? 'Days' : 'Jours'}</option>
          <option value="weeks">{isEn ? 'Weeks' : 'Semaines'}</option>
          <option value="months">{isEn ? 'Months' : 'Mois'}</option>
          <option value="cron">{isEn ? 'Custom (Cron)' : 'Personnalisé (Cron)'}</option>
        </select>
      </div>

      {(unit === 'seconds' || unit === 'minutes' || unit === 'hours' || unit === 'days') && (
        <div className="studio-field-section" style={{ marginBottom: 0 }}>
          <label className="form-label" htmlFor="sched-every">
            {unit === 'seconds'
              ? isEn
                ? 'Seconds Between Triggers'
                : 'Secondes entre chaque exécution'
              : unit === 'minutes'
                ? isEn
                  ? 'Minutes Between Triggers'
                  : 'Minutes entre chaque exécution'
                : unit === 'hours'
                  ? isEn
                    ? 'Hours Between Triggers'
                    : 'Heures entre chaque exécution'
                  : isEn
                    ? 'Days Between Triggers'
                    : 'Jours entre chaque exécution'}
          </label>
          <input
            id="sched-every"
            type="number"
            min={1}
            max={unit === 'seconds' ? 86400 : unit === 'minutes' ? 59 : unit === 'hours' ? 23 : 31}
            className="form-input"
            value={every}
            onChange={(e) => {
              const v = Number.parseInt(e.target.value, 10) || 1;
              setEvery(v);
              emit(unit, v, hour, minute, weekday, dayOfMonth);
            }}
          />
        </div>
      )}

      {unit === 'weeks' && (
        <div className="studio-field-section" style={{ marginBottom: 0 }}>
          <label className="form-label" htmlFor="sched-weekday">
            {isEn ? 'Trigger on Weekday' : 'Jour de la semaine'}
          </label>
          <select
            id="sched-weekday"
            className="form-select"
            value={weekday}
            onChange={(e) => {
              const v = Number.parseInt(e.target.value, 10);
              setWeekday(v);
              emit(unit, every, hour, minute, v, dayOfMonth);
            }}
          >
            {weekdays.map((label, idx) => (
              <option key={label} value={idx}>
                {label}
              </option>
            ))}
          </select>
        </div>
      )}

      {unit === 'months' && (
        <div className="studio-field-section" style={{ marginBottom: 0 }}>
          <label className="form-label" htmlFor="sched-dom">
            {isEn ? 'Trigger at Day of Month' : 'Jour du mois (1–31)'}
          </label>
          <input
            id="sched-dom"
            type="number"
            min={1}
            max={31}
            className="form-input"
            value={dayOfMonth}
            onChange={(e) => {
              const v = Number.parseInt(e.target.value, 10) || 1;
              setDayOfMonth(v);
              emit(unit, every, hour, minute, weekday, v);
            }}
          />
        </div>
      )}

      {(unit === 'days' || unit === 'weeks' || unit === 'months') && (
        <div className="studio-field-section" style={{ marginBottom: 0 }}>
          <label className="form-label" htmlFor="sched-hour">
            {isEn ? 'Trigger at Hour' : 'Heure de déclenchement'}
          </label>
          <select
            id="sched-hour"
            className="form-select"
            value={hour}
            onChange={(e) => {
              const v = Number.parseInt(e.target.value, 10);
              setHour(v);
              emit(unit, every, v, minute, weekday, dayOfMonth);
            }}
          >
            {Array.from({ length: 24 }, (_, h) => (
              <option key={h} value={h}>
                {h === 0
                  ? isEn
                    ? 'Midnight (00:00)'
                    : 'Minuit (00h)'
                  : `${String(h).padStart(2, '0')}h00`}
              </option>
            ))}
          </select>
        </div>
      )}

      {(unit === 'hours' || unit === 'days' || unit === 'weeks' || unit === 'months') && (
        <div className="studio-field-section" style={{ marginBottom: 0 }}>
          <label className="form-label" htmlFor="sched-minute">
            {isEn ? 'Trigger at Minute' : 'Minute de déclenchement (0–59)'}
          </label>
          <input
            id="sched-minute"
            type="number"
            min={0}
            max={59}
            className="form-input"
            value={minute}
            onChange={(e) => {
              const v = Number.parseInt(e.target.value, 10) || 0;
              setMinute(v);
              emit(unit, every, hour, v, weekday, dayOfMonth);
            }}
          />
        </div>
      )}

      {unit === 'cron' ? (
        <div className="studio-field-section" style={{ marginBottom: 0 }}>
          <label className="form-label" htmlFor="sched-cron-raw">
            Expression Cron (5 champs)
          </label>
          <input
            id="sched-cron-raw"
            className="form-input"
            value={target}
            placeholder="0 9 * * 1-5"
            onChange={(e) => onChange('cron', e.target.value)}
          />
        </div>
      ) : (
        <p className="routine-trigger" style={{ margin: 0, fontSize: 11.5 }}>
          {action === 'interval'
            ? `Intervalle généré : toutes les ${target || every}s`
            : `Cron généré : ${target || '0 9 * * *'}`}
        </p>
      )}
    </div>
  );
}
