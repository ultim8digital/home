// Keep bookmarks to the previous first exercise useful.
if (location.hash === '#practice-v-stack') location.replace('#practice-next-bits');

function setupBitBoard(board, onEdit) {
  const initial = Number(board.dataset.bits);
  const weights = [8, 4, 2, 1];
  const tiles = weights.map((weight) => {
    const tile = document.createElement('button');
    tile.type = 'button';
    tile.setAttribute('role', 'switch');
    tile.textContent = weight;
    const track = document.createElement('span');
    track.setAttribute('aria-hidden', 'true');
    tile.append(track);
    tile.addEventListener('click', () => {
      draw(value ^ weight);
      onEdit();
    });
    return tile;
  });
  const reading = document.createElement('output');
  reading.setAttribute('aria-atomic', 'true');
  board.append(...tiles, reading);
  let value;
  function draw(number) {
    value = number;
    tiles.forEach((tile, index) => {
      const on = Boolean(number & weights[index]);
      tile.setAttribute('aria-checked', String(on));
      tile.lastElementChild.textContent = on ? '1' : '0';
    });
    const active = weights.filter((weight) => number & weight);
    reading.textContent = number.toString(2).padStart(4, '0') + '₂ = ' + (active.join(' + ') || '0');
  }
  draw(initial);
  board.hidden = false;
  return {
    draw,
    reset() {
      draw(initial);
      tiles[0].focus();
    }
  };
}

document.querySelectorAll('[data-practice]').forEach((exercise) => {
  const feedback = exercise.querySelector('[role="status"]');
  const reset = exercise.querySelector('[data-reset]');
  const solution = exercise.querySelector('.practice-solution');
  const choices = Array.from(exercise.querySelectorAll('.practice-options > li'));
  const board = exercise.querySelector('[data-bits]');
  const bits = board && setupBitBoard(board, () => {
    clearAnswer();
    reset.hidden = false;
  });
  const buttons = choices.map((item, index) => {
    const button = document.createElement('button');
    button.type = 'button';
    button.setAttribute('aria-pressed', 'false');
    button.append(...Array.from(item.childNodes));
    item.append(button);
    button.addEventListener('click', () => {
      for (const option of buttons) {
        option.setAttribute('aria-pressed', String(option === button));
        delete option.dataset.result;
      }
      const correct = index === Number(exercise.dataset.correctIndex);
      button.dataset.result = correct ? 'correct' : 'retry';
      feedback.replaceChildren();
      const title = document.createElement('strong');
      title.textContent = correct ? exercise.dataset.correct : exercise.dataset.retry;
      feedback.append(title);
      if (correct) {
        if (bits) bits.draw(Number(button.textContent));
        solution.open = true;
      } else {
        if (bits) solution.open = false;
        const hint = exercise.querySelector(`template[data-hint="${index}"]`) || exercise.querySelector('template[data-hint]');
        feedback.append(document.createElement('br'), hint.content.cloneNode(true));
      }
      feedback.dataset.result = button.dataset.result;
      reset.hidden = false;
    });
    return button;
  });
  function clearAnswer() {
    for (const button of buttons) {
      button.setAttribute('aria-pressed', 'false');
      delete button.dataset.result;
    }
    feedback.replaceChildren();
    delete feedback.dataset.result;
    solution.open = false;
  }
  reset.addEventListener('click', () => {
    clearAnswer();
    reset.hidden = true;
    if (bits) bits.reset();
    else buttons[0].focus();
  });
});
