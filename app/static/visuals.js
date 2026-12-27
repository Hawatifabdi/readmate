// Visual steps: the passage drawn as a numbered flow, one card per sentence.
// Works without AI. Later, pass AI-written steps to renderSteps() instead.
function renderSteps(labels) {
  const box = $('visualOutput');
  box.textContent = '';
  const heading = document.createElement('h3');
  heading.textContent = t('visualTitle');
  const list = document.createElement('ol');
  list.className = 'flow';
  labels.forEach(label => {
    const item = document.createElement('li');
    item.textContent = label.trim();
    list.appendChild(item);
  });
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

// AI outline: asks the AI for steps and shows them in the same cards.
STRINGS.en.aiOutline = 'AI outline';
STRINGS.en.aiSteps = 'AI-generated. Check it against the original.';
STRINGS.en.noAiSteps = 'No AI steps in test mode.';
STRINGS.sw.aiOutline = 'Muhtasari wa AI';
STRINGS.sw.aiSteps = 'Imetengenezwa na AI. Linganisha na maandishi asilia.';
STRINGS.sw.noAiSteps = 'Hakuna hatua za AI katika hali ya majaribio.';

const aiButton = document.createElement('button');
aiButton.dataset.i18n = 'aiOutline';
aiButton.textContent = t('aiOutline');
$('visual').after(aiButton);

aiButton.onclick = async () => {
  if (!passage) return status(t('needText'));
  const asked = passage;
  status(t('working'));
  try {
    const data = await postJSON('/api/assist', { text: asked, task: 'visual_outline' });
    if (asked !== passage) return;
    if (data.mock) return status(t('noAiSteps'));
    renderSteps(data.steps.map(step => step.label));
    status(t('aiSteps'));
  } catch (error) { status(error.message); }
};