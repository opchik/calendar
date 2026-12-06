<script>
  import Modal from '#lib/components/Modal.svelte';
  import { saveIdea, showError, showToast } from '#lib/stores/app.js';

  let { circles = [], idea = null, onclose, onsaved } = $props();

  const form = $state({
    title: idea?.title ?? '',
    circleId: idea?.circle?.id ?? '',
    emoji: idea?.emoji ?? '✨',
    note: idea?.note ?? '',
  });
  let busy = $state(false);

  async function submit() {
    if (!form.title.trim()) return;
    busy = true;
    try {
      const saved = await saveIdea(idea?.id ?? null, {
        title: form.title.trim(),
        note: form.note.trim() || null,
        emoji: form.emoji.trim() || '✨',
        circleId: form.circleId || null,
      });
      showToast(idea ? 'Идея обновлена' : 'Идея добавлена');
      onsaved?.(saved);
    } catch (error) {
      showError(error.message);
    } finally {
      busy = false;
    }
  }
</script>

<Modal title={idea ? 'Изменить идею' : 'Новая идея'} {onclose}>
  <form
    class="form"
    onsubmit={(e) => {
      e.preventDefault();
      submit();
    }}
  >
    <div class="field">
      <label for="idea-title">Что хотим сделать?</label>
      <input
        id="idea-title"
        bind:value={form.title}
        maxlength="120"
        placeholder="Например, устроить пикник"
        required
      />
    </div>
    <div class="formrow">
      <div class="field">
        <label for="idea-circle">Круг</label>
        <select id="idea-circle" bind:value={form.circleId}>
          <option value="">Личное</option>
          {#each circles as circle}
            <option value={circle.id}>{circle.emoji} {circle.name}</option>
          {/each}
        </select>
      </div>
      <div class="field">
        <label for="idea-emoji">Значок</label>
        <input id="idea-emoji" bind:value={form.emoji} maxlength="12" />
      </div>
    </div>
    <div class="field">
      <label for="idea-note">Когда примерно?</label>
      <input id="idea-note" bind:value={form.note} maxlength="300" placeholder="Весной, на выходных…" />
    </div>
    <div class="form-actions">
      <button type="button" class="btn" onclick={onclose}>Отмена</button>
      <button type="submit" class="btn primary" disabled={busy}>
        {idea ? 'Сохранить' : 'Добавить идею'}
      </button>
    </div>
  </form>
</Modal>
