<script>
  import { onMount } from 'svelte';
  import Icon from '#lib/components/Icon.svelte';

  let { title, onclose, children } = $props();

  onMount(() => {
    const previous = document.body.style.overflow;
    document.body.style.overflow = 'hidden';
    return () => {
      document.body.style.overflow = previous;
    };
  });

  function onkeydown(event) {
    if (event.key === 'Escape') onclose();
  }
</script>

<svelte:window {onkeydown} />

<div
  class="overlay"
  role="presentation"
  onclick={(event) => event.target === event.currentTarget && onclose()}
>
  <section class="drawer" role="dialog" aria-modal="true" aria-label={title}>
    <div class="modal-head">
      <h2>{title}</h2>
      <button class="iconbtn" type="button" aria-label="Закрыть" onclick={onclose}>
        <Icon name="close" />
      </button>
    </div>
    {@render children()}
  </section>
</div>
