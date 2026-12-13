// Native disclosures and normal links also work with JavaScript disabled.
(() => {
  for (const sample of document.querySelectorAll('[data-sample]')) {
    const worked = sample.querySelector('.try-work');
    const store = sample.querySelector('[data-practised]');
    const practised = () => {
      if (store && store.href !== store.dataset.practised) store.href = store.dataset.practised;
    };
    worked.addEventListener('toggle', () => { if (worked.open) practised(); });

    const oven = sample.querySelector('[data-oven]');
    if (oven) {
      const slider = oven.querySelector('input');
      const update = () => {
        const count = slider.valueAsNumber;
        oven.querySelector('[data-pies]').value = count;
        oven.querySelector('[data-bread]').value = (24 - count * 4) / 2;
      };
      slider.addEventListener('input', update);
      update();
      slider.hidden = false;
      continue;
    }
    const options = sample.querySelector('[data-choices]');
    const feedback = sample.querySelector('[role=status]');
    const correct = Number(options.dataset.answer);
    const buttons = JSON.parse(options.dataset.choices).map((choice, i) => {
      const button = document.createElement('button');
      button.type = 'button';
      button.setAttribute('aria-pressed', 'false');
      const value = document.createElement('bdi');
      value.dir = options.dataset.dir;
      value.textContent = choice;
      button.append(value);
      button.addEventListener('click', () => {
        const pass = i === correct;
        for (const item of buttons) {
          item.setAttribute('aria-pressed', String(item === button));
          item.removeAttribute('data-result');
        }
        const result = pass ? 'correct' : 'retry';
        button.dataset.result = result;
        feedback.dataset.result = result;
        feedback.textContent = pass ? options.dataset.pass : options.dataset.retry;
        worked.open = pass;
        practised();
      });
      options.append(button);
      return button;
    });
    options.hidden = false;
  }
})();

