<script>
  import { onMount } from 'svelte';
  import '../app.css';
  import { bootstrap } from '#lib/stores/app.js';

  onMount(() => {
    bootstrap();
  });
</script>

<slot />
