export const MONTHS = [
  'января',
  'февраля',
  'марта',
  'апреля',
  'мая',
  'июня',
  'июля',
  'августа',
  'сентября',
  'октября',
  'ноября',
  'декабря',
];

export const WEEKDAYS = ['Пн', 'Вт', 'Ср', 'Чт', 'Пт', 'Сб', 'Вс'];

export const MONTHS_NOMINATIVE = [
  'Январь',
  'Февраль',
  'Март',
  'Апрель',
  'Май',
  'Июнь',
  'Июль',
  'Август',
  'Сентябрь',
  'Октябрь',
  'Ноябрь',
  'Декабрь',
];

export const caps = (value) => (value ? value.charAt(0).toUpperCase() + value.slice(1) : '');

export function localDate(date = new Date()) {
  const year = date.getFullYear();
  const month = String(date.getMonth() + 1).padStart(2, '0');
  const day = String(date.getDate()).padStart(2, '0');
  return `${year}-${month}-${day}`;
}

export const TODAY = localDate();

export function parseDate(value) {
  return value ? new Date(`${value}T12:00:00`) : null;
}

export function dateKey(iso) {
  if (!iso) return '';
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) return '';
  return localDate(date);
}

export function timeKey(iso) {
  if (!iso) return '';
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) return '';
  return `${String(date.getHours()).padStart(2, '0')}:${String(date.getMinutes()).padStart(2, '0')}`;
}

export function fullDate(value) {
  const date = parseDate(value);
  if (!date) return 'Без даты';
  return `${date.getDate()} ${MONTHS[date.getMonth()]}, ${WEEKDAYS[(date.getDay() + 6) % 7].toLowerCase()}`;
}

export function shortDate(value) {
  const date = parseDate(value);
  if (!date) return '';
  return `${String(date.getDate()).padStart(2, '0')}.${String(date.getMonth() + 1).padStart(2, '0')}`;
}

export function monthLabel(date) {
  return `${MONTHS_NOMINATIVE[date.getMonth()]} ${date.getFullYear()}`;
}

export function addDays(value, count) {
  const date = parseDate(value) || parseDate(TODAY);
  date.setDate(date.getDate() + count);
  return localDate(date);
}

export const statusLabels = {
  going: 'Участвую',
  maybe: 'Пока не знаю',
  declined: 'Не иду',
  pending: 'Ожидает ответа',
};

export function eventDate(event) {
  return dateKey(event.startsAt);
}

export function eventTime(event) {
  return timeKey(event.startsAt);
}

export function eventEndTime(event) {
  return timeKey(event.endsAt);
}

export function eventStatus(event) {
  if (event.isOwner) return 'going';
  return event.myStatus || 'pending';
}

export function isUpcoming(event) {
  const date = eventDate(event);
  return Boolean(date) && date >= TODAY;
}

export function sortEvents(list) {
  return [...list].sort((a, b) => {
    const left = eventDate(a) || '9999-12-31';
    const right = eventDate(b) || '9999-12-31';
    return left.localeCompare(right) || eventTime(a).localeCompare(eventTime(b));
  });
}

export function eventMatches(event, query, circleFilter) {
  if (circleFilter !== 'all') {
    if (!event.circle || event.circle.id !== circleFilter) return false;
  }
  if (!query) return true;
  const haystack = [
    event.title,
    event.description,
    event.locationText,
    event.locationUrl,
    event.circle?.name,
  ]
    .filter(Boolean)
    .join(' ')
    .toLowerCase();
  return haystack.includes(query.toLowerCase());
}

export function calendarCells(month) {
  const year = month.getFullYear();
  const monthIndex = month.getMonth();
  const first = new Date(year, monthIndex, 1);
  const offset = (first.getDay() + 6) % 7;
  const days = new Date(year, monthIndex + 1, 0).getDate();
  const total = Math.ceil((offset + days) / 7) * 7;
  return Array.from({ length: total }, (_, index) => {
    const date = new Date(year, monthIndex, index - offset + 1);
    return {
      date,
      key: localDate(date),
      out: date.getMonth() !== monthIndex,
    };
  });
}

export function initials(name) {
  return (name || '?').trim().charAt(0).toUpperCase() || '?';
}

export function personName(user) {
  if (!user) return 'Друг';
  return (
    [user.firstName, user.lastName].filter(Boolean).join(' ') ||
    user.username ||
    'Друг'
  );
}
