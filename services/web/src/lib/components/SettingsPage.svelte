<script>
  import Icon from '#lib/components/Icon.svelte';
  import { personName } from '#lib/utils/format.js';

  let { me, onsave, onlogout } = $props();

  const form = $state({
    firstName: me?.user?.firstName ?? '',
    lastName: me?.user?.lastName ?? '',
    timezone: me?.timezone ?? 'Europe/Moscow',
    theme: me?.theme ?? 'system',
    remindersEnabled: me?.remindersEnabled ?? true,
  });
  let busy = $state(false);

  async function saveProfile(event) {
    event.preventDefault();
    busy = true;
    try {
      await onsave({
        firstName: form.firstName.trim() || null,
        lastName: form.lastName.trim() || null,
        timezone: form.timezone,
      });
    } finally {
      busy = false;
    }
  }

  async function setTheme(theme) {
    form.theme = theme;
    await onsave({ theme });
  }

  async function toggleReminders() {
    form.remindersEnabled = !form.remindersEnabled;
    await onsave({ remindersEnabled: form.remindersEnabled });
  }
</script>

<div class="heading">
  <div>
    <div class="eyebrow">Моё пространство / Настройки</div>
    <h1>Настройки</h1>
    <p>Ваше личное пространство.</p>
  </div>
</div>

<section class="panel pad" style="max-width:650px">
  <div class="section-head"><h2 class="section-title">Профиль</h2></div>
  <form class="form" onsubmit={saveProfile}>
    <div class="formrow">
      <div class="field">
        <label for="profile-first">Имя</label>
        <input id="profile-first" bind:value={form.firstName} maxlength="128" placeholder="Имя" />
      </div>
      <div class="field">
        <label for="profile-last">Фамилия</label>
        <input id="profile-last" bind:value={form.lastName} maxlength="128" placeholder="Фамилия" />
      </div>
    </div>
    <div class="field">
      <label for="profile-tz">Часовой пояс</label>
      <input id="profile-tz" bind:value={form.timezone} maxlength="64" placeholder="Europe/Moscow" />
    </div>
    <div class="sub">Вошли как {personName(me?.user)}</div>
    <div><button class="btn primary" type="submit" disabled={busy}>Сохранить</button></div>
  </form>

  <hr class="divider" />
  <div class="section-head"><h2 class="section-title">Оформление и уведомления</h2></div>

  <div class="settingsrow">
    <div>
      <b>Тёмная тема</b>
      <div class="sub">Оформление интерфейса</div>
    </div>
    <button
      class="switch"
      class:on={form.theme === 'dark'}
      type="button"
      aria-label="Тёмная тема"
      aria-pressed={form.theme === 'dark'}
      onclick={() => setTheme(form.theme === 'dark' ? 'light' : 'dark')}
    >
      <span></span>
    </button>
  </div>

  <div class="settingsrow">
    <div>
      <b>Напоминания</b>
      <div class="sub">Сообщение в Telegram перед событием</div>
    </div>
    <button
      class="switch"
      class:on={form.remindersEnabled}
      type="button"
      aria-label="Напоминания"
      aria-pressed={form.remindersEnabled}
      onclick={toggleReminders}
    >
      <span></span>
    </button>
  </div>

  <hr class="divider" />
  <button class="btn danger" type="button" onclick={onlogout}>
    <Icon name="logout" size={16} /> Выйти
  </button>
</section>
