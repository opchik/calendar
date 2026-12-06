<script>
  import Icon from '#lib/components/Icon.svelte';
  import Faces from '#lib/components/Faces.svelte';
  import {
    MONTHS,
    eventDate,
    eventTime,
    personName,
    parseDate,
  } from '#lib/utils/format.js';

  let { event, onopen } = $props();

  const date = $derived(eventDate(event));
  const month = $derived(date ? MONTHS[parseDate(date).getMonth()].slice(0, 3) : 'Дата');
  const color = $derived(event.circle?.color || '#9b9ba8');
  const circleName = $derived(event.circle?.name || 'Личное');
  const people = $derived(
    event.participants.length
      ? event.participants.map((item) => ({ name: personName(item.user) }))
      : [{ name: personName(event.owner) }],
  );
</script>

<div
  class="event-row"
  role="button"
  tabindex="0"
  onclick={() => onopen(event)}
  onkeydown={(e) => (e.key === 'Enter' || e.key === ' ') && onopen(event)}
>
  <div class="datebox" style={`color:${color}`}>
    <strong>{date ? date.slice(-2) : '—'}</strong>
    <span>{date ? month : 'Дата'}</span>
  </div>
  <div class="grow">
    <div class="event-name">{event.emoji} {event.title}</div>
    <div class="sub">
      {#if date}
        {eventTime(event) || 'Весь день'}{event.locationText ? ` · ${event.locationText}` : ''}
      {:else}
        Выбираем дату
      {/if}
    </div>
    <div class="event-meta">
      <span class="tag"><span class="dot" style={`--c:${color}`}></span>{circleName}</span>
      {#if event.poll?.options?.length}<span class="tag">· Голосование</span>{/if}
    </div>
  </div>
  <Faces {people} />
  <Icon name="right" />
</div>
