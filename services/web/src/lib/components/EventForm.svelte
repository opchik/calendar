<script>
  import Modal from '#lib/components/Modal.svelte';
  import Icon from '#lib/components/Icon.svelte';
  import { saveEvent, showError, showToast, removeIdea } from '#lib/stores/app.js';
  import { TODAY, addDays, dateKey, timeKey } from '#lib/utils/format.js';

  let { event = null, circles = [], preset = {}, onclose, onsaved } = $props();

  const initialDate = preset.date ?? (event ? dateKey(event.startsAt) : TODAY);
  const form = $state({
    title: preset.title ?? event?.title ?? '',
    circleId: preset.circleId ?? event?.circle?.id ?? '',
    emoji: preset.emoji ?? event?.emoji ?? '✨',
    date: initialDate,
    time: event ? timeKey(event.startsAt) : '',
    end: event ? timeKey(event.endsAt) : '',
    location: event?.locationText ?? event?.locationUrl ?? '',
    description: preset.description ?? event?.description ?? '',
  });
  const pollDates = $state(
    event ? ['', '', ''] : [preset.date ? '' : addDays(TODAY, 2), '', ''],
  );
  let busy = $state(false);

  async function submit() {
    if (!form.title.trim()) return;
    if (form.time && form.end && form.end <= form.time) {
      showToast('Окончание должно быть позже начала');
      return;
    }

    const dates = [...new Set(pollDates.filter(Boolean))];
    if (dates.length === 1) {
      showToast('Укажите не менее двух дат для голосования');
      return;
    }

    const day = form.date || '';
    const startTime = form.time || '12:00';
    const startsAt = day ? new Date(`${day}T${startTime}:00`).toISOString() : null;
    let endsAt = null;
    if (day && form.end) {
      endsAt = new Date(`${day}T${form.end}:00`).toISOString();
    }

    if (!startsAt && dates.length < 2) {
      showToast('Укажите дату или предложите минимум два варианта');
      return;
    }

    const location = form.location.trim();
    const isLink = /^https?:\/\//i.test(location);
    const payload = {
      title: form.title.trim(),
      description: form.description.trim() || null,
      emoji: form.emoji.trim() || '✨',
      circleId: form.circleId || null,
      locationText: location && !isLink ? location : null,
      locationUrl: isLink ? location : null,
      privacy: form.circleId ? 'circle' : 'link',
    };

    if (startsAt || !event) payload.startsAt = startsAt;
    if (endsAt || !event) payload.endsAt = endsAt;
    if (!event) payload.pollOptions = dates.map((value) => new Date(`${value}T12:00:00`).toISOString());

    busy = true;
    try {
      const saved = await saveEvent(event?.id ?? null, payload);
      if (preset.ideaId) {
        await removeIdea(preset.ideaId);
      }
      showToast(event ? 'План сохранён' : 'План создан');
      onsaved?.(saved);
    } catch (error) {
      showError(error.message);
    } finally {
      busy = false;
    }
  }
</script>

<Modal title={event ? 'Редактировать событие' : preset.ideaId ? 'Запланировать идею' : 'Новый план'} {onclose}>
  <form
    class="form"
    onsubmit={(e) => {
      e.preventDefault();
      submit();
    }}
  >
    <div class="field">
      <label for="event-title">Название *</label>
      <input
        id="event-title"
        bind:value={form.title}
        maxlength="120"
        placeholder="Например, встреча с друзьями"
        required
      />
    </div>

    <div class="formrow">
      <div class="field">
        <label for="event-circle">Круг</label>
        <select id="event-circle" bind:value={form.circleId}>
          <option value="">Личное</option>
          {#each circles as circle}
            <option value={circle.id}>{circle.emoji} {circle.name}</option>
          {/each}
        </select>
      </div>
      <div class="field">
        <label for="event-emoji">Значок</label>
        <input id="event-emoji" bind:value={form.emoji} maxlength="12" />
      </div>
    </div>

    <div class="field">
      <label for="event-date">Дата (можно оставить пустой)</label>
      <input id="event-date" type="date" bind:value={form.date} />
    </div>

    <div class="formrow">
      <div class="field">
        <label for="event-time">Начало</label>
        <input id="event-time" type="time" bind:value={form.time} />
      </div>
      <div class="field">
        <label for="event-end">Окончание</label>
        <input id="event-end" type="time" bind:value={form.end} />
      </div>
    </div>

    <div class="field">
      <label for="event-location">Место или ссылка</label>
      <input
        id="event-location"
        bind:value={form.location}
        maxlength="500"
        placeholder="Где встречаемся?"
      />
    </div>

    <div class="field">
      <label for="event-description">Описание</label>
      <textarea
        id="event-description"
        bind:value={form.description}
        maxlength="4000"
        placeholder="Что нужно знать участникам?"
      ></textarea>
    </div>

    {#if !event}
      <details open={Boolean(preset.poll) || pollDates.some(Boolean)}>
        <summary>Предложить несколько дат</summary>
        <div class="field" style="margin-top:10px">
          <label for="poll-0">Варианты дат для голосования</label>
          {#each pollDates as _, index}
            <input
              id={`poll-${index}`}
              type="date"
              bind:value={pollDates[index]}
            />
          {/each}
        </div>
      </details>
    {/if}

    <div class="form-actions">
      <button type="button" class="btn" onclick={onclose}>Отмена</button>
      <button type="submit" class="btn primary" disabled={busy}>
        <Icon name="check" size={17} />
        {event ? 'Сохранить' : 'Создать план'}
      </button>
    </div>
  </form>
</Modal>
