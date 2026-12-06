<script>
  import { TODAY, WEEKDAYS, calendarCells, eventDate, parseDate } from '#lib/utils/format.js';

  let { events = [], selected = TODAY, onselect } = $props();

  const base = $derived(parseDate(TODAY));
  const cells = $derived(calendarCells(base));
  const marked = $derived(new Set(events.map((event) => eventDate(event)).filter(Boolean)));
  const monthName = $derived(
    base.toLocaleDateString('ru-RU', { month: 'long', year: 'numeric' }),
  );
</script>

<div class="mini-month">
  {#each WEEKDAYS as weekday}
    <div class="weekday">{weekday}</div>
  {/each}
  {#each cells as cell}
    <button
      class="mini-day"
      class:today={cell.key === TODAY}
      class:out={cell.out}
      class:marked={marked.has(cell.key)}
      class:selected={cell.key === selected}
      type="button"
      onclick={() => onselect(cell.key)}
    >
      {cell.date.getDate()}
    </button>
  {/each}
</div>
