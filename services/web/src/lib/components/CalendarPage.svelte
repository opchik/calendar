<script>
  import Icon from '#lib/components/Icon.svelte';
  import Chips from '#lib/components/Chips.svelte';
  import EventRow from '#lib/components/EventRow.svelte';
  import {
    TODAY,
    WEEKDAYS,
    calendarCells,
    caps,
    eventDate,
    eventStatus,
    eventTime,
    fullDate,
    monthLabel,
    parseDate,
    sortEvents,
  } from '#lib/utils/format.js';

  let {
    events = [],
    circles = [],
    filter = 'all',
    onfilter,
    onopen,
    oncreate,
    initialDate = TODAY,
  } = $props();

  const today = parseDate(TODAY);
  let selected = $state(initialDate);
  let month = $state(new Date(parseDate(initialDate).getFullYear(), parseDate(initialDate).getMonth(), 1));
  let view = $state('month');

  const usable = $derived(
    events.filter(
      (event) =>
        !['declined', 'pending'].includes(eventStatus(event)) &&
        (filter === 'all' || event.circle?.id === filter),
    ),
  );
  const cells = $derived(calendarCells(month));
  const selectedEvents = $derived(
    sortEvents(usable.filter((event) => eventDate(event) === selected)),
  );
  const allEvents = $derived(sortEvents(usable));

  function eventsOn(key) {
    return sortEvents(usable.filter((event) => eventDate(event) === key));
  }

  function shift(direction) {
    month = new Date(month.getFullYear(), month.getMonth() + direction, 1);
    selected = `${month.getFullYear()}-${String(month.getMonth() + 1).padStart(2, '0')}-01`;
  }

  function goToday() {
    selected = TODAY;
    month = new Date(today.getFullYear(), today.getMonth(), 1);
  }

  function chooseDay(key) {
    selected = key;
    const date = parseDate(key);
    if (date.getMonth() !== month.getMonth() || date.getFullYear() !== month.getFullYear()) {
      month = new Date(date.getFullYear(), date.getMonth(), 1);
    }
  }
</script>

<div class="heading">
  <div>
    <div class="eyebrow">Моё пространство / Календарь</div>
    <h1>Календарь</h1>
    <p>Все личные и совместные планы в одном месте.</p>
  </div>
  <div class="seg">
    <button class:active={view === 'month'} type="button" onclick={() => (view = 'month')}>Месяц</button>
    <button class:active={view === 'list'} type="button" onclick={() => (view = 'list')}>Список</button>
  </div>
</div>

<div style="margin-bottom:15px">
  <Chips {circles} {filter} {onfilter} />
</div>

{#if view === 'month'}
  <div class="calgrid">
    <section class="panel calendar">
      <div class="cal-head">
        <div class="month-nav">
          <button class="iconbtn" type="button" aria-label="Предыдущий месяц" onclick={() => shift(-1)}>
            <Icon name="left" />
          </button>
          <h2 class="section-title">{monthLabel(month)}</h2>
          <button class="iconbtn" type="button" aria-label="Следующий месяц" onclick={() => shift(1)}>
            <Icon name="right" />
          </button>
        </div>
        <button class="btn small" type="button" onclick={goToday}>Сегодня</button>
      </div>
      <div class="cal-days">
        {#each WEEKDAYS as weekday}
          <div class="weekday">{weekday}</div>
        {/each}
        {#each cells as cell}
          {@const dayEvents = eventsOn(cell.key)}
          <div
            class="day"
            class:out={cell.out}
            class:selected={cell.key === selected}
            class:today={cell.key === TODAY}
            role="button"
            tabindex="0"
            onclick={() => chooseDay(cell.key)}
            onkeydown={(e) => (e.key === 'Enter' || e.key === ' ') && chooseDay(cell.key)}
          >
            <span class="num">{cell.date.getDate()}</span>
            {#each dayEvents.slice(0, 3) as event}
              <button
                class="cal-event"
                type="button"
                style={`--c:${event.circle?.color || '#9b9ba8'}`}
                onclick={(e) => {
                  e.stopPropagation();
                  onopen(event);
                }}
              >
                {eventTime(event) ? `${eventTime(event)} ` : ''}{event.title}
              </button>
            {/each}
            {#if dayEvents.length > 3}
              <small class="muted">+{dayEvents.length - 3}</small>
            {/if}
          </div>
        {/each}
      </div>
    </section>

    <aside class="panel pad">
      <div class="section-head">
        <h2 class="section-title">{caps(fullDate(selected))}</h2>
      </div>
      {#each selectedEvents as event}
        <EventRow {event} {onopen} />
      {:else}
        <div class="empty">На этот день ничего не запланировано</div>
      {/each}
      <button class="btn primary small" type="button" onclick={() => oncreate(selected)}>
        <Icon name="plus" size={15} /> Добавить событие
      </button>
    </aside>
  </div>
{:else}
  <section class="panel pad">
    <div class="section-head"><h2 class="section-title">Все события</h2></div>
    {#each allEvents as event}
      <EventRow {event} {onopen} />
    {:else}
      <div class="empty">Нет событий</div>
    {/each}
  </section>
{/if}
