<script>
  import Modal from '#lib/components/Modal.svelte';
  import Icon from '#lib/components/Icon.svelte';
  import EventRow from '#lib/components/EventRow.svelte';
  import { sortEvents } from '#lib/utils/format.js';

  let { circle, events = [], ideas = [], onclose, onaddEvent, oneditCircle, onopenEvent } = $props();

  const circleEvents = $derived(
    sortEvents(events.filter((event) => event.circle?.id === circle.id)),
  );
  const circleIdeas = $derived(ideas.filter((idea) => idea.circle?.id === circle.id));
</script>

<Modal title={circle.name} {onclose}>
  <div class="detail">
    <div class="detail-cover" style={`--c:${circle.color}`}>{circle.emoji}</div>
    <div class="section-head">
      <h2 class="section-title">О круге</h2>
      <button class="btn small" type="button" onclick={() => oneditCircle(circle)}>
        <Icon name="edit" size={15} /> Изменить
      </button>
    </div>
    <div class="sub">
      {circleEvents.length} событий · {circleIdeas.length} идей · {circle.eventCount ?? 0} всего
    </div>

    <hr class="divider" />
    <div class="section-head">
      <h2 class="section-title">Планы</h2>
      <button class="btn small" type="button" onclick={() => onaddEvent(circle)}>
        <Icon name="plus" size={15} /> Добавить
      </button>
    </div>
    {#each circleEvents as event}
      <EventRow {event} onopen={onopenEvent} />
    {:else}
      <div class="empty">Здесь пока нет планов</div>
    {/each}

    <hr class="divider" />
    <div class="section-head"><h2 class="section-title">Идеи</h2></div>
    {#each circleIdeas as idea}
      <div class="idea-card">
        <span class="idea-icon">{idea.emoji}</span>
        <div class="grow">
          <b>{idea.title}</b>
          <div class="sub">{idea.note || 'Дата не определена'}</div>
        </div>
        <span class="chip">♡ {idea.likeCount}</span>
      </div>
    {:else}
      <div class="empty">Нет идей</div>
    {/each}
  </div>
</Modal>
