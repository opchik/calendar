<script>
  import Modal from '#lib/components/Modal.svelte';
  import Icon from '#lib/components/Icon.svelte';
  import { removeCircle, saveCircle, showError, showToast } from '#lib/stores/app.js';

  let { circle = null, onclose, onsaved, ondeleted } = $props();

  const form = $state({
    name: circle?.name ?? '',
    emoji: circle?.emoji ?? '👥',
    color: circle?.color ?? '#8c72dd',
  });
  let busy = $state(false);

  async function submit() {
    if (!form.name.trim()) return;
    busy = true;
    try {
      const saved = await saveCircle(circle?.id ?? null, {
        name: form.name.trim(),
        emoji: form.emoji.trim() || '👥',
        color: form.color,
      });
      showToast('Круг сохранён');
      onsaved?.(saved);
    } catch (error) {
      showError(error.message);
    } finally {
      busy = false;
    }
  }

  async function remove() {
    if (!window.confirm('Удалить круг? Его события останутся личными.')) return;
    busy = true;
    try {
      await removeCircle(circle.id);
      showToast('Круг удалён');
      ondeleted?.();
    } catch (error) {
      showError(error.message);
    } finally {
      busy = false;
    }
  }
</script>

<Modal title={circle ? 'Изменить круг' : 'Новый круг'} {onclose}>
  <form
    class="form"
    onsubmit={(e) => {
      e.preventDefault();
      submit();
    }}
  >
    <div class="field">
      <label for="circle-name">Название</label>
      <input
        id="circle-name"
        bind:value={form.name}
        maxlength="50"
        placeholder="Например, друзья из университета"
        required
      />
    </div>
    <div class="formrow">
      <div class="field">
        <label for="circle-emoji">Значок</label>
        <input id="circle-emoji" bind:value={form.emoji} maxlength="12" />
      </div>
      <div class="field">
        <label for="circle-color">Цвет</label>
        <input id="circle-color" type="color" bind:value={form.color} />
      </div>
    </div>
    <p class="muted">
      Круг — это личная категория для событий и идей. Участники подключаются к конкретным планам.
    </p>
    <div class="form-actions">
      {#if circle}
        <button class="btn danger" type="button" onclick={remove} disabled={busy}>
          <Icon name="trash" size={16} /> Удалить
        </button>
      {/if}
      <button class="btn primary" type="submit" disabled={busy}>Сохранить</button>
    </div>
  </form>
</Modal>
