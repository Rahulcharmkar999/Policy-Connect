/**
 * Policy Connect Sahayak (HelpAI) Chatbot Widget & Voice Conversation
 */

let chatHistory = [];
let helpaiSessionId = localStorage.getItem('pc_helpai_session') || '';
let helpaiHistoryLoaded = false;
let voiceAutoSpeak = true;
let continuousVoiceMode = false;
let voiceRecognition = null;
let isListeningVoice = false;
let isSpeakingVoice = false;

const SPEECH_LOCALE_MAP = {
    en: 'en-IN', hi: 'hi-IN', hinglish: 'hi-IN', bundeli: 'hi-IN',
    mr: 'mr-IN', ta: 'ta-IN', te: 'te-IN', bn: 'bn-IN',
    gu: 'gu-IN', kn: 'kn-IN', ml: 'ml-IN', pa: 'pa-IN'
};

function getSpeechLocale(overrideLang) {
    const sel = document.getElementById('chatbotLangSelect');
    const chosen = overrideLang || (sel && sel.value !== 'auto' ? sel.value : '') || document.documentElement.lang || 'en';
    const code = chosen.toLowerCase();
    return SPEECH_LOCALE_MAP[code] || SPEECH_LOCALE_MAP[code.slice(0, 2)] || 'en-IN';
}

function stopSpeaking() {
    if ('speechSynthesis' in window) {
        window.speechSynthesis.cancel();
    }
    isSpeakingVoice = false;
}

function pauseOrResumeSpeech(btn) {
    if (!('speechSynthesis' in window)) return;
    if (window.speechSynthesis.paused) {
        window.speechSynthesis.resume();
        if (btn) btn.innerHTML = '<i class="fa-solid fa-pause"></i>';
    } else if (window.speechSynthesis.speaking) {
        window.speechSynthesis.pause();
        if (btn) btn.innerHTML = '<i class="fa-solid fa-play"></i>';
    }
}

function speakText(text, detectedLang) {
    if (!('speechSynthesis' in window) || !text) return;
    stopSpeaking();
    if (isListeningVoice && voiceRecognition) {
        try { voiceRecognition.stop(); } catch {}
    }

    const clean = text.replace(/[•|*`#]/g, ', ').replace(/https?:\/\/\S+/g, '').trim();
    if (!clean) return;

    const utter = new SpeechSynthesisUtterance(clean);
    const locale = getSpeechLocale(detectedLang);
    utter.lang = locale;
    utter.rate = 0.96;

    const voices = window.speechSynthesis.getVoices();
    const exact = voices.find(v => v.lang && v.lang.toLowerCase().startsWith(locale.toLowerCase().slice(0, 2)));
    if (exact) utter.voice = exact;

    utter.onstart = () => { isSpeakingVoice = true; };
    utter.onend = () => {
        isSpeakingVoice = false;
        if (continuousVoiceMode) {
            const panel = document.getElementById('chatbotPanel');
            if (panel && panel.classList.contains('open') && !panel.classList.contains('minimized')) {
                setTimeout(() => startVoiceRecognition(), 350);
            }
        }
    };
    utter.onerror = () => { isSpeakingVoice = false; };

    window.speechSynthesis.speak(utter);
}

function speakMessageBtn(btn) {
    const msgEl = btn.closest('.chat-msg');
    if (!msgEl) return;
    const textEl = msgEl.querySelector('.chat-msg-text') || msgEl.querySelector('div');
    if (textEl) speakText(textEl.textContent);
}

function toggleVoiceOutput() {
    voiceAutoSpeak = !voiceAutoSpeak;
    const btn = document.getElementById('chatbotVoiceToggle');
    if (btn) {
        btn.classList.toggle('active', voiceAutoSpeak);
        btn.innerHTML = voiceAutoSpeak
            ? '<i class="fa-solid fa-volume-high"></i>'
            : '<i class="fa-solid fa-volume-xmark"></i>';
    }
    if (!voiceAutoSpeak) stopSpeaking();
}

function toggleContinuousVoice() {
    continuousVoiceMode = !continuousVoiceMode;
    const btn = document.getElementById('chatbotHandsFreeBtn');
    if (btn) btn.classList.toggle('active', continuousVoiceMode);
    if (continuousVoiceMode) {
        setVoiceStatus('Continuous Voice Mode ON — Speak your question.');
        if (!isListeningVoice && !isSpeakingVoice) startVoiceRecognition();
    } else {
        setVoiceStatus('');
        if (isListeningVoice && voiceRecognition) voiceRecognition.stop();
    }
}

function setVoiceStatus(msg) {
    const el = document.getElementById('chatbotVoiceStatus');
    if (!el) return;
    if (msg) {
        el.textContent = msg;
        el.style.display = 'block';
    } else {
        el.style.display = 'none';
    }
}

function startVoiceRecognition() {
    const SpeechRec = window.SpeechRecognition || window.webkitSpeechRecognition;
    const micBtn = document.getElementById('chatbotMicBtn');
    const input = document.getElementById('chatbotInput');

    if (!SpeechRec) {
        setVoiceStatus('Voice input requires Chrome or Edge. You can still type your question.');
        return;
    }
    if (isListeningVoice) return;

    stopSpeaking();
    voiceRecognition = new SpeechRec();
    voiceRecognition.lang = getSpeechLocale();
    voiceRecognition.interimResults = false;
    voiceRecognition.maxAlternatives = 1;

    voiceRecognition.onstart = () => {
        isListeningVoice = true;
        if (micBtn) micBtn.classList.add('listening');
        setVoiceStatus(continuousVoiceMode ? 'Listening (Continuous Mode)... Tap mic to stop' : 'Listening... Speak your question now');
    };

    voiceRecognition.onresult = (event) => {
        const transcript = event.results[0][0].transcript.trim();
        if (transcript && input) {
            input.value = transcript;
            sendChatbotMessage();
        }
    };

    voiceRecognition.onerror = (event) => {
        if (event && event.error === 'not-allowed') {
            continuousVoiceMode = false;
            const hf = document.getElementById('chatbotHandsFreeBtn');
            if (hf) hf.classList.remove('active');
            setVoiceStatus('Microphone permission denied. Please allow mic access or type below.');
        } else {
            setVoiceStatus('Could not hear clearly. Tap mic and try again.');
        }
        setTimeout(() => setVoiceStatus(''), 3200);
    };

    voiceRecognition.onend = () => {
        isListeningVoice = false;
        if (micBtn) micBtn.classList.remove('listening');
        if (!continuousVoiceMode) {
            setTimeout(() => setVoiceStatus(''), 600);
        }
    };

    try {
        voiceRecognition.start();
    } catch (e) {
        setVoiceStatus('Unable to start microphone. Please try again.');
    }
}

function toggleVoiceInput() {
    if (isListeningVoice && voiceRecognition) {
        continuousVoiceMode = false;
        const hf = document.getElementById('chatbotHandsFreeBtn');
        if (hf) hf.classList.remove('active');
        voiceRecognition.stop();
        setVoiceStatus('');
        return;
    }
    startVoiceRecognition();
}

function minimizeChatbot() {
    const panel = document.getElementById('chatbotPanel');
    if (!panel) return;
    panel.classList.toggle('minimized');
}

function toggleChatbot() {
    const panel = document.getElementById('chatbotPanel');
    const input = document.getElementById('chatbotInput');
    if (!panel) return;
    panel.classList.remove('minimized');
    const isOpen = panel.classList.toggle('open');
    if (isOpen) {
        if (!helpaiHistoryLoaded) loadChatbotHistory();
        if (input) setTimeout(() => input.focus(), 60);
    } else {
        stopSpeaking();
        continuousVoiceMode = false;
        const hf = document.getElementById('chatbotHandsFreeBtn');
        if (hf) hf.classList.remove('active');
        if (isListeningVoice && voiceRecognition) voiceRecognition.stop();
    }
}

function appendBotMessage(box, data) {
    const botDiv = document.createElement('div');
    botDiv.className = 'chat-msg bot';

    const replyText = document.createElement('div');
    replyText.className = 'chat-msg-text';
    replyText.style.whiteSpace = 'pre-line';
    replyText.textContent = data.reply;
    botDiv.appendChild(replyText);

    const ctrlRow = document.createElement('div');
    ctrlRow.className = 'chat-msg-controls';

    const speakBtn = document.createElement('button');
    speakBtn.type = 'button';
    speakBtn.className = 'chat-speak-btn';
    speakBtn.title = 'Listen / Repeat';
    speakBtn.innerHTML = '<i class="fa-solid fa-volume-high"></i> Listen';
    speakBtn.onclick = () => speakText(data.reply, data.detected_lang);
    ctrlRow.appendChild(speakBtn);

    const pauseBtn = document.createElement('button');
    pauseBtn.type = 'button';
    pauseBtn.className = 'chat-speak-btn';
    pauseBtn.title = 'Play / Pause';
    pauseBtn.innerHTML = '<i class="fa-solid fa-pause"></i>';
    pauseBtn.onclick = () => pauseOrResumeSpeech(pauseBtn);
    ctrlRow.appendChild(pauseBtn);

    const stopBtn = document.createElement('button');
    stopBtn.type = 'button';
    stopBtn.className = 'chat-speak-btn';
    stopBtn.title = 'Stop Voice';
    stopBtn.innerHTML = '<i class="fa-solid fa-stop"></i>';
    stopBtn.onclick = () => stopSpeaking();
    ctrlRow.appendChild(stopBtn);

    if (data.message_id) {
        const upBtn = document.createElement('button');
        upBtn.type = 'button';
        upBtn.className = 'chat-feedback-btn';
        upBtn.title = 'Helpful';
        upBtn.innerHTML = '<i class="fa-regular fa-thumbs-up"></i>';
        upBtn.onclick = () => sendChatFeedback(data.message_id, 'helpful', upBtn, downBtn);

        const downBtn = document.createElement('button');
        downBtn.type = 'button';
        downBtn.className = 'chat-feedback-btn';
        downBtn.title = 'Not Helpful';
        downBtn.innerHTML = '<i class="fa-regular fa-thumbs-down"></i>';
        downBtn.onclick = () => sendChatFeedback(data.message_id, 'not_helpful', upBtn, downBtn);

        ctrlRow.appendChild(upBtn);
        ctrlRow.appendChild(downBtn);
    }
    botDiv.appendChild(ctrlRow);

    if (data.schemes && data.schemes.length) {
        const linksWrap = document.createElement('div');
        linksWrap.className = 'chat-scheme-links';
        data.schemes.forEach(s => {
            const row = document.createElement('div');
            row.className = 'chat-scheme-pill';
            row.innerHTML = `
                <a href="/scheme/${s.id}/">${s.title}</a>
                <a href="${s.official_url}" target="_blank" rel="noopener noreferrer" title="${tStr('open_official_website', 'Open Official Website')}">
                    ${tStr('official', 'Official')} <i class="fa-solid fa-arrow-up-right-from-square"></i>
                </a>`;
            linksWrap.appendChild(row);
        });
        botDiv.appendChild(linksWrap);
    }

    if (data.sources && data.sources.length) {
        const srcWrap = document.createElement('div');
        srcWrap.className = 'chat-sources-row';
        srcWrap.innerHTML = '<span class="chat-sources-label"><i class="fa-solid fa-shield-check"></i> Sources:</span> ' +
            data.sources.map(src => `<span class="chat-source-tag">${src.title}</span>`).join(' ');
        botDiv.appendChild(srcWrap);
    }

    box.appendChild(botDiv);
    box.scrollTop = box.scrollHeight;
}

async function loadChatbotHistory() {
    helpaiHistoryLoaded = true;
    const box = document.getElementById('chatbotMessages');
    if (!box) return;
    try {
        const res = await fetch('/api/chatbot/history/');
        const data = await res.json();
        if (data.session_id) {
            helpaiSessionId = data.session_id;
            localStorage.setItem('pc_helpai_session', helpaiSessionId);
        }
        if (data.messages && data.messages.length) {
            chatHistory = [];
            data.messages.forEach(m => {
                chatHistory.push({ role: m.role, content: m.content });
                if (m.role === 'user') {
                    const uDiv = document.createElement('div');
                    uDiv.className = 'chat-msg user';
                    uDiv.textContent = m.content;
                    box.appendChild(uDiv);
                } else {
                    appendBotMessage(box, {
                        reply: m.content,
                        message_id: m.id,
                        detected_lang: m.detected_lang,
                        sources: m.sources || [],
                        schemes: [],
                    });
                }
            });
            box.scrollTop = box.scrollHeight;
        }
    } catch (e) {
        console.error('History load error', e);
    }
}

async function clearChatbotHistory() {
    stopSpeaking();
    chatHistory = [];
    const box = document.getElementById('chatbotMessages');
    if (box) {
        const firstWelcome = box.querySelector('.chat-msg.bot');
        box.innerHTML = '';
        if (firstWelcome) box.appendChild(firstWelcome);
    }
    try {
        await fetch('/api/chatbot/history/?clear=1', { method: 'POST' });
    } catch (e) {
        console.error('Clear chat error', e);
    }
}

async function sendChatFeedback(messageId, rating, upBtn, downBtn) {
    try {
        await fetch('/api/chatbot/feedback/', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ message_id: messageId, rating })
        });
        if (upBtn) upBtn.classList.toggle('active', rating === 'helpful');
        if (downBtn) downBtn.classList.toggle('active', rating === 'not_helpful');
    } catch (e) {
        console.error('Feedback error', e);
    }
}

function askChatbotQuick(question) {
    const input = document.getElementById('chatbotInput');
    if (!input) return;
    input.value = question;
    sendChatbotMessage();
}

async function sendChatbotMessage(event) {
    if (event) event.preventDefault();
    const input = document.getElementById('chatbotInput');
    const box = document.getElementById('chatbotMessages');
    if (!input || !box) return;

    const text = input.value.trim();
    if (!text) return;

    const modeSel = document.getElementById('chatbotModeSelect');
    const langSel = document.getElementById('chatbotLangSelect');
    const responseMode = modeSel ? modeSel.value : 'auto';
    const chatLang = langSel ? langSel.value : 'auto';

    const userDiv = document.createElement('div');
    userDiv.className = 'chat-msg user';
    userDiv.textContent = text;
    box.appendChild(userDiv);
    input.value = '';

    const typingDiv = document.createElement('div');
    typingDiv.className = 'chat-msg bot chat-typing';
    typingDiv.innerHTML = '<span class="typing-dots"><span></span><span></span><span></span></span> Thinking...';
    box.appendChild(typingDiv);
    box.scrollTop = box.scrollHeight;

    try {
        const res = await fetch('/api/chatbot/', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                message: text,
                history: chatHistory.slice(-8),
                response_mode: responseMode,
                chat_lang: chatLang,
                session_id: helpaiSessionId
            })
        });
        const data = await res.json();
        typingDiv.remove();

        if (data.session_id) {
            helpaiSessionId = data.session_id;
            localStorage.setItem('pc_helpai_session', helpaiSessionId);
        }

        chatHistory.push({ role: 'user', content: text });
        if (data.reply) {
            chatHistory.push({ role: 'assistant', content: data.reply });
        }

        appendBotMessage(box, data);

        if (voiceAutoSpeak && data.reply) {
            speakText(data.reply, data.detected_lang);
        }
    } catch (err) {
        typingDiv.remove();
        const errDiv = document.createElement('div');
        errDiv.className = 'chat-msg bot';
        errDiv.textContent = tStr('helpai_error', 'Sorry, I am unable to respond right now. Please try again.');
        box.appendChild(errDiv);
    }
}
