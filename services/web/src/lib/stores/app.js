import { writable } from 'svelte/store';
import { api } from '#lib/api.js';
import { getStartParam } from '#lib/telegram.js';

const DAY_MS = 24 * 60 * 60 * 1000;

export const appConfig = writable({
  dev: false,
  botUsername: null,
  appShortName: null,
  publicUrl: '',
  keycloakEnabled: false,
});
export const me = writable(null);
export const circles = writable([]);
export const events = writable([]);
export const ideas = writable([]);
export const inbox = writable({ items: [], pendingCount: 0 });
export const activeEvent = writable(null);
export const loading = writable(true);
export const errorMessage = writable('');
export const toastMessage = writable('');

let booted = false;
let toastTimer;

export const showError = (message) => errorMessage.set(message ?? 'Что-то пошло не так');
export const clearError = () => errorMessage.set('');

export function showToast(message) {
  toastMessage.set(message);
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => toastMessage.set(''), 2700);
}

export function applyTheme(theme) {
  if (typeof document === 'undefined') return;
  const dark =
    theme === 'dark' ||
    (theme !== 'light' && window.matchMedia?.('(prefers-color-scheme: dark)').matches);
  document.body.classList.toggle('dark', Boolean(dark));
}

export async function refreshCircles() {
  circles.set(await api.circles());
}

export async function refreshEvents() {
  const now = Date.now();
  const data = await api.events({
    from: new Date(now - 120 * DAY_MS).toISOString(),
    to: new Date(now + 400 * DAY_MS).toISOString(),
  });
  events.set(data.events);
}

export async function refreshIdeas() {
  const data = await api.ideas();
  ideas.set(data.ideas);
}

export async function refreshInbox() {
  inbox.set(await api.inbox());
}

export async function refreshAll() {
  await Promise.all([refreshCircles(), refreshEvents(), refreshIdeas(), refreshInbox()]);
}

export async function bootstrap(telegram) {
  if (booted) return;
  booted = true;
  loading.set(true);

  try {
    const config = await api.config();
    appConfig.set(config);

    if (typeof window !== 'undefined') {
      const url = new URL(window.location.href);
      if (url.searchParams.has('auth_error')) {
        showError('Не удалось войти через Keycloak. Попробуйте ещё раз.');
        url.searchParams.delete('auth_error');
        window.history.replaceState({}, '', url);
      }
    }

    if (telegram?.initData) {
      try {
        await api.loginTelegram(telegram.initData);
      } catch (error) {
        if (error.status !== 401) throw error;
      }
    }

    try {
      const profile = await api.me();
      me.set(profile);
      applyTheme(profile.theme);
      await refreshAll();

      const startParam = getStartParam();
      if (startParam?.startsWith('event_')) {
        try {
          await openEvent(startParam.slice('event_'.length));
        } catch {
          showToast('Событие не найдено или недоступно');
        }
      }
    } catch (error) {
      if (error.status === 401) {
        me.set(null);
      } else {
        throw error;
      }
    }
  } catch (error) {
    showError(error.message);
  } finally {
    loading.set(false);
  }
}

export async function openEvent(id) {
  const event = await api.event(id);
  activeEvent.set(event);
  return event;
}

export async function saveEvent(id, payload) {
  const event = id ? await api.updateEvent(id, payload) : await api.createEvent(payload);
  activeEvent.set(event);
  await Promise.all([refreshEvents(), refreshInbox()]);
  return event;
}

export async function removeEvent(id) {
  await api.deleteEvent(id);
  activeEvent.set(null);
  await Promise.all([refreshEvents(), refreshInbox(), refreshIdeas()]);
}

export async function rsvpEvent(id, status) {
  const event = await api.rsvp(id, status);
  activeEvent.update((current) => (current?.id === event.id ? event : current));
  await Promise.all([refreshEvents(), refreshInbox()]);
  return event;
}

export async function addTask(eventId, title) {
  activeEvent.set(await api.addTask(eventId, title));
  await refreshEvents();
}

export async function toggleTask(eventId, taskId, done) {
  activeEvent.set(await api.updateTask(eventId, taskId, { done }));
  await refreshEvents();
}

export async function removeTask(eventId, taskId) {
  activeEvent.set(await api.deleteTask(eventId, taskId));
  await refreshEvents();
}

export async function votePoll(eventId, optionIds) {
  activeEvent.set(await api.votePoll(eventId, optionIds));
  await refreshEvents();
}

export async function finalizePoll(eventId, optionId) {
  activeEvent.set(await api.finalizePoll(eventId, optionId));
  await Promise.all([refreshEvents(), refreshInbox()]);
}

export async function saveCircle(id, payload) {
  const circle = id ? await api.updateCircle(id, payload) : await api.createCircle(payload);
  await Promise.all([refreshCircles(), refreshEvents(), refreshIdeas()]);
  return circle;
}

export async function removeCircle(id) {
  await api.deleteCircle(id);
  await Promise.all([refreshCircles(), refreshEvents(), refreshIdeas()]);
}

export async function saveIdea(id, payload) {
  const idea = id ? await api.updateIdea(id, payload) : await api.createIdea(payload);
  await refreshIdeas();
  return idea;
}

export async function removeIdea(id) {
  await api.deleteIdea(id);
  await refreshIdeas();
}

export async function likeIdea(id) {
  const idea = await api.likeIdea(id);
  ideas.update((list) => list.map((item) => (item.id === idea.id ? idea : item)));
  return idea;
}

export async function saveProfile(payload) {
  const profile = await api.updateMe(payload);
  me.set(profile);
  applyTheme(profile.theme);
  return profile;
}

export async function logout() {
  await api.logout();
  me.set(null);
}
