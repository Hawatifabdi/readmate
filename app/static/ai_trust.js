// Tells the reader how far to trust an answer, and lets them ask a person to check it.
function showAnswerDetails(data, question) {
  const box = $('aiNotes');
  box.textContent = '';
  const add = (message, className = 'hint') => {
    const line = document.createElement('p');
    line.className = className;
    line.textContent = message;
    box.appendChild(line);
  };
  if (data.warning) add(data.warning);
  if (data.notice) add(data.notice);
  else if (data.checks) add(t(data.checks.ai_reviewer === 'passed' ? 'checkedTwice' : 'checkedRules'));
  if (data.found_in_passage === true && data.evidence) data.evidence.forEach(quote => add(`${t('fromText')} “${quote}”`));
  if (!data.answer_id || data.guardrail) return;

  const button = document.createElement('button');
  button.type = 'button';
  button.textContent = t('askPerson');
  const result = document.createElement('p');
  result.setAttribute('role', 'status');
  button.onclick = async () => {
    if (!window.confirm(t('reviewConfirm'))) return;
    button.disabled = true;
    try {
      await postJSON('/api/review', { answer_id: data.answer_id, question, answer: data.result, consent: true });
      result.textContent = t('reviewSent');
    } catch (error) {
      button.disabled = false;
      result.textContent = error.message;
    }
  };
  box.append(button, result);
}

document.addEventListener('ai-details', event => showAnswerDetails(event.detail.data, event.detail.question));
const clearAnswerDetails = () => { $('aiNotes').textContent = ''; };
document.addEventListener('passage-opened', clearAnswerDetails);
$('language').addEventListener('change', clearAnswerDetails);
