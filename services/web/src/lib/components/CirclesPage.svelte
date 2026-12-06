<script>
  import Icon from '#lib/components/Icon.svelte';
  import { initials, personName } from '#lib/utils/format.js';

  let { circles = [], me, onopen, onedit, oncreate } = $props();

  const owner = $derived(
    me?.user ? [{ name: personName(me.user), owner: true }] : [],
  );
</script>

<div class="heading">
  <div>
    <div class="eyebrow">Моё пространство / Круги</div>
    <h1>Мои круги</h1>
    <p>Люди, с которыми хочется проводить время.</p>
  </div>
  <button class="btn primary" type="button" onclick={oncreate}>
    <Icon name="plus" size={17} /> Новый круг
  </button>
</div>

<div class="list-grid">
  {#each circles as circle}
    <section class="panel event-card">
      <div class="event-cover" style={`--c:${circle.color};height:75px`}>{circle.emoji}</div>
      <h3>{circle.name}</h3>
      <div class="sub">{circle.eventCount} событий · {circle.ideaCount} идей</div>
      <div class="faces">
        {#each owner as person}
          <span class="avatar">{initials(person.name)}</span>
        {/each}
      </div>
      <div class="actions">
        <button class="btn small" type="button" onclick={() => onopen(circle)}>Открыть</button>
        <button class="btn small" type="button" onclick={() => onedit(circle)}>
          <Icon name="edit" size={15} /> Изменить
        </button>
      </div>
    </section>
  {:else}
    <div class="empty">Создайте первый круг</div>
  {/each}
</div>
