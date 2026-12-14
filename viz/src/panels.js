// Builds the parts of the panels that depend on the ship: the ship and variant switches, the
// specification list, the pose controls and the row of camera views.

export function el(tag, props = {}, ...children) {
  const e = Object.assign(document.createElement(tag), props);
  e.append(...children);
  return e;
}

/** A segmented control: items are [key, label]. */
export function buildSegment(box, items, selected, onPick) {
  box.replaceChildren(...items.map(([key, label]) => {
    const b = el('button', { textContent: label });
    b.dataset.key = key;
    b.classList.toggle('on', key === selected);
    b.addEventListener('click', () => onPick(key));
    return b;
  }));
}

/** The specification list: the rows that differ between variants, a rule, then the shared rows. */
export function buildSpecs(dl, own, common) {
  const row = ([k, v], diff) => [el('dt', { textContent: k }), el('dd', { textContent: v, className: diff ? 'diff' : '' })];
  dl.replaceChildren(...own.flatMap((r) => row(r, true)), el('div', { className: 'rule' }), ...common.flatMap((r) => row(r, false)));
}

/** One section per control group, one slider per control. values: node -> degrees. */
export function buildControls(box, controls, values, onChange) {
  const groups = new Map();
  for (const c of controls) groups.set(c.group, [...(groups.get(c.group) ?? []), c]);
  box.replaceChildren(...[...groups].map(([group, list]) => el('section', {}, el('h2', { textContent: group }),
    ...list.map((c) => {
      const input = el('input', { type: 'range', min: c.min, max: c.max, step: 1, value: values[c.node] ?? c.rest });
      input.setAttribute('aria-label', `${group}: ${c.label}`);
      input.addEventListener('input', () => onChange(c.node, parseFloat(input.value)));
      return el('div', { className: 'row' }, el('label', { textContent: c.label }), input,
        el('span', { className: 'val', id: 'ctl-val-' + c.node }));
    }))));
}

export function buildViews(nav, views, onPick) {
  nav.replaceChildren(...views.map((view) => {
    const b = el('button', { textContent: view.name });
    b.addEventListener('click', () => onPick(view));
    return b;
  }));
}
