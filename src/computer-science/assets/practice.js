document.querySelectorAll('[data-practice]').forEach((exercise) => {
  const feedback = exercise.querySelector('[role="status"]');
  const reset = exercise.querySelector('[data-reset]');
  const solution = exercise.querySelector('.practice-solution');
  const choices = Array.from(exercise.querySelectorAll('.practice-options > li'));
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
        solution.open = true;
      } else {
        const hint = exercise.querySelector(`template[data-hint="${index}"]`) || exercise.querySelector('template[data-hint]');
        feedback.append(document.createElement('br'), hint.content.cloneNode(true));
      }
      feedback.dataset.result = button.dataset.result;
      reset.hidden = false;
    });
    return button;
  });
  reset.addEventListener('click', () => {
    for (const button of buttons) {
      button.setAttribute('aria-pressed', 'false');
      delete button.dataset.result;
    }
    feedback.replaceChildren();
    delete feedback.dataset.result;
    reset.hidden = true;
    solution.open = false;
    buttons[0].focus();
  });
});
