'use strict';

const get = id => document.getElementById(id);
const file = (row, plain = false) => (plain ? '无字/' : '带英文/') + encodeURIComponent(row.key) + '.svg';
const item = (tag, text, className = '') => {
  const el = document.createElement(tag);
  el.textContent = text;
  if (className) el.className = className;
  return el;
};

function describe(row) {
  const title = item('h2', row.word);
  title.append(item('span', row.sense));
  const box = get('answer');
  box.replaceChildren(title, item('p', row.hint, 'hint'));
  if (row.note) box.append(item('p', row.note, 'note'));
  const examples = [row, ...(row.rest || [])];
  for (const pair of examples) {
    const en = item('p', pair.en, 'example');
    en.lang = 'en';
    box.append(en, item('p', pair.zh));
  }
  if (row.phrases) box.append(item('p', row.phrases.join('  ·  '), 'phrases'));
}

function gallery() {
  const { length } = words;
  const format = n => n.toLocaleString('zh-CN');
  const pageSize = 32;
  let results = words, page = 0, index = 0;
  get('intro').textContent = format(length) + ' 张联想图卡 · ' + new Set(words.filter(r => !r.skip).map(r => r.group)).size + ' 组练习';
  get('added').textContent = '补例句 ' + words.filter(r => r.route).length + ' 词';
  if (new URL(location.href).searchParams.get('show') === 'added') get('status').value = 'added';
  for (const name of new Set(words.map(row => row.stage))) {
    get('stage').add(new Option(name, name));
  }
  function draw() {
    const start = page * pageSize;
    const total = Math.ceil(results.length / pageSize);
    const batch = results.slice(start, start + pageSize);
    get('page').textContent = (total ? page + 1 : 0) + ' / ' + total;
    get('count').textContent = '共 ' + format(results.length) + ' 张';
    get('prev').disabled = !page;
    get('more').hidden = get('next').disabled = page + 1 >= total;
    get('empty').hidden = !!results.length;
    get('grid').replaceChildren(...batch.map((row, offset) => {
      const thumb = new Image(800, 500);
      thumb.loading = 'lazy';
      thumb.alt = row.word;
      thumb.src = file(row);
      const label = item('span', '', 'caption');
      const badge = row.skip ? '核对' : row.route ? '新增' : row.stage;
      label.append(item('b', row.sense), item('small', badge, row.skip ? 'draft' : ''));
      const card = item('button', '');
      card.append(thumb, label);
      card.onclick = () => {
        detail(start + offset);
        get('detail').showModal();
      };
      return card;
    }));
  }
  function filter() {
    const query = get('query').value.toLowerCase().trim();
    const stage = get('stage').value;
    const status = get('status').value;
    results = words.filter(row => {
      if (stage && row.stage !== stage) return false;
      if (status === 'added' && !row.route) return false;
      if (status === 'original' && row.route) return false;
      if (status === 'skipped' && !row.skip) return false;
      if (['edit', 'new'].includes(status) && row.route !== status) return false;
      return !query || row.key.includes(query) || row.word.toLowerCase().includes(query)
        || row.sense.includes(query) || row.hint.includes(query);
    });
    page = 0;
    draw();
  }
  function turn(step) {
    if (page + step < 0 || (page + step) * pageSize >= results.length) return;
    page += step;
    draw();
    get('count').parentNode.scrollIntoView({block: 'start'});
  }
  function detail(i) {
    if (!results[i]) return;
    index = i;
    const row = results[i];
    get('tag').textContent = row.stage + (row.skip ? ' · 不进练习' : ' · 第 ' + row.group + ' 组') + ' · ' + row.label;
    get('full').src = file(row);
    get('full').alt = row.alt;
    get('back').disabled = i === 0;
    get('forward').disabled = i === results.length - 1;
    get('quiz').hidden = !!row.skip;
    get('quiz').href = '看图想词.html?part=' + row.group + '&word=' + encodeURIComponent(row.key);
    describe(row);
    get('detail').scrollTop = 0;
  }
  get('query').oninput = get('stage').onchange = get('status').onchange = filter;
  get('prev').onclick = () => turn(-1);
  get('next').onclick = get('more').onclick = () => turn(1);
  get('back').onclick = () => detail(index - 1);
  get('forward').onclick = () => detail(index + 1);
  get('close').onclick = () => get('detail').close();
  get('detail').onkeydown = e => {
    if (e.key === 'ArrowLeft') detail(index - 1);
    if (e.key === 'ArrowRight') detail(index + 1);
  };
  filter();
}

function practice() {
  const groups = new Map();
  for (const row of words) {
    if (row.skip) continue;
    if (!groups.has(row.group)) groups.set(row.group, []);
    groups.get(row.group).push(row);
  }
  const select = get('group');
  for (const [id, cards] of groups) {
    select.add(new Option('第 ' + id + ' 组 · ' + cards[0].stage + ' · ' + cards.length + ' 词', id));
  }
  const part = Number(new URL(location.href).searchParams.get('part'));
  if (!groups.size) {
    get('question').textContent = '本批只有核对项，无练习词。';
    get('restart').hidden = true;
    return;
  }
  select.value = groups.has(part) ? part : select.options[0].value;

  let deck, missed, index;
  function start(rows = groups.get(Number(select.value))) {
    deck = rows;
    missed = [];
    index = 0;
    get('progress').max = deck.length;
    draw();
  }
  function draw() {
    const done = index === deck.length;
    get('question').hidden = done;
    get('finish').hidden = !done;
    get('progress').value = index;
    get('score').textContent = '进度 ' + Math.min(index + 1, deck.length) + ' / ' + deck.length +
      '　·　记住 ' + (index - missed.length);
    if (done) {
      get('result').textContent = missed.length ? '本轮记住了 ' + (index - missed.length) + ' 个词' : '这一轮全部记住了！';
      get('review').textContent = missed.length ? '还有 ' + missed.length + ' 个词，再跟跳跳练一次吧。' : '给自己一点掌声。';
      get('retry').hidden = !missed.length;
      get('nextGroup').textContent = select.selectedIndex === groups.size - 1 ? '返回总览' : '下一组 →';
      return;
    }
    // Replace the element to avoid flashing the previous answer while the new image loads.
    const picture = new Image(800, 500);
    picture.id = 'picture';
    picture.className = 'plain';
    picture.alt = '无字图卡';
    picture.src = file(deck[index], true);
    get('picture').replaceWith(picture);
    get('answer').replaceChildren();
    get('prompt').hidden = false;
    get('solution').hidden = true;
  }
  get('reveal').onclick = () => {
    const row = deck[index];
    get('picture').className = '';
    get('picture').src = file(row);
    get('picture').alt = row.alt;
    describe(row);
    get('prompt').hidden = true;
    get('solution').hidden = false;
  };
  function grade(known) {
    if (!known) missed.push(deck[index]);
    index++;
    draw();
  }
  get('again').onclick = () => grade(false);
  get('known').onclick = () => grade(true);
  get('retry').onclick = () => start(missed);
  get('nextGroup').onclick = () => {
    if (select.selectedIndex === groups.size - 1) {
      location.href = '图卡总览.html';
      return;
    }
    select.selectedIndex++;
    start();
  };
  get('restart').onclick = select.onchange = () => start();
  const focus = new URL(location.href).searchParams.get('word');
  const first = groups.get(Number(select.value));
  const at = first.findIndex(row => row.key === focus);
  if (at > 0) groups.set(Number(select.value), [...first.slice(at), ...first.slice(0, at)]);
  start();
}

if (get('grid')) gallery();
else practice();
