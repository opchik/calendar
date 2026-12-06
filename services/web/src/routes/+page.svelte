<script>
  import Icon from '#lib/components/Icon.svelte';
  import EventRow from '#lib/components/EventRow.svelte';
  import HomePage from '#lib/components/HomePage.svelte';
  import CalendarPage from '#lib/components/CalendarPage.svelte';
  import CirclesPage from '#lib/components/CirclesPage.svelte';
  import IdeasPage from '#lib/components/IdeasPage.svelte';
  import InboxPage from '#lib/components/InboxPage.svelte';
  import SettingsPage from '#lib/components/SettingsPage.svelte';
  import EventForm from '#lib/components/EventForm.svelte';
  import EventDrawer from '#lib/components/EventDrawer.svelte';
  import CircleForm from '#lib/components/CircleForm.svelte';
  import CircleDrawer from '#lib/components/CircleDrawer.svelte';
  import IdeaForm from '#lib/components/IdeaForm.svelte';
  import LoginScreen from '#lib/components/LoginScreen.svelte';
  import Toast from '#lib/components/Toast.svelte';
  import ErrorBanner from '#lib/components/ErrorBanner.svelte';
  import {
    activeEvent,
    appConfig,
    circles,
    events,
    ideas,
    inbox,
    likeIdea,
    loading,
    logout,
    me,
    openEvent,
    removeIdea,
    rsvpEvent,
    saveProfile,
    showError,
    showToast,
  } from '#lib/stores/app.js';
  import { TODAY, eventStatus, personName, sortEvents } from '#lib/utils/format.js';

  const pages = {
    home: ['Главная', 'home'],
    calendar: ['Календарь', 'calendar'],
    circles: ['Круги', 'users'],
    ideas: ['Идеи', 'spark'],
    inbox: ['Входящие', 'inbox'],
    settings: ['Настройки', 'settings'],
  };

  let page = $state('home');
  let filter = $state('all');
  let query = $state('');
  let calendarDate = $state(TODAY);
  let eventForm = $state(null);
  let eventPreset = $state({});
  let circleForm = $state(null);
  let openCircle = $state(null);
  let ideaForm = $state(null);

  const user = $derived($me?.user ?? null);
  const name = $derived(user ? personName(user) : 'друг');
  const pending = $derived($inbox?.pendingCount ?? 0);

  const visibleEvents = $derived(
    $events.filter((event) => !['declined', 'pending'].includes(eventStatus(event))),
  );
  const searchResults = $derived(
    query.trim()
      ? sortEvents(
          $events.filter((event) => {
            const haystack = [
              event.title,
              event.description,
              event.locationText,
              event.locationUrl,
              event.circle?.name,
              event.owner ? personName(event.owner) : '',
            ]
              .filter(Boolean)
              .join(' ')
              .toLowerCase();
            return haystack.includes(query.trim().toLowerCase());
          }),
        )
      : [],
  );

  function go(next, nextFilter = null) {
    page = next;
    query = '';
    if (nextFilter) filter = nextFilter;
    openCircle = null;
    if (typeof window !== 'undefined') window.scrollTo(0, 0);
  }

  async function open(eventOrId) {
    const id = typeof eventOrId === 'string' ? eventOrId : eventOrId.id;
    try {
      await openEvent(id);
    } catch (error) {
      showError(error.message);
    }
  }

  function create(date = null, circle = null) {
    eventPreset = {
      date: date ?? TODAY,
      circleId: circle?.id ?? (filter === 'all' ? undefined : filter),
    };
    eventForm = { event: null };
  }

  function planIdea(idea) {
    eventPreset = {
      ideaId: idea.id,
      title: idea.title,
      circleId: idea.circle?.id,
      emoji: idea.emoji,
      description: idea.note,
      date: '',
    };
    ideaForm = null;
    eventForm = { event: null };
  }

  async function toggleLike(idea) {
    try {
      await likeIdea(idea.id);
    } catch (error) {
      showError(error.message);
    }
  }

  async function deleteIdea(idea) {
    if (!window.confirm('Удалить идею?')) return;
    try {
      await removeIdea(idea.id);
      showToast('Идея удалена');
    } catch (error) {
      showError(error.message);
    }
  }

  async function react(event, status) {
    try {
      await rsvpEvent(event.id, status);
      showToast('Ответ сохранён');
    } catch (error) {
      showError(error.message);
    }
  }

  async function updateProfile(payload) {
    try {
      await saveProfile(payload);
      showToast('Настройки сохранены');
    } catch (error) {
      showError(error.message);
    }
  }

  async function signOut() {
    try {
      await logout();
      page = 'home';
    } catch (error) {
      showError(error.message);
    }
  }

  function onKeydown(event) {
    if (event.key === 'Escape') {
      eventForm = null;
      circleForm = null;
      ideaForm = null;
      openCircle = null;
    }
  }
</script>

<svelte:window {onKeydown} />

<ErrorBanner />
<Toast />

{#if $loading}
  <div class="splash">
    <img class="splash__logo" src="/logo-mark.png" alt="" width="72" height="72" />
    <p>Собираем ваши планы…</p>
  </div>
{:else if !user}
  <LoginScreen config={$appConfig} />
{:else}
  <div class="shell">
    <aside class="sidebar">
      <div class="brand">
        <span class="mark"><img src="/logo-mark.png" alt="" width="38" height="38" /></span>
        <div>
          <b>krug.</b>
          <small>социальный календарь</small>
        </div>
      </div>

      <nav class="nav">
        {#each Object.entries(pages).filter(([key]) => key !== 'settings') as [key, [label, icon]]}
          <button class:active={page === key} type="button" onclick={() => go(key)}>
            <Icon name={icon} />{label}
            {#if key === 'inbox' && pending > 0}<span class="count">{pending}</span>{/if}
          </button>
        {/each}
      </nav>

      <div>
        <div class="side-label">Мои круги</div>
        {#each $circles as circle}
          <button class="circle-link" type="button" onclick={() => (openCircle = circle)}>
            <span class="dot" style={`--c:${circle.color}`}></span>{circle.name}
          </button>
        {/each}
        <button class="circle-link muted" type="button" onclick={() => (circleForm = { circle: null })}>
          <Icon name="plus" /> Новый круг
        </button>
      </div>

      <div class="sidebottom">
        <button type="button" onclick={() => go('settings')}>
          <Icon name="settings" /> Настройки
        </button>
        <div class="profile">
          <span class="avatar">{(name[0] || 'Я').toUpperCase()}</span>
          <div class="grow">
            <b>{name}</b><br />
            <small>Личное пространство</small>
          </div>
          <button type="button" aria-label="Настройки" onclick={() => go('settings')}>
            <Icon name="more" />
          </button>
        </div>
      </div>
    </aside>

    <main class="main">
      <header class="top">
        <div class="crumb">Моё пространство / {pages[page][0]}</div>
        <div class="mobile-brand">
          <span class="mark"><img src="/logo-mark.png" alt="" width="30" height="30" /></span>krug.
        </div>
        <div class="top-actions">
          <label class="search">
            <Icon name="search" />
            <input bind:value={query} placeholder="Поиск" aria-label="Поиск событий" />
          </label>
          <button
            class="iconbtn"
            class:notify={pending > 0}
            type="button"
            aria-label="Приглашения"
            onclick={() => go('inbox')}
          >
            <Icon name="bell" />
          </button>
          <button class="btn primary" type="button" onclick={() => create()}>
            <Icon name="plus" /><span>Создать</span>
          </button>
        </div>
      </header>

      <div class="page">
        {#if query.trim()}
          <div class="heading">
            <div>
              <div class="eyebrow">Поиск</div>
              <h1>Результаты</h1>
              <p>По запросу «{query.trim()}»</p>
            </div>
          </div>
          <section class="panel pad">
            {#each searchResults as event}
              <EventRow {event} onopen={open} />
            {:else}
              <div class="empty">Ничего не найдено</div>
            {/each}
          </section>
        {:else if page === 'home'}
          <HomePage
            me={$me}
            events={$events}
            ideas={$ideas}
            circles={$circles}
            inbox={$inbox}
            {filter}
            onfilter={(value) => (filter = value)}
            onopen={open}
            ongo={go}
            oncreate={() => create()}
            onnewcircle={() => (circleForm = { circle: null })}
            onnewidea={() => (ideaForm = { idea: null })}
            onnewpoll={() => {
              eventPreset = { date: '' };
              eventForm = { event: null };
            }}
            onopencircle={(circle) => (openCircle = circle)}
            onplanidea={planIdea}
            onlike={toggleLike}
            ondate={(date) => {
              filter = 'all';
              calendarDate = date;
              go('calendar');
            }}
          />
        {:else if page === 'calendar'}
          <CalendarPage
            events={$events}
            circles={$circles}
            {filter}
            initialDate={calendarDate}
            onfilter={(value) => (filter = value)}
            onopen={open}
            oncreate={(date) => create(date)}
          />
        {:else if page === 'circles'}
          <CirclesPage
            circles={$circles}
            me={$me}
            onopen={(circle) => (openCircle = circle)}
            onedit={(circle) => (circleForm = { circle })}
            oncreate={() => (circleForm = { circle: null })}
          />
        {:else if page === 'ideas'}
          <IdeasPage
            ideas={$ideas}
            events={$events}
            onlike={toggleLike}
            onplan={planIdea}
            onedit={(idea) => (ideaForm = { idea })}
            ondelete={deleteIdea}
            oncreate={() => (ideaForm = { idea: null })}
            onopen={open}
          />
        {:else if page === 'inbox'}
          <InboxPage events={$events} inbox={$inbox} onopen={open} onrsvp={react} />
        {:else if page === 'settings'}
          <SettingsPage me={$me} onsave={updateProfile} onlogout={signOut} />
        {/if}
      </div>
    </main>
  </div>

  <nav class="mobile-nav">
    {#each Object.entries(pages) as [key, [label, icon]]}
      <button class:active={page === key} type="button" onclick={() => go(key)}>
        <Icon name={icon} />{key === 'settings' ? 'Ещё' : label}
      </button>
    {/each}
  </nav>

  {#if eventForm}
    <EventForm
      event={eventForm.event}
      circles={$circles}
      preset={eventPreset}
      onclose={() => (eventForm = null)}
      onsaved={() => {
        eventForm = null;
        eventPreset = {};
      }}
    />
  {/if}

  {#if circleForm}
    <CircleForm
      circle={circleForm.circle}
      onclose={() => (circleForm = null)}
      onsaved={(circle) => {
        circleForm = null;
        openCircle = circle;
      }}
      ondeleted={() => {
        circleForm = null;
        openCircle = null;
      }}
    />
  {/if}

  {#if ideaForm}
    <IdeaForm
      idea={ideaForm.idea}
      circles={$circles}
      onclose={() => (ideaForm = null)}
      onsaved={() => (ideaForm = null)}
    />
  {/if}

  {#if openCircle}
    <CircleDrawer
      circle={openCircle}
      events={$events}
      ideas={$ideas}
      onclose={() => (openCircle = null)}
      onaddEvent={(circle) => {
        openCircle = null;
        create(TODAY, circle);
      }}
      oneditCircle={(circle) => {
        openCircle = null;
        circleForm = { circle };
      }}
      onopenEvent={(event) => {
        openCircle = null;
        open(event);
      }}
    />
  {/if}

  {#if $activeEvent}
    <EventDrawer
      event={$activeEvent}
      onclose={() => activeEvent.set(null)}
      onedit={(event) => {
        activeEvent.set(null);
        eventForm = { event };
      }}
    />
  {/if}
{/if}

<style>
  .splash {
    min-height: 100vh;
    min-height: 100dvh;
    display: grid;
    place-content: center;
    justify-items: center;
    gap: 14px;
    color: var(--muted);
  }

  .splash__logo {
    width: 72px;
    height: 72px;
    padding: 6px;
    border: 1px solid var(--line);
    border-radius: 22px;
    background: #fff;
    object-fit: contain;
    box-shadow: var(--shadow);
  }
</style>
