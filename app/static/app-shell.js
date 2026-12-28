// App screens: sign in, Home, Read, Words, Settings. Accounts are a demo kept in this browser only.
(() => {
Object.assign(STRINGS.en, {navHome:'Home',navRead:'Read',navWords:'Words',navSettings:'Settings',signIn:'Sign in',signUp:'Create account',userName:'Name',pass:'Password (make up a new one)',guest:'Continue as guest',demo:'Demo account: saved only in this browser. Do not use a real password.',badLogin:'That name and password do not match.',taken:'That name is already used here.',hero:'Reading that bends to you.',heroSub:'Listen, simplify and see any text as steps.',hello:'Hello',goRead:'Start reading',goReadSub:'Paste or upload a text',goWords:'Word helper',goWordsSub:'Spell it and hear it',goSettings:'Make it yours',goSettingsSub:'Font, size and colour',newText:'New text',signOut:'Sign out'});
Object.assign(STRINGS.sw, {navHome:'Nyumbani',navRead:'Soma',navWords:'Maneno',navSettings:'Mipangilio',signIn:'Ingia',signUp:'Fungua akaunti',userName:'Jina',pass:'Nenosiri (tunga jipya)',guest:'Endelea kama mgeni',demo:'Akaunti ya majaribio: inahifadhiwa kwenye kivinjari hiki tu. Usitumie nenosiri halisi.',badLogin:'Jina na nenosiri havilingani.',taken:'Jina hilo limetumika hapa.',hero:'Usomaji unaokufaa.',heroSub:'Sikiliza, rahisisha na uone maandishi kama hatua.',hello:'Habari',goRead:'Anza kusoma',goReadSub:'Bandika au pakia maandishi',goWords:'Msaidizi wa maneno',goWordsSub:'Tahajia na matamshi',goSettings:'Ibadilishe',goSettingsSub:'Fonti, ukubwa na rangi',newText:'Maandishi mapya',signOut:'Toka'});

Object.assign(STRINGS.en,{navCheck:'Practice',navSettings:'Preferences',email:'Email',fullName:'Full name',confirm:'Confirm password',show:'Show password',mismatch:'The passwords do not match.',hero:'Reading, made easier.',heroSub:'Paste a text, then listen, simplify or see it as steps.',signUp:'Create account',signIn:'Sign in',welcome:'Welcome back.',start:'Let’s make reading easier.',rule:'At least 8 characters.',assist:'Reading help',preview:'This is how your reading text will look.',account:'Account',disclaimer:'ReadMate is a reading aid, not a diagnosis or treatment.'});
Object.assign(STRINGS.sw,{navCheck:'Mazoezi',navSettings:'Mapendeleo',email:'Barua pepe',fullName:'Jina kamili',confirm:'Thibitisha nenosiri',show:'Onyesha nenosiri',mismatch:'Manenosiri hayalingani.',hero:'Usomaji, umerahisishwa.',heroSub:'Bandika maandishi, kisha sikiliza, rahisisha au uone kama hatua.',welcome:'Karibu tena.',start:'Tufanye usomaji uwe rahisi.',rule:'Angalau herufi 8.',assist:'Msaada wa kusoma',preview:'Hivi ndivyo maandishi yako yataonekana.',account:'Akaunti',disclaimer:'ReadMate ni msaada wa kusoma, si uchunguzi wala tiba.'});
const make = (tag, cls, key) => { const e = document.createElement(tag); if (cls) e.className = cls; if (key) { e.dataset.i18n = key; e.textContent = t(key); } return e; };
const button = (key, cls, onclick) => { const b = make('button', cls, key); b.type = 'button'; b.onclick = onclick; return b; };
const load = (k, d) => { try { return JSON.parse(localStorage.getItem(k)) || d; } catch { return d; } };
const save = (k, v) => { try { localStorage.setItem(k, JSON.stringify(v)); } catch {} };
const panel = id => document.querySelector(`section[aria-labelledby="${id}"]`);

const home = make('section', 'home');
const hero = make('div', 'hero'), hi = make('p', 'hi');
hero.append(hi, make('h2', '', 'hero'), make('p', '', 'heroSub'));
home.append(hero, panel('input-title'));
document.querySelector('main').prepend(home);

const input = panel('input-title'), reader = panel('reader-title');
const back = button('newText', 'back', () => show('navHome'));
reader.before(back);
// Practice screen: move the quiz out of the reading page.
const quiz = make('section', 'panel'), quizStart = $('startQuiz').closest('.actions');
quiz.append(quizStart.previousElementSibling.previousElementSibling, quizStart.previousElementSibling, quizStart, $('quizOutput'));
document.querySelector('main').appendChild(quiz);
// Reading workspace: document on the left, help on the right.
const doc = make('div', 'doc'), aside = make('aside', 'assist');
[...reader.children].forEach(el => (el.matches('#readingView, #visualOutput, #aiOutput, #aiFeedback, #analysisOutput, h2') || el.contains($('readAloud')) ? doc : aside).appendChild(el));
aside.prepend(make('h2', '', 'assist'));
reader.classList.add('workspace'); reader.append(doc, aside);
const preview = make('p', 'preview', 'preview'), account = make('section', 'panel'), who = make('p');
panel('profile-title').appendChild(preview);
const mirror = () => { preview.style.cssText = $('readingView').style.cssText; };
new MutationObserver(mirror).observe($('readingView'), { attributeFilter: ['style'] }); mirror();
account.append(make('h2', '', 'account'), who);
document.querySelector('main').appendChild(account);
const screens = { navHome:[home], navRead:[reader, back], navWords:[panel('spelling-title')], navCheck:[quiz], navSettings:[$('survey'), panel('profile-title'), account] };

const menu = make('nav', 'app-menu');
const brand = make('div', 'brand'); brand.textContent = 'ReadMate'; menu.appendChild(brand);
function show(name) {
  Object.entries(screens).forEach(([k, list]) => list.forEach(e => e.classList.toggle('off', k !== name)));
  menu.querySelectorAll('button[data-i18n]').forEach(b => b.toggleAttribute('data-on', b.dataset.i18n === name));
  window.scrollTo(0, 0);
}
Object.keys(screens).forEach(name => menu.appendChild(button(name, '', () => show(name))));
menu.appendChild(button('signOut', 'out', () => { save('readmate.session', null); location.reload(); }));
document.body.appendChild(menu);
document.addEventListener('passage-opened', () => show('navRead'));
$('skipSurvey').addEventListener('click', () => show('navHome'));
$('surveyForm').addEventListener('submit', () => show('navHome'));

const auth = make('div', 'auth'), art = make('div', 'auth-art'), side = make('form', 'auth-form');
art.append(Object.assign(make('div', 'logo'), {textContent:'ReadMate'}), make('h2', '', 'hero'), make('p', '', 'heroSub'), make('p', '', 'disclaimer'));
let creating = false;
const title = make('h2', '', 'welcome'); side.appendChild(title);
const field = (key, type) => { const l = make('label'), i = make('input'); i.type = type; i.required = true; i.maxLength = 80; l.append(make('span', '', key), i); side.appendChild(l); return i; };
const full = field('fullName', 'text'), user = field('email', 'email'), pass = field('pass', 'password'), again = field('confirm', 'password');
const rule = make('small', '', 'rule'); pass.after(rule);
const peek = make('label', 'peek'), box = make('input'); box.type = 'checkbox'; box.onchange = () => { pass.type = again.type = box.checked ? 'text' : 'password'; }; peek.append(box, make('span', '', 'show'));
const error = make('p', 'error'); error.setAttribute('role', 'alert');
const submit = make('button', 'primary', 'signIn');
const label = (e, key) => { e.dataset.i18n = key; e.textContent = t(key); };
function mode(value) {
  creating = value; error.textContent = '';
  [full, again, rule].forEach(e => { (e.closest('label') === null || e === rule ? e : e.closest('label')).classList.toggle('off', !creating); });
  full.disabled = again.disabled = !creating; pass.minLength = creating ? 8 : 0;
  label(title, creating ? 'start' : 'welcome'); label(submit, creating ? 'signUp' : 'signIn'); label(swap, creating ? 'signIn' : 'signUp');
}
const swap = button('signUp', 'link', () => mode(!creating));
side.append(peek, error, submit, swap, button('guest', 'link', () => enter('', '')), make('p', 'note', 'demo'));
auth.append(art, side); mode(false);

function enter(name, email) {
  auth.remove(); document.body.classList.remove('locked');
  hi.replaceChildren(make('span', '', 'hello'), name ? ', ' + name : '');
  who.textContent = name + ' · ' + email; account.hidden = !email;
  show($('survey').hidden ? 'navHome' : 'navSettings');
}
side.onsubmit = async event => {
  event.preventDefault();
  const email = user.value.trim().toLowerCase(), users = load('readmate.accounts', {});
  const bytes = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(email + ':' + pass.value));
  const hash = [...new Uint8Array(bytes)].join('.');
  if (creating) {
    if (pass.value !== again.value) return error.textContent = t('mismatch');
    if (Object.hasOwn(users, email)) return error.textContent = t('taken');
    users[email] = { name: full.value.trim(), hash }; save('readmate.accounts', users);
  } else if (users[email]?.hash !== hash) return error.textContent = t('badLogin');
  save('readmate.session', { email, name: users[email].name }); enter(users[email].name, email);
};
const current = load('readmate.session', '');
if (current && current.email) enter(current.name, current.email); else { document.body.classList.add('locked'); document.body.appendChild(auth); }
})();
