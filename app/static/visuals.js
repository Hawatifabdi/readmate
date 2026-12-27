// Visual steps: the passage drawn as a numbered flow, one card per sentence.
// Works without AI. Each card gets a short heading and highlighted key words.

// Small common words that are never key words (English and Kiswahili).
const COMMON_WORDS = new Set(('about after again also because been before being between could every from have into ' +
  'just more most other over should some such than that their them then there these they this those through ' +
  'under very were what when where which while will with would your ' +
  'kama kwa katika lakini sana hiyo hivyo kwamba baada kabla zaidi pamoja ambayo ambao wakati yake wake').split(' '));

const wordsIn = text => text.toLowerCase().match(/[\p{L}’']+/gu) || [];

// Picks up to two of the longest uncommon words in a sentence.
function keyWords(sentence) {
  const unique = [...new Set(wordsIn(sentence))];
  return unique.filter(w => w.length >= 5 && !COMMON_WORDS.has(w))
    .sort((a, b) => b.length - a.length).slice(0, 2);
}

function stepCard(sentence) {
  const item = document.createElement('li');
  const keys = keyWords(sentence);

  if (keys.length) {
    const title = document.createElement('strong');
    title.className = 'step-title';
    title.textContent = keys.map(w => w[0].toUpperCase() + w.slice(1)).join(' · ');
    item.appendChild(title);
  }

  const text = document.createElement('p');
  sentence.split(/([\p{L}’']+)/u).forEach(part => {
    if (keys.includes(part.toLowerCase())) {
      const mark = document.createElement('mark');
      mark.textContent = part;
      text.appendChild(mark);
    } else {
      text.append(part);
    }
  });
  item.appendChild(text);
  return item;
}

function renderSteps(labels) {
  const box = $('visualOutput');
  box.textContent = '';
  const heading = document.createElement('h3');
  heading.textContent = t('visualTitle');
  const list = document.createElement('ol');
  list.className = 'flow';
  labels.forEach(label => list.appendChild(stepCard(label.trim())));
  box.append(heading, list);
}

function showVisualSteps() {
  if (!passage) return status(t('needText'));
  renderSteps(spans.map(s => s.textContent).filter(s => s.trim()));
}

$('visual').onclick = showVisualSteps;
document.addEventListener('passage-opened', () => {
  $('visualOutput').textContent = '';
  if (document.body.dataset.visual === 'yes') showVisualSteps();
});
document.addEventListener('sentence', event => {
  document.querySelectorAll('.flow li').forEach((li, i) => li.classList.toggle('current-sentence', i === event.detail));
});