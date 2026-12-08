'use strict';
// Google-Meet-style mock interview client.
// Audio path: mic -> capture worklet (16 kHz PCM16, 20 ms frames) -> WebSocket -> server
//             server -> PCM16 24 kHz -> player worklet (flushable for barge-in)

const $ = (id) => document.getElementById(id);
const PEOPLE = {
  recruiter:      { name: 'Maya Iyer',      role: 'Recruiter',                 color: '#d93025' },
  hiring_manager: { name: 'Daniel Ross',    role: 'Hiring Manager',            color: '#e37400' },
  swe:            { name: 'Arjun Mehta',    role: 'Senior Software Engineer',  color: '#1e8e3e' },
  ml_researcher:  { name: 'Dr. Elena Park', role: 'ML Research Scientist',     color: '#9334e6' },
  principal:      { name: 'Viktor Hale',    role: 'Principal Engineer, C++/CUDA', color: '#1967d2' },
};
const initials = (n) => n.replace(/^Dr\.\s*/, '').split(/\s+/).map((w) => w[0]).join('').slice(0, 2);

const S = {
  config: null, stream: null, micOn: true, camOn: true, ws: null, mode: 'local',
  capCtx: null, capNode: null, playCtx: null, player: null, lobbyCtx: null,
  interviewerActive: false, awaitingDrain: false, ttsEnded: true, browserSpeaking: false,
  summary: null, ending: false, lastSpeechEnd: 0, firstAudioAfterTurn: true,
  recognizer: null, captionsOn: true, patience: 1100, lastResult: null, transcript: [],
};

// ============================================================================ lobby

async function loadConfig() {
  try {
    S.config = await (await fetch('/api/config')).json();
  } catch (e) {
    $('engine-status').innerHTML = '<span class="warn">Server not reachable.</span>';
    return;
  }
  const persona = $('persona');
  if (!persona.options.length) {
    for (const p of S.config.personas) {
      const who = PEOPLE[p.key] || { name: p.label, role: '' };
      persona.add(new Option(`${who.name} — ${p.label}`, p.key));
    }
    persona.value = localStorage.getItem('iv.persona') || 'swe';
    for (const d of S.config.domains) $('domain').add(new Option(`${d.title} (${d.count})`, d.id));
    $('domain').value = localStorage.getItem('iv.domain') || '';
    $('lobby-sub').textContent = `Mock interview · ${S.config.total_questions} questions from your resume`;
  }
  updatePersonaHint();
  const g = S.config.gemini, sp = S.config.speech;
  const liveOk = g.key && g.live_model;
  const liveRadio = document.querySelector('input[name=mode][value=live]');
  liveRadio.disabled = !liveOk;
  const saved = localStorage.getItem('iv.mode');
  const mode = liveOk && (saved === 'live' || !saved) ? 'live' : 'local';
  if (!document.querySelector('input[name=mode]:checked')) {
    document.querySelector(`input[name=mode][value=${mode}]`).checked = true;
  }
  const liveTxt = liveOk ? `<b>✓ Gemini Live</b> ${g.live_model}`
    : `<span class="warn">Gemini Live off</span> — ${g.key ? (g.error || 'no live model for this key') : 'add GEMINI_API_KEY to interview/.env'}`;
  const sttTxt = sp.stt === 'ready' ? `<b>✓ Whisper</b> ${sp.stt_model}` :
    sp.stt === 'loading' ? 'Whisper loading on GPU…' : '<span class="warn">Whisper unavailable</span> (browser speech fallback)';
  const ttsTxt = sp.tts === 'ready' ? `<b>✓ Kokoro voice</b> (${sp.tts_device})` :
    sp.tts === 'loading' ? 'Kokoro voice loading…' : '<span class="warn">Kokoro unavailable</span> (browser voice fallback)';
  const reactTxt = g.text_model ? ` · reactions: ${g.text_model}` : '';
  $('engine-status').innerHTML = `${liveTxt}<br>${sttTxt} · ${ttsTxt}${reactTxt}`;
  if (sp.stt === 'loading' || sp.tts === 'loading') setTimeout(loadConfig, 2500);
}

function updatePersonaHint() {
  const p = S.config && S.config.personas.find((x) => x.key === $('persona').value);
  $('persona-hint').textContent = p ? p.framing : '';
}

async function startPreview() {
  const audio = { echoCancellation: true, noiseSuppression: true, autoGainControl: true, channelCount: 1 };
  try {
    S.stream = await navigator.mediaDevices.getUserMedia({ audio, video: { width: 1280, height: 720 } });
  } catch (e) {
    try {
      S.stream = await navigator.mediaDevices.getUserMedia({ audio });
      S.camOn = false;
    } catch (e2) {
      $('engine-status').innerHTML = '<span class="warn">Microphone permission is needed. Allow it and reload.</span>';
      return;
    }
  }
  $('preview').srcObject = S.stream;
  $('selfview').srcObject = S.stream;
  refreshCamUI();
  // lobby mic meter
  S.lobbyCtx = new AudioContext();
  const an = S.lobbyCtx.createAnalyser();
  an.fftSize = 512;
  S.lobbyCtx.createMediaStreamSource(S.stream).connect(an);
  const buf = new Float32Array(an.fftSize);
  const tick = () => {
    if (!S.lobbyCtx) return;
    an.getFloatTimeDomainData(buf);
    let s = 0; for (const v of buf) s += v * v;
    $('lobby-level').style.height = `${Math.min(100, Math.sqrt(s / buf.length) * 900)}%`;
    requestAnimationFrame(tick);
  };
  tick();
  $('join').disabled = false;
}

function refreshCamUI() {
  const vt = S.stream && S.stream.getVideoTracks()[0];
  if (vt) vt.enabled = S.camOn;
  const on = S.camOn && !!vt;
  $('preview-off').classList.toggle('hidden', on);
  $('preview').classList.toggle('hidden', !on);
  $('selfview').classList.toggle('hidden', !on);
  $('self-avatar').classList.toggle('hidden', on);
  $('lobby-cam').classList.toggle('off', !on);
  $('btn-cam').classList.toggle('off', !on);
  for (const id of ['lobby-cam', 'btn-cam']) { const b = $(id); if (b) b.setAttribute('aria-pressed', String(on)); }
}

function refreshMicUI() {
  const at = S.stream && S.stream.getAudioTracks()[0];
  if (at) at.enabled = S.micOn;
  $('lobby-mic').classList.toggle('off', !S.micOn);
  $('btn-mic').classList.toggle('off', !S.micOn);
  $('mic-off-badge').classList.toggle('hidden', S.micOn);
  for (const id of ['lobby-mic', 'btn-mic']) { const b = $(id); if (b) b.setAttribute('aria-pressed', String(S.micOn)); }
}

// ============================================================================ call

async function joinCall() {
  S.mode = document.querySelector('input[name=mode]:checked').value;
  const personaKey = $('persona').value;
  localStorage.setItem('iv.persona', personaKey);
  localStorage.setItem('iv.domain', $('domain').value);
  localStorage.setItem('iv.mode', S.mode);
  S.summary = null; S.ending = false; S.transcript = []; S.lastResult = null;
  $('transcript').innerHTML = '';
  resetScoreCard();

  const who = PEOPLE[personaKey] || { name: 'Interviewer', role: '', color: '#1e8e3e' };
  $('avatar-initials').textContent = initials(who.name);
  $('avatar').style.setProperty('--accent', who.color);
  $('avatar').setAttribute('aria-label', `AI interviewer portrait: ${who.name}`);
  $('interviewer-name').textContent = `${who.name} · ${who.role}`;
  $('cap-interviewer').querySelector('b').textContent = who.name;
  $('meeting-title').textContent = `Interview with ${who.name}`;
  S.interviewerName = who.name;

  $('lobby').classList.add('hidden');
  $('ended').classList.add('hidden');
  $('call').classList.remove('hidden');
  $('panel').classList.toggle('hidden', !$('coach').checked);
  $('btn-panel').classList.toggle('active', $('coach').checked);
  setStatus('connecting', 'Connecting…');
  if (S.lobbyCtx) { S.lobbyCtx.close(); S.lobbyCtx = null; }

  await setupAudio();
  const useBrowserStt = S.mode === 'local' && S.config.speech.stt !== 'ready';
  const ws = new WebSocket(`${location.protocol === 'https:' ? 'wss' : 'ws'}://${location.host}/ws/interview`);
  ws.binaryType = 'arraybuffer';
  S.ws = ws;
  ws.onopen = () => {
    ws.send(JSON.stringify({
      type: 'start', mode: S.mode, persona: personaKey, domain: $('domain').value || null,
      curveball: $('curveball').checked, followups: $('followups').checked,
    }));
    if (useBrowserStt) startBrowserRecognition();
  };
  ws.onmessage = (ev) => (typeof ev.data === 'string' ? onJson(JSON.parse(ev.data)) : onAudio(ev.data));
  ws.onclose = () => { if (!S.ending && !$('call').classList.contains('hidden')) showNotice('Connection closed.'); };
  ws.onerror = () => showNotice('Could not reach the interview server.');
}

async function setupAudio() {
  if (!S.capCtx) {
    S.capCtx = new AudioContext({ latencyHint: 'interactive' });
    await S.capCtx.audioWorklet.addModule('/static/worklets.js');
    const src = S.capCtx.createMediaStreamSource(S.stream);
    S.capNode = new AudioWorkletNode(S.capCtx, 'capture');
    const sink = S.capCtx.createGain(); sink.gain.value = 0;   // keep the node pulled
    src.connect(S.capNode); S.capNode.connect(sink); sink.connect(S.capCtx.destination);
    S.capNode.port.onmessage = (e) => onFrame(e.data);
  }
  if (!S.playCtx) {
    S.playCtx = new AudioContext({ sampleRate: 24000, latencyHint: 'interactive' });
    await S.playCtx.audioWorklet.addModule('/static/worklets.js');
    S.player = new AudioWorkletNode(S.playCtx, 'player', { outputChannelCount: [1] });
    S.player.connect(S.playCtx.destination);
    S.player.port.onmessage = (e) => onPlayerEvent(e.data);
  }
  await S.capCtx.resume(); await S.playCtx.resume();
}

function send(obj) { if (S.ws && S.ws.readyState === 1) S.ws.send(JSON.stringify(obj)); }

// ---------------------------------------------------------------- server messages

function onAudio(buf) {
  if (S.firstAudioAfterTurn && S.lastSpeechEnd) {
    setLatency('lat-total', performance.now() - S.lastSpeechEnd);
    S.firstAudioAfterTurn = false;
  }
  S.interviewerActive = true;
  S.player.port.postMessage(buf, [buf]);
  setStatus('speaking', `${S.interviewerName} is speaking`);
}

function onPlayerEvent(m) {
  if (m.level !== undefined) {
    const lvl = Math.min(1, m.level * 6);
    $('ring').style.opacity = lvl > 0.02 ? 1 : 0;
    $('ring').style.transform = `scale(${0.82 + lvl * 0.35})`;
    $('interviewer-tile').classList.toggle('speaking', lvl > 0.02);
    bars($('speaking-icon'), lvl);
  }
  if (m.drained) {
    S.interviewerActive = false;
    if (S.ttsEnded || S.mode === 'live') afterInterviewerTurn();
  }
}

function afterInterviewerTurn() {
  if (S.interviewerActive || S.browserSpeaking) return;
  if (S.ending && S.summary) return showEnded();
  setStatus('listening', 'Listening…');
}

function onJson(m) {
  switch (m.type) {
    case 'state':
      if (m.state === 'thinking') setStatus('thinking', 'Thinking…');
      else if (m.state === 'speaking') { S.ttsEnded = false; }
      else if (m.state === 'listening') afterInterviewerTurn();
      else if (m.state === 'connected') {
        setStatus('thinking', 'Joining…');
        const sp = m.speech || S.config.speech;
        $('engine-line').textContent = S.mode === 'live' ? `Gemini Live · ${m.model || ''}` :
          `STT: ${sp.stt_model || 'browser'} · Voice: ${sp.tts === 'ready' ? 'Kokoro ' + sp.tts_device : 'browser'}` +
          (m.reactor ? ` · reactions: ${m.reactor}` : '');
      }
      break;
    case 'tts_end': S.ttsEnded = true; if (!S.interviewerActive) afterInterviewerTurn(); break;
    case 'interrupt': S.player.port.postMessage('flush'); S.interviewerActive = false;
      speechSynthesis.cancel(); break;
    case 'retract':   // we cut in too early - you were only pausing; wait longer from now on
      { const boost = Math.min(1800, (S.patienceBoost || 0) + 600);
        if (m.question) onQuestion(m.question);   // (resets boost) - restore it after
        S.patienceBoost = boost; }
      if (S.prevResult) onScore(S.prevResult.entry, S.prevResult.fu); else { setMeter('acc', null); setMeter('steer', null); $('feedback').innerHTML = ''; }
      addTranscript(S.interviewerName, '(stopped - letting you finish)');
      break;
    case 'caption': onCaption(m); break;
    case 'question': onQuestion(m.question, m.focus); break;
    case 'score': onScore(m.entry, m.followup_score); break;
    case 'followup_score': setMeter('fu', m.score); break;
    case 'latency':
      if (m.stt_ms !== undefined) setLatency('lat-stt', m.stt_ms);
      if (m.brain_ms !== undefined) setLatency('lat-brain', m.brain_ms);
      if (m.tts_first_ms !== undefined) setLatency('lat-tts', m.tts_first_ms);
      break;
    case 'say': browserSay(m.text); break;
    case 'summary': S.summary = m.summary; S.ending = true;
      setTimeout(() => { if (!$('call').classList.contains('hidden')) showEnded(); }, 12000);
      break;
    case 'notice': showNotice(m.text, 6000); break;
    case 'error':
      showNotice(m.text + (m.fallback === 'local' ? ' — switching to Local GPU mode…' : ''), 7000);
      if (m.fallback === 'local' && S.mode === 'live') {
        setTimeout(() => { closeCall(); document.querySelector('input[name=mode][value=local]').checked = true; joinCall(); }, 2500);
      }
      break;
  }
}

function onCaption(m) {
  const line = m.role === 'interviewer' ? $('cap-interviewer') : $('cap-you');
  const span = line.querySelector('span');
  if (m.text) { span.textContent = m.text; line.classList.add('show'); }
  clearTimeout(line._t);
  if (m.final) {
    if (m.text) addTranscript(m.role === 'interviewer' ? S.interviewerName : 'You', m.text);
    line._t = setTimeout(() => line.classList.remove('show'), m.role === 'you' ? 3500 : 9000);
    if (m.role === 'you' && m.text && S.mode === 'live') {
      S.lastSpeechEnd = performance.now(); S.firstAudioAfterTurn = true;
    }
  }
}

function addTranscript(who, text) {
  const li = document.createElement('li');
  li.innerHTML = `<b></b><span></span>`;
  li.querySelector('b').textContent = `${who} · ${new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}`;
  li.querySelector('span').textContent = text;
  $('transcript').appendChild(li);
  li.scrollIntoView({ block: 'end' });
}

function onQuestion(q, focus) {
  S.patienceBoost = 0;
  const domain = S.config.domains.find((d) => d.id === q.domain);
  $('q-domain').textContent = domain ? domain.title.split(/[(/]/)[0].trim() : q.domain;
  $('q-diff').textContent = q.difficulty;
  $('q-text').textContent = q.text;
  setMeter('fu', null);
}

function resetScoreCard() {
  setMeter('acc', null); setMeter('steer', null); setMeter('fu', null);
  $('feedback').innerHTML = ''; $('reveal').open = false;
  for (const id of ['r-ideal', 'r-pivot', 'r-follow', 'r-knock', 'r-anchor']) $(id).textContent = '';
  $('r-flags').innerHTML = '';
  $('q-text').textContent = 'The interviewer will ask the first question shortly.';
}

function onScore(e, fu) {
  S.prevResult = S.lastResult ? { entry: S.lastResult, fu: S.lastFu } : null;
  S.lastResult = e; S.lastFu = fu;
  setMeter('acc', e.technical_accuracy); setMeter('steer', e.steering_control);
  setMeter('fu', fu === undefined || fu === null ? null : fu);
  const fb = $('feedback'); fb.innerHTML = '';
  for (const line of e.feedback || []) {
    const li = document.createElement('li'); li.textContent = line;
    if (line.startsWith('RED FLAG')) li.className = 'flag';
    fb.appendChild(li);
  }
  $('r-ideal').textContent = e.ideal_answer || '';
  $('r-anchor').textContent = e.target_anchor || '';
  $('r-pivot').textContent = e.steering_pivot || '';
  $('r-follow-label').textContent = e.adaptive_probe ? 'Follow-up asked in this call' : 'Follow-up it invites';
  $('r-follow').textContent = e.adaptive_probe || e.invited_followup || '';
  $('r-knock-label').classList.toggle('hidden', Boolean(e.adaptive_probe));
  $('r-knock').textContent = e.adaptive_probe ? '' : (e.knockout_answer || '');
  const fl = $('r-flags'); fl.innerHTML = '';
  for (const f of e.red_flags || []) { const li = document.createElement('li'); li.textContent = f; fl.appendChild(li); }
}

function setMeter(kind, v) {
  const bar = $(`${kind}-bar`), val = $(`${kind}-val`);
  if (v === null || v === undefined) { bar.style.width = '0'; val.textContent = '–'; return; }
  bar.style.width = `${(v / 5) * 100}%`;
  bar.className = v <= 2 ? 'low' : v === 3 ? 'mid' : 'high';
  val.textContent = v;
}

function setLatency(id, ms) { $(id).textContent = `${Math.round(ms)} ms`; }

// ---------------------------------------------------------------- mic / VAD

const V = { speaking: false, above: 0, silentMs: 0, pauseSent: false, floor: 0.004, pre: [] };

function toInt16(f) {
  const out = new Int16Array(f.length);
  for (let i = 0; i < f.length; i++) out[i] = Math.max(-1, Math.min(1, f[i])) * 0x7fff;
  return out;
}

function onFrame(f) {
  let s = 0; for (let i = 0; i < f.length; i++) s += f[i] * f[i];
  const rms = S.micOn ? Math.sqrt(s / f.length) : 0;
  const selfTalking = rms > Math.max(0.012, V.floor * 3);
  $('self-tile').classList.toggle('speaking', selfTalking && S.micOn);
  bars($('self-speaking'), Math.min(1, rms * 12));
  if (!S.ws || S.ws.readyState !== 1 || !S.micOn || S.recognizer) return;
  const pcm = toInt16(f);
  if (S.mode === 'live') { S.ws.send(pcm.buffer); return; }   // Gemini does its own VAD

  const talking = S.interviewerActive || S.browserSpeaking;
  const startT = Math.max(0.012, V.floor * 3) * (talking ? 2.2 : 1);
  const endT = Math.max(0.008, V.floor * 2);
  if (!V.speaking) {
    V.floor = rms < startT ? 0.97 * V.floor + 0.03 * Math.min(rms, 0.05) : V.floor;
    V.pre.push(pcm); if (V.pre.length > 15) V.pre.shift();            // 300 ms pre-roll
    // Leaky evidence counter: syllable gaps don't reset it, short clicks/echo never reach it.
    // While the interviewer talks we need ~240 ms of net voice at 2.2x threshold to barge in.
    if (rms > startT) {
      if (++V.above >= (talking ? 12 : 4)) beginSpeech();
    } else V.above = Math.max(0, V.above - 1);
  } else {
    S.ws.send(pcm.buffer);
    if (rms < endT) {
      V.silentMs += 20;
      if (V.silentMs >= 350 && !V.pauseSent) { send({ type: 'pause' }); V.pauseSent = true; }
      if (V.silentMs >= S.patience + (S.patienceBoost || 0)) endSpeech();
    } else { V.silentMs = 0; V.pauseSent = false; }
  }
}

function beginSpeech() {
  V.speaking = true; V.above = 0; V.silentMs = 0; V.pauseSent = false;
  if (S.interviewerActive || S.browserSpeaking) {         // barge-in
    S.player.port.postMessage('flush'); speechSynthesis.cancel();
    S.interviewerActive = false; S.browserSpeaking = false;
    send({ type: 'barge_in' });
  }
  send({ type: 'speech_start' });
  for (const p of V.pre) S.ws.send(p.buffer);
  V.pre = [];
  setStatus('listening', 'Listening…');
}

function endSpeech() {
  V.speaking = false; V.silentMs = 0;
  send({ type: 'speech_end' });
  S.lastSpeechEnd = performance.now(); S.firstAudioAfterTurn = true;
  setStatus('thinking', 'Thinking…');
}

function bars(el, lvl) {
  const is = el.querySelectorAll('i');
  is.forEach((i, k) => { i.style.height = `${6 + lvl * (k === 1 ? 12 : 8)}px`; });
}

// ---------------------------------------------------------------- browser fallbacks

function browserSay(text) {
  const u = new SpeechSynthesisUtterance(text.replace(/C\+\+/g, 'C plus plus'));
  const voices = speechSynthesis.getVoices().filter((v) => v.lang.startsWith('en'));
  u.voice = voices.find((v) => /Google|Natural|Neural/i.test(v.name)) || voices[0] || null;
  u.rate = 1.05;
  u.onstart = () => { S.browserSpeaking = true; $('interviewer-tile').classList.add('speaking'); setStatus('speaking', `${S.interviewerName} is speaking`);
    if (S.firstAudioAfterTurn && S.lastSpeechEnd) { setLatency('lat-total', performance.now() - S.lastSpeechEnd); S.firstAudioAfterTurn = false; } };
  u.onend = u.onerror = () => { S.browserSpeaking = false; $('interviewer-tile').classList.remove('speaking'); S.ttsEnded = true; afterInterviewerTurn(); };
  speechSynthesis.speak(u);
}

function startBrowserRecognition() {
  const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!SR) { showNotice('No speech recognition available — use the keyboard button to type answers.', 8000); return; }
  const r = new SR();
  r.continuous = true; r.interimResults = true; r.lang = 'en-US';
  let finalText = '', timer = null;
  r.onresult = (ev) => {
    let interim = '';
    for (let i = ev.resultIndex; i < ev.results.length; i++) {
      const res = ev.results[i];
      if (res.isFinal) finalText += ' ' + res[0].transcript; else interim += res[0].transcript;
    }
    if (S.browserSpeaking) { speechSynthesis.cancel(); S.browserSpeaking = false; }
    onCaption({ role: 'you', text: (finalText + ' ' + interim).trim(), final: false });
    clearTimeout(timer);
    timer = setTimeout(() => {   // browser-STT path uses the same adaptive patience
      const t = finalText.trim(); finalText = '';
      if (t) { S.lastSpeechEnd = performance.now(); S.firstAudioAfterTurn = true; send({ type: 'text', text: t }); }
    }, S.patience + (S.patienceBoost || 0));
  };
  r.onend = () => { if (S.recognizer === r) r.start(); };
  S.recognizer = r;
  r.start();
}

// ---------------------------------------------------------------- end / ui helpers

function setStatus(cls, text) {
  const chip = $('status-chip');
  chip.className = `status-chip ${cls}`;
  $('status-text').textContent = text;
}

function showNotice(text, ms = 4000) {
  const n = $('notice'); n.textContent = text; n.classList.remove('hidden');
  clearTimeout(n._t); n._t = setTimeout(() => n.classList.add('hidden'), ms);
}

function leaveCall() {
  if (S.ending && S.summary) return showEnded();
  S.ending = true;
  send({ type: 'end' });
  setStatus('thinking', 'Wrapping up…');
  setTimeout(() => showEnded(), S.summary ? 0 : 6000);
}

function closeCall() {
  if (S.recognizer) { const r = S.recognizer; S.recognizer = null; r.stop(); }
  if (S.ws) { const ws = S.ws; S.ws = null; ws.onclose = null; ws.close(); }
  if (S.player) S.player.port.postMessage('flush');
  speechSynthesis.cancel();
  V.speaking = false; V.pre = [];
}

function showEnded() {
  if (!$('ended').classList.contains('hidden')) return;
  closeCall();
  $('call').classList.add('hidden');
  $('ended').classList.remove('hidden');
  const sm = S.summary;
  const box = $('summary'); box.innerHTML = '';
  if (!sm || !sm.answered) { box.innerHTML = '<p class="muted">No answers were scored this time.</p>'; return; }
  box.innerHTML = `<div class="totals">
      <div class="tot"><b>${sm.answered}</b>answered</div>
      <div class="tot"><b>${sm.avg_accuracy}</b>avg accuracy /5</div>
      <div class="tot"><b>${sm.avg_steering}</b>avg steering /5</div></div>`;
  for (const r of sm.results) {
    const row = document.createElement('div'); row.className = 'row';
    row.innerHTML = '<div><span></span><small></small></div><b></b>';
    row.querySelector('span').textContent = r.question;
    row.querySelector('small').textContent = (r.feedback || [])[0] || '';
    row.querySelector('b').textContent = `${r.technical_accuracy} / ${r.steering_control}` +
      (r.followup_score !== undefined ? ` · fu ${r.followup_score}` : '');
    box.appendChild(row);
  }
  const note = document.createElement('p'); note.className = 'hint';
  note.textContent = 'Scores: accuracy / steering (out of 5). Weak answers come back first next time (spaced repetition).';
  box.appendChild(note);
}

// ---------------------------------------------------------------- wiring

function wire() {
  $('persona').onchange = updatePersonaHint;
  $('patience').oninput = (e) => { S.patience = +e.target.value; $('patience-val').textContent = `${(S.patience / 1000).toFixed(1)} s of silence`; localStorage.setItem('iv.patience', S.patience); };
  const savedPatience = +localStorage.getItem('iv.patience');
  if (savedPatience) { $('patience').value = savedPatience; $('patience').oninput({ target: $('patience') }); }
  $('lobby-mic').onclick = $('btn-mic').onclick = () => { S.micOn = !S.micOn; refreshMicUI(); };
  $('lobby-cam').onclick = $('btn-cam').onclick = () => { S.camOn = !S.camOn; refreshCamUI(); };
  $('join').onclick = () => joinCall().catch((e) => { showNotice(`Could not start: ${e.message}`, 8000); });
  $('btn-end').onclick = leaveCall;
  $('btn-skip').onclick = () => { S.player && S.player.port.postMessage('flush'); speechSynthesis.cancel(); send({ type: 'skip' }); };
  $('btn-cc').onclick = () => { S.captionsOn = !S.captionsOn; $('captions').classList.toggle('off', !S.captionsOn); $('btn-cc').classList.toggle('on', S.captionsOn); $('btn-cc').setAttribute('aria-pressed', String(S.captionsOn)); };
  $('btn-type').onclick = () => { $('typebox').classList.toggle('hidden'); if (!$('typebox').classList.contains('hidden')) $('typeinput').focus(); };
  $('typebox').onsubmit = (e) => {
    e.preventDefault();
    const t = $('typeinput').value.trim(); if (!t) return;
    $('typeinput').value = '';
    S.player && S.player.port.postMessage('flush'); speechSynthesis.cancel();
    if (S.mode === 'local') { S.lastSpeechEnd = performance.now(); S.firstAudioAfterTurn = true; }
    send({ type: 'text', text: t });
  };
  $('btn-panel').onclick = () => { const p = $('panel'); p.classList.toggle('hidden'); $('btn-panel').classList.toggle('active', !p.classList.contains('hidden')); };
  $('panel-close').onclick = () => { $('panel').classList.add('hidden'); $('btn-panel').classList.remove('active'); };
  document.querySelectorAll('.tab').forEach((t) => (t.onclick = () => {
    document.querySelectorAll('.tab').forEach((x) => x.classList.toggle('active', x === t));
    $('tab-notes').classList.toggle('hidden', t.dataset.tab !== 'notes');
    $('tab-transcript').classList.toggle('hidden', t.dataset.tab !== 'transcript');
  }));
  $('rejoin').onclick = () => joinCall();
  $('to-lobby').onclick = () => { $('ended').classList.add('hidden'); $('lobby').classList.remove('hidden'); loadConfig(); };
  document.addEventListener('keydown', (e) => {
    if ($('call').classList.contains('hidden') || e.target.tagName === 'INPUT') return;
    if (e.ctrlKey && e.key.toLowerCase() === 'd') { e.preventDefault(); $('btn-mic').click(); }
    else if (e.ctrlKey && e.key.toLowerCase() === 'e') { e.preventDefault(); $('btn-cam').click(); }
    else if (!e.ctrlKey && e.key === 'c') $('btn-cc').click();
    else if (!e.ctrlKey && e.key === 't') { e.preventDefault(); $('btn-type').click(); }
    else if (!e.ctrlKey && e.key === 'n') $('btn-skip').click();
  });
  const clock = () => { $('clock').textContent = new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }); };
  clock(); setInterval(clock, 15000);
  if ('speechSynthesis' in window) speechSynthesis.getVoices();
  for (const [id, val] of [['lobby-mic', S.micOn], ['lobby-cam', S.camOn], ['btn-mic', S.micOn], ['btn-cam', S.camOn], ['btn-cc', S.captionsOn]]) { const b = $(id); if (b) b.setAttribute('aria-pressed', String(val)); }
}

wire();
loadConfig();
startPreview();
