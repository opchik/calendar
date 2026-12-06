<script>
  import { onMount } from 'svelte';
  import Modal from '#lib/components/Modal.svelte';
  import Icon from '#lib/components/Icon.svelte';
  import { api } from '#lib/api.js';
  import { shareLink } from '#lib/telegram.js';
  import {
    addTask,
    finalizePoll,
    removeEvent,
    removeTask,
    rsvpEvent,
    showError,
    showToast,
    toggleTask,
    votePoll,
  } from '#lib/stores/app.js';
  import {
    dateKey,
    eventDate,
    eventEndTime,
    eventStatus,
    eventTime,
    fullDate,
    initials,
    personName,
    statusLabels,
  } from '#lib/utils/format.js';

  let { event, onclose, onedit } = $props();

  let comments = $state([]);
  let commentText = $state('');
  let taskText = $state('');
  let busy = $state(false);

  const date = $derived(eventDate(event));
  const time = $derived(eventTime(event));
  const end = $derived(eventEndTime(event));
  const color = $derived(event.circle?.color || '#9b9ba8');
  const status = $derived(eventStatus(event));
  const doneTasks = $derived(event.tasks.filter((task) => task.done).length);
  const selectedOptions = $derived(
    new Set(event.poll?.options.filter((option) => option.mine).map((option) => option.id) || []),
  );
  const maxVotes = $derived(
    Math.max(1, ...(event.poll?.options.map((option) => option.voteCount) || [1])),
  );

  async function loadComments() {
    try {
      const data = await api.comments(event.id);
      comments = data.comments;
    } catch (error) {
      showError(error.message);
    }
  }

  onMount(loadComments);

  async function react(next) {
    if (busy) return;
    busy = true;
    try {
      await rsvpEvent(event.id, next);
      showToast('Ответ сохранён');
    } catch (error) {
      showError(error.message);
    } finally {
      busy = false;
    }
  }

  async function submitTask() {
    if (!taskText.trim()) return;
    try {
      await addTask(event.id, taskText.trim());
      taskText = '';
    } catch (error) {
      showError(error.message);
    }
  }

  async function toggleTaskDone(task) {
    try {
      await toggleTask(event.id, task.id, !task.done);
    } catch (error) {
      showError(error.message);
    }
  }

  async function deleteTask(task) {
    try {
      await removeTask(event.id, task.id);
    } catch (error) {
      showError(error.message);
    }
  }

  async function submitComment() {
    if (!commentText.trim()) return;
    try {
      await api.addComment(event.id, commentText.trim());
      commentText = '';
      await loadComments();
    } catch (error) {
      showError(error.message);
    }
  }

  async function deleteComment(comment) {
    try {
      await api.deleteComment(event.id, comment.id);
      await loadComments();
    } catch (error) {
      showError(error.message);
    }
  }

  function toggleVote(optionId, checked) {
    const next = new Set(selectedOptions);
    if (checked) next.add(optionId);
    else next.delete(optionId);
    votePoll(event.id, [...next]).catch((error) => showError(error.message));
  }

  async function finalize(optionId) {
    try {
      await finalizePoll(event.id, optionId);
      showToast('Дата утверждена');
    } catch (error) {
      showError(error.message);
    }
  }

  async function remove() {
    if (!window.confirm('Удалить событие?')) return;
    try {
      await removeEvent(event.id);
      showToast('Событие удалено');
    } catch (error) {
      showError(error.message);
    }
  }

  async function share() {
    const text = `${event.emoji} ${event.title}\n${date ? fullDate(date) : 'Дата не выбрана'}${
      time ? ` · ${time}` : ''
    }${event.locationText ? `\n${event.locationText}` : ''}\n${event.description || ''}`.trim();
    try {
      await shareLink(event.shareUrl, text);
      showToast('Ссылка на приглашение скопирована');
    } catch {
      showToast('Не удалось поделиться');
    }
  }
</script>

<Modal title="Событие" {onclose}>
  <div class="detail">
    <div class="detail-cover" style={`--c:${color}`}>{event.emoji}</div>
    <div class="eyebrow">
      <span class="dot" style={`--c:${color}`}></span>
      {event.circle?.name || 'Личное'}
      {#if !event.isOwner}
        · Приглашение от {personName(event.owner)}
      {/if}
    </div>
    <h2>{event.title}</h2>

    <div class="detail-line">
      <Icon name="calendar" />
      {date ? fullDate(date) : 'Дата пока не выбрана'}
    </div>
    {#if time}
      <div class="detail-line">
        <Icon name="clock" />
        {time}{end ? ` – ${end}` : ''}
      </div>
    {/if}
    {#if event.locationText || event.locationUrl}
      <div class="detail-line">
        <Icon name="pin" />
        {#if event.locationUrl}
          <a href={event.locationUrl} target="_blank" rel="noreferrer">
            {event.locationText || event.locationUrl}
          </a>
        {:else}
          {event.locationText}
        {/if}
      </div>
    {/if}
    {#if event.description}<p class="detail-text">{event.description}</p>{/if}

    <div class="rsvp">
      {#if event.isOwner}
        <button class="btn small" type="button" onclick={() => onedit(event)}>
          <Icon name="edit" size={16} /> Изменить
        </button>
      {:else}
        {#each [['going', 'Иду'], ['maybe', 'Пока не знаю'], ['declined', 'Не смогу']] as [value, label]}
          <button
            class="btn small"
            class:active={status === value}
            type="button"
            onclick={() => react(value)}
          >
            {label}
          </button>
        {/each}
      {/if}
      <button class="btn small" type="button" onclick={share}>
        <Icon name="share" size={16} /> Поделиться
      </button>
    </div>

    <hr class="divider" />
    <div class="section-head"><h2 class="section-title">Участники</h2></div>
    <div class="people">
      {#each event.participants as participant}
        <span class="chip">
          <span class="avatar mini">{initials(personName(participant.user))}</span>
          {personName(participant.user)}
          <span class="muted">{statusLabels[participant.status] || ''}</span>
        </span>
      {/each}
    </div>

    {#if event.poll?.options?.length}
      <hr class="divider" />
      <div class="section-head">
        <h2 class="section-title">Голосование за дату</h2>
        <span class="muted">{event.poll.totalVotes} голосов</span>
      </div>
      <div class="sub">Отметьте все подходящие варианты.</div>
      <div class="vote">
        {#each event.poll.options as option}
          <div class="vote-option">
            <input
              type="checkbox"
              aria-label={`Голос за ${fullDate(dateKey(option.startsAt))}`}
              checked={option.mine}
              onchange={(e) => toggleVote(option.id, e.currentTarget.checked)}
            />
            <div class="grow">
              <b>{fullDate(dateKey(option.startsAt))}</b>
              {#if option.isFinal}<span class="badge">утверждено</span>{/if}
              <div class="bar">
                <span style={`width:${(option.voteCount / maxVotes) * 100}%`}></span>
              </div>
            </div>
            <span class="muted">{option.voteCount}</span>
            {#if event.isOwner && !option.isFinal}
              <button class="btn small" type="button" onclick={() => finalize(option.id)}>
                Выбрать
              </button>
            {/if}
          </div>
        {/each}
      </div>
    {/if}

    <hr class="divider" />
    <div class="section-head">
      <h2 class="section-title">Подготовка</h2>
      <span class="muted">{doneTasks}/{event.tasks.length}</span>
    </div>
    {#each event.tasks as task}
      <div class="task" class:done={task.done}>
        <input
          type="checkbox"
          aria-label={task.title}
          checked={task.done}
          onchange={() => toggleTaskDone(task)}
        />
        <span class="grow">{task.title}</span>
        <button type="button" class="iconbtn tiny" aria-label="Удалить задачу" onclick={() => deleteTask(task)}>
          <Icon name="trash" size={15} />
        </button>
      </div>
    {:else}
      <div class="sub">Пока нет задач</div>
    {/each}
    <form
      class="inlineform"
      onsubmit={(e) => {
        e.preventDefault();
        submitTask();
      }}
    >
      <input bind:value={taskText} placeholder="Добавить задачу" maxlength="200" />
      <button class="btn small" type="submit" aria-label="Добавить задачу">
        <Icon name="plus" size={16} />
      </button>
    </form>

    <hr class="divider" />
    <div class="section-head"><h2 class="section-title">Обсуждение</h2></div>
    {#each comments as comment}
      <div class="comment">
        <span class="avatar">{initials(personName(comment.user))}</span>
        <div class="grow">
          <b>{personName(comment.user)}</b>
          <p>{comment.text}</p>
        </div>
        {#if comment.isMine || event.isOwner}
          <button
            type="button"
            class="iconbtn tiny"
            aria-label="Удалить комментарий"
            onclick={() => deleteComment(comment)}
          >
            <Icon name="trash" size={14} />
          </button>
        {/if}
      </div>
    {:else}
      <div class="sub">Начните обсуждение</div>
    {/each}
    <form
      class="inlineform"
      onsubmit={(e) => {
        e.preventDefault();
        submitComment();
      }}
    >
      <input bind:value={commentText} placeholder="Написать комментарий" maxlength="1000" />
      <button class="btn small primary" type="submit" aria-label="Отправить">
        <Icon name="arrow" size={16} />
      </button>
    </form>

    {#if event.isOwner}
      <hr class="divider" />
      <button class="btn small danger" type="button" onclick={remove}>
        <Icon name="trash" size={16} /> Удалить событие
      </button>
    {/if}
  </div>
</Modal>
