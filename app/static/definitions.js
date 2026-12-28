// Definition panel: the reader picks a word in the passage, or types one, and asks what it means.
// Choosing a word sends nothing. The request goes out only when the button is pressed.
const MAX_WORD_LENGTH = 60;
let definitionRequest = 0;  // so a slow, old answer cannot replace a newer one

// Removes spaces and punctuation around a word: ' "glucose," ' becomes 'glucose'.
const tidyWord = text => text.replace(/\s+/g, ' ').replace(/^[^\p{L}\p{N}]+|[^\p{L}\p{N}]+$/gu, '');

function clearDefinition() {
  definitionRequest++;
  $('definitionOutput').textContent = $('definitionFeedback').textContent = $('definitionStatus').textContent = '';
}

// Double-click, long-press or select a word in the reading view to put it in the box.
function useSelectedWord() {
  const selection = window.getSelection();
  if (!passage || !selection || selection.isCollapsed) return;
  const view = $('readingView');
  if (!view.contains(selection.anchorNode) || !view.contains(selection.focusNode)) return;
  const word = tidyWord(selection.toString());
  if (word && word.length <= MAX_WORD_LENGTH) $('definitionWord').value = word;
}

function showDefinition(word, data) {
  const box = $('definitionOutput');
  box.textContent = '';
  const heading = document.createElement('h4');
  heading.textContent = word;
  const label = document.createElement('p');
  label.className = 'hint';
  label.textContent = data.notice || (data.guardrail ? '' : t(data.mock ? 'definitionTest' : 'definitionByAI'));
  const meaning = document.createElement('p');
  meaning.textContent = data.result;
  const listen = document.createElement('button');
  listen.type = 'button';
  listen.textContent = t('hearMeaning');
  listen.onclick = () => say(`${word}. ${data.result}`);
  box.append(heading, label, meaning, listen);
  showFeedback($('definitionFeedback'), 'define', data.answer_id);
}

async function defineWord() {
  const word = tidyWord($('definitionWord').value);
  clearDefinition();
  const note = message => { $('definitionStatus').textContent = message; };
  if (!passage) return note(t('needText'));
  if (!word) return note(t('needWord'));
  const mine = definitionRequest;
  pauseReading();
  note(t('working'));
  try {
    const data = await postJSON('/api/assist', { text: passage, task: 'define', question: word });
    if (mine !== definitionRequest) return;
    note('');
    showDefinition(word, data);
  } catch (error) {
    if (mine === definitionRequest) note(error.message);
  }
}

document.addEventListener('selectionchange', useSelectedWord);
$('definitionForm').onsubmit = event => { event.preventDefault(); defineWord(); };
document.addEventListener('passage-opened', () => { clearDefinition(); $('definitionWord').value = ''; });
$('language').addEventListener('change', clearDefinition);
