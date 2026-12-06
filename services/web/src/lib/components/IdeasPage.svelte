<script>
  import Icon from '#lib/components/Icon.svelte';
  import EventRow from '#lib/components/EventRow.svelte';
  import {
    TODAY,
    eventDate,
    eventStatus,
    sortEvents,
  } from '#lib/utils/format.js';

  let { ideas = [], events = [], onlike, onplan, onedit, ondelete, oncreate, onopen } = $props();

  const polls = $derived(
    sortEvents(
      events.filter(
        (event) =>
          !eventDate(event) &&
          event.poll?.options?.length &&
          !['declined', 'pending'].includes(eventStatus(event)),
      ),
    ),
  );
</script>

<div class="heading">
  <div>
    <div class="eyebrow">Моё пространство / Идеи</div>
    <h1>Хотим сделать</h1>
    <p>Идеи, которые пока не привязаны к конкретной дате.</p>
  </div>
  <button class="btn primary" type="button" onclick={oncreate}>
    <Icon name="plus" size={17} /> Идея
  </button>
</div>

<div class="list-grid">
  {#each ideas as idea}
    <section class="panel event-card">
      <div class="event-cover" style={`--c:${idea.circle?.color || '#9b9ba8'}`}>{idea.emoji}</div>
      <h3>{idea.title}</h3>
      <div class="sub">
        {idea.note || 'Дата не определена'} · {idea.circle?.name || 'Личное'}
      </div>
      <div class="actions">
        <button
          class:primary={idea.likedByMe}
          class="btn small"
          type="button"
          onclick={() => onlike(idea)}
        >
          ♡ {idea.likeCount}
        </button>
        <button class="btn small" type="button" onclick={() => onplan(idea)}>Запланировать</button>
        {#if idea.isOwner}
          <button class="btn small" type="button" onclick={() => onedit(idea)} aria-label="Изменить идею">
            <Icon name="edit" size={15} />
          </button>
          <button class="btn small danger" type="button" onclick={() => ondelete(idea)} aria-label="Удалить идею">
            <Icon name="trash" size={15} />
          </button>
        {/if}
      </div>
    </section>
  {:else}
    <div class="empty">Добавьте первую идею</div>
  {/each}
</div>

<section class="panel pad" style="margin-top:20px">
  <div class="section-head">
    <h2 class="section-title">Голосования за дату</h2>
  </div>
  {#each polls as event}
    <EventRow {event} onopen={(item) => onopen(item)} />
  {:else}
    <div class="empty">Нет активных голосований</div>
  {/each}
</section>
