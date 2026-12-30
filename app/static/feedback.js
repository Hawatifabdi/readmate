// "Was this helpful?" buttons for AI answers.
// The browser keeps counts, and the server gets the rating for one answer id.
// The passage, question and answer are never sent with a rating.
const FEEDBACK_KEY = 'readmate.feedback';

const loadFeedback = () => { try { return JSON.parse(localStorage.getItem(FEEDBACK_KEY)) || {}; } catch { return {}; } };

// Example of what is stored: { "define": { "helpful": 2, "notHelpful": 1 } }
function countFeedback(task, choice, previous) {
  const all = loadFeedback();
  const counts = { helpful: 0, notHelpful: 0, ...all[task] };
  if (previous) counts[previous] = Math.max(0, counts[previous] - 1);  // the reader changed their mind
  counts[choice] += 1;
  all[task] = counts;
  try { localStorage.setItem(FEEDBACK_KEY, JSON.stringify(all)); return true; }
  catch { return false; /* storage blocked */ }
}

// Puts a fresh pair of buttons in `box` for one answer.
function showFeedback(box, task, answerId) {
  let chosen = null;
  const group = document.createElement('div');
  group.className = 'actions feedback';
  group.setAttribute('role', 'group');
  group.setAttribute('aria-label', t('helpfulQuestion'));
  const question = document.createElement('span');
  question.textContent = t('helpfulQuestion');
  const thanks = document.createElement('span');
  thanks.className = 'hint';
  thanks.setAttribute('role', 'status');

  const buttons = ['helpful', 'notHelpful'].map(choice => {
    const button = document.createElement('button');
    button.type = 'button';
    button.textContent = t(choice);
    button.setAttribute('aria-pressed', 'false');
    button.onclick = () => {
      if (chosen === choice) return;  // pressing twice counts once
      const saved = countFeedback(task, choice, chosen);
      chosen = choice;
      if (answerId) postJSON('/api/feedback', { answer_id: answerId, rating: choice }).catch(() => {});
      buttons.forEach(b => b.setAttribute('aria-pressed', String(b === button)));
      thanks.textContent = t(saved ? 'feedbackSaved' : 'feedbackNotSaved');
    };
    return button;
  });

  group.append(question, ...buttons, thanks);
  box.textContent = '';
  box.appendChild(group);
}

// app.js sends "ai-answer" each time an AI answer is shown.
document.addEventListener('ai-answer', event => showFeedback($('aiFeedback'), event.detail, lastAnswer && lastAnswer.answer_id));
const clearFeedback = () => { $('aiFeedback').textContent = ''; };
document.addEventListener('passage-opened', clearFeedback);
$('language').addEventListener('change', clearFeedback);
