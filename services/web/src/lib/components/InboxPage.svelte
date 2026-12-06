<script>
  import { TODAY, eventDate, fullDate, eventTime, eventStatus } from '#lib/utils/format.js';

  let { events = [], inbox, onopen, onrsvp } = $props();

  let filter = $state('pending');

  const invitations = $derived(events.filter((event) => !event.isOwner));
  const visible = $derived(
    invitations.filter((event) => filter === 'all' || eventStatus(event) === filter),
  );
  const pending = $derived(
    invitations.filter((event) => eventStatus(event) === 'pending').length,
  );

  const filters = [
    ['pending', 'Новые'],
    ['all', 'Все'],
    ['going', 'Принятые'],
    ['maybe', 'Под вопросом'],
    ['declined', 'Отклонённые'],
  ];
</script>

<div class="heading">
  <div>
    <div class="eyebrow">Моё пространство / Входящие</div>
    <h1>Входящие</h1>
    <p>Приглашения, которые не потеряются в переписке.</p>
  </div>
</div>

<div class="chips" style="margin-bottom:16px">
  {#each filters as [value, label]}
    <button
      class="chip"
      class:active={filter === value}
      type="button"
      onclick={() => (filter = value)}
    >
      {label}{value === 'pending' && pending ? ` · ${pending}` : ''}
    </button>
  {/each}
</div>

<div class="list-grid">
  {#each visible as event}
    <section class="panel event-card">
      <div class="event-cover" style={`--c:${event.circle?.color || '#9b9ba8'}`}>
        {event.emoji}
      </div>
      <div class="eyebrow">
        {[event.owner?.firstName, event.owner?.lastName].filter(Boolean).join(' ') ||
          event.owner?.username ||
          'Друг'} приглашает вас
      </div>
      <h3>{event.title}</h3>
      <div class="sub">
        {eventDate(event) ? fullDate(eventDate(event)) : 'Дата выбирается'}
        {eventTime(event) ? ` · ${eventTime(event)}` : ''}
        · {eventStatus(event) === 'pending' ? 'Ожидает ответа' : ''}
      </div>
      <div class="actions">
        <button class="btn small" type="button" onclick={() => onopen(event)}>Открыть</button>
        {#each [['going', 'Иду'], ['maybe', 'Не знаю'], ['declined', 'Не смогу']] as [value, label]}
          <button
            class="btn small"
            class:primary={eventStatus(event) === value}
            type="button"
            onclick={() => onrsvp(event, value)}
          >
            {label}
          </button>
        {/each}
      </div>
    </section>
  {:else}
    <div class="empty">Здесь пока нет приглашений</div>
  {/each}
</div>
