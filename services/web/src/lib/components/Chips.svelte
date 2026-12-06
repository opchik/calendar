<script>
  let { circles = [], filter = 'all', onfilter } = $props();
</script>

<div class="chips">
  <button class="chip" class:active={filter === 'all'} type="button" onclick={() => onfilter('all')}>
    Все
  </button>
  {#each circles as circle}
    <button
      class="chip"
      class:active={filter === circle.id}
      type="button"
      onclick={() => onfilter(circle.id)}
    >
      <span class="dot" style={`--c:${circle.color}`}></span>{circle.name}
    </button>
  {/each}
</div>
