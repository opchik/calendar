<script>
  import { initials } from '#lib/utils/format.js';

  let { people = [] } = $props();
  const visible = $derived(people.slice(0, 4));
  const rest = $derived(Math.max(0, people.length - visible.length));
</script>

<div class="faces" title={people.map((person) => person.name).join(', ')}>
  {#each visible as person}
    <span class="avatar">{initials(person.name)}</span>
  {/each}
  {#if rest > 0}<span class="avatar">+{rest}</span>{/if}
</div>
