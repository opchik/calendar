<script>
  import Icon from '#lib/components/Icon.svelte';
  import Chips from '#lib/components/Chips.svelte';
  import EventRow from '#lib/components/EventRow.svelte';
  import MiniMonth from '#lib/components/MiniMonth.svelte';
  import {
    TODAY,
    caps,
    eventDate,
    eventStatus,
    fullDate,
    sortEvents,
    MONTHS,
    parseDate,
  } from '#lib/utils/format.js';

  let {
    me,
    events = [],
    ideas = [],
    circles = [],
    inbox = { items: [], pendingCount: 0 },
    filter = 'all',
    onfilter,
    onopen,
    ongo,
    oncreate,
    onnewcircle,
    onnewidea,
    onnewpoll,
    onopencircle,
    onplanidea,
    onlike,
    ondate,
  } = $props();

  const name = $derived(me?.user?.firstName || me?.user?.username || 'друг');
  const usable = $derived(
    events.filter((event) => !['declined', 'pending'].includes(eventStatus(event))),
  );
  const filtered = $derived(
    usable.filter((event) => filter === 'all' || event.circle?.id === filter),
  );
  const upcoming = $derived(
    sortEvents(filtered.filter((event) => eventDate(event) && eventDate(event) >= TODAY)).slice(0, 6),
  );
  const polls = $derived(filtered.filter((event) => !eventDate(event) && event.poll?.options?.length));
  const invite = $derived(
    inbox.items.find((item) => ['invite', 'poll'].includes(item.type) && item.status === 'pending'),
  );
  const todayDate = $derived(parseDate(TODAY));

  function circleEvents(circle) {
    return usable.filter(
      (event) =>
        event.circle?.id === circle.id && eventDate(event) && eventDate(event) >= TODAY,
    ).length;
  }

  function ideaCircle(idea) {
    return idea.circle?.name || 'Личное';
  }
</script>

<div class="heading">
  <div>
    <div class="eyebrow">{caps(fullDate(TODAY))}</div>
    <h1>Привет, {name}!</h1>
    <p>Самое время запланировать что-то хорошее.</p>
  </div>
</div>

<div class="homegrid">
  <div class="stack">
    {#if invite}
      <div class="hero">
        <div>
          <div class="eyebrow">НОВОЕ ПРИГЛАШЕНИЕ</div>
          <h2>{invite.eventTitle} {invite.eventEmoji}</h2>
          <p>
            {invite.actor ? [invite.actor.firstName, invite.actor.lastName].filter(Boolean).join(' ') || invite.actor.username : 'Друг'}
            приглашает вас
          </p>
        </div>
        <button class="btn" type="button" onclick={() => onopen(invite.eventId)}>
          Посмотреть <Icon name="arrow" size={17} />
        </button>
      </div>
    {:else}
      <div class="hero">
        <div>
          <div class="eyebrow">ВМЕСТЕ ЛУЧШЕ</div>
          <h2>Планы объединяют.</h2>
          <p>Предложите близким что-нибудь интересное.</p>
        </div>
        <button class="btn" type="button" onclick={oncreate}>
          Создать план <Icon name="arrow" size={17} />
        </button>
      </div>
    {/if}

    <section class="panel pad">
      <div class="section-head">
        <h2 class="section-title">Ближайшие события</h2>
        <button class="link" type="button" onclick={() => ongo('calendar')}>В календарь →</button>
      </div>
      <Chips {circles} {filter} {onfilter} />
      <div style="margin-top:7px">
        {#each upcoming as event}
          <EventRow {event} {onopen} />
        {:else}
          <div class="empty">Нет ближайших событий. Создайте новый план!</div>
        {/each}
      </div>
    </section>

    <section class="panel pad">
      <div class="section-head">
        <h2 class="section-title">Выбираем дату</h2>
        <button class="link" type="button" onclick={onnewpoll}>+ Голосование</button>
      </div>
      {#each polls as event}
        <EventRow {event} {onopen} />
      {:else}
        <div class="empty">Нет активных голосований</div>
      {/each}
    </section>
  </div>

  <div class="stack">
    <section class="panel pad">
      <div class="section-head">
        <h2 class="section-title">{caps(todayDate.toLocaleDateString('ru-RU', { month: 'long', year: 'numeric' }))}</h2>
        <button class="link" type="button" onclick={() => ongo('calendar')}><Icon name="right" size={16} /></button>
      </div>
      <MiniMonth events={usable} selected={TODAY} onselect={ondate} />
    </section>

    <section class="panel pad">
      <div class="section-head">
        <h2 class="section-title">Ваши круги</h2>
        <button class="link" type="button" onclick={() => ongo('circles')}>Все →</button>
      </div>
      <div class="circle-grid">
        {#each circles.slice(0, 5) as circle}
          <button class="circle-card" type="button" onclick={() => onopencircle(circle)}>
            <span class="circle-symbol" style={`--c:${circle.color}`}>{circle.emoji}</span>
            <b>{circle.name}</b>
            <small>{circleEvents(circle)} событий</small>
          </button>
        {/each}
        <button class="circle-card" type="button" onclick={onnewcircle}>
          <span class="circle-symbol" style="--c:#9999ac">+</span>
          <b>Новый круг</b>
          <small>Добавить категорию</small>
        </button>
      </div>
    </section>

    <section class="panel pad">
      <div class="section-head">
        <h2 class="section-title">Хотим сделать</h2>
        <button class="link" type="button" onclick={() => ongo('ideas')}>Все →</button>
      </div>
      {#each ideas.slice(0, 3) as idea}
        <div class="idea-card">
          <span class="idea-icon">{idea.emoji}</span>
          <div class="grow">
            <b>{idea.title}</b>
            <div class="sub">{idea.note || ideaCircle(idea)}</div>
          </div>
          <button
            class="chip"
            class:active={idea.likedByMe}
            type="button"
            aria-label="Поддержать идею"
            onclick={() => onlike(idea)}
          >
            ♡ {idea.likeCount}
          </button>
        </div>
      {:else}
        <div class="empty">Добавьте идею</div>
      {/each}
    </section>
  </div>
</div>
