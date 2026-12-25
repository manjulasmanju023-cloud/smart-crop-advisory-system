/**
 * Smart Crop Advisory System - Multilingual Voice Assistant
 * Supports Kannada (kn-IN), Hindi (hi-IN), Telugu (te-IN), Tamil (ta-IN), and English (en-IN)
 * Integrated seamlessly across all 6 core modules.
 */

(function () {
    'use strict';

    // State
    let currentLanguage = localStorage.getItem('smart_crop_voice_lang') || 'kn-IN';
    let recognition = null;
    let isListening = false;
    let isSpeaking = false;
    let lastSpokenText = '';
    let voiceContext = {
        last_crop: null,
        last_district: null,
        current_module: window.CURRENT_MODULE || 'general'
    };

    const LANGUAGE_CONFIG = {
        'kn-IN': {
            label: 'ಕನ್ನಡ',
            name: 'Kannada',
            placeholder: 'ನಿಮ್ಮ ಕೃಷಿ ಪ್ರಶ್ನೆಯನ್ನು ಮಾತನಾಡಿ ಅಥವಾ ಟೈಪ್ ಮಾಡಿ...',
            listening: '🎙️ ಕೇಳಿಸಿಕೊಳ್ಳಲಾಗುತ್ತಿದೆ... ಮಾತನಾಡಿ...',
            processing: '⏳ ಪ್ರಕ್ರಿಯೆಗೊಳಿಸಲಾಗುತ್ತಿದೆ...',
            ready: 'ಮೈಕ್ರೊಫೋನ್ ಒತ್ತಿ ಮಾತನಾಡಿ',
            stop: '⏹️ ನಿಲ್ಲಿಸಿ',
            repeat: '🔊 ಪುನರಾವರ್ತಿಸಿ'
        },
        'hi-IN': {
            label: 'हिंदी',
            name: 'Hindi',
            placeholder: 'अपनी खेती का सवाल बोलें या टाइप करें...',
            listening: '🎙️ सुन रहे हैं... कृपया बोलें...',
            processing: '⏳ उत्तर तैयार हो रहा है...',
            ready: 'माइक दबाकर बोलें',
            stop: '⏹️ रोकें',
            repeat: '🔊 दोहराएं'
        },
        'te-IN': {
            label: 'తెలుగు',
            name: 'Telugu',
            placeholder: 'మీ వ్యవసాయ ప్రశ్నను మాట్లాడండి లేదా టైప్ చేయండి...',
            listening: '🎙️ వింటున్నాము... దయచేసి మాట్లాడండి...',
            processing: '⏳ సమాధానం సిద్ధమవుతోంది...',
            ready: 'మైక్ నొక్కి మాట్లాడండి',
            stop: '⏹️ ఆపండి',
            repeat: '🔊 మళ్ళీ వినండి'
        },
        'ta-IN': {
            label: 'தமிழ்',
            name: 'Tamil',
            placeholder: 'உங்கள் விவசாயக் கேள்வியைப் பேசுங்கள் அல்லது தட்டச்சு செய்யுங்கள்...',
            listening: '🎙️ கேட்கிறது... பேசுங்கள்...',
            processing: '⏳ பதில் தயாராகிறது...',
            ready: 'மைக்கை அழுத்திப் பேசுங்கள்',
            stop: '⏹️ நிறுத்து',
            repeat: '🔊 மீண்டும் கேள்'
        },
        'en-IN': {
            label: 'English',
            name: 'English',
            placeholder: 'Ask your farming question by voice or type...',
            listening: '🎙️ Listening... Please speak now...',
            processing: '⏳ Querying agricultural system...',
            ready: 'Click mic to speak',
            stop: '⏹️ Stop Audio',
            repeat: '🔊 Replay Audio'
        }
    };

    // Auto-detect script language
    function detectLanguageFromText(text) {
        if (!text) return currentLanguage;
        for (let i = 0; i < text.length; i++) {
            const code = text.charCodeAt(i);
            if (code >= 0x0C80 && code <= 0x0CFF) return 'kn-IN';
            if (code >= 0x0900 && code <= 0x097F) return 'hi-IN';
            if (code >= 0x0C00 && code <= 0x0C7F) return 'te-IN';
            if (code >= 0x0B80 && code <= 0x0BFF) return 'ta-IN';
        }
        return currentLanguage;
    }

    // Initialize Voice Dock UI
    function initVoiceUI() {
        if (document.getElementById('smart-voice-dock')) return;

        const dock = document.createElement('div');
        dock.id = 'smart-voice-dock';
        dock.innerHTML = `
            <style>
                #smart-voice-dock {
                    position: fixed;
                    bottom: 24px;
                    right: 24px;
                    z-index: 99999;
                    font-family: 'Segoe UI', system-ui, -apple-system, sans-serif;
                }
                .voice-fab-trigger {
                    width: 58px;
                    height: 58px;
                    border-radius: 50%;
                    background: linear-gradient(135deg, #059669 0%, #047857 100%);
                    color: white;
                    border: none;
                    box-shadow: 0 6px 20px rgba(5, 150, 105, 0.45);
                    cursor: pointer;
                    display: flex;
                    align-items: center;
                    justify-content: center;
                    font-size: 26px;
                    transition: all 0.25s ease;
                    position: relative;
                }
                .voice-fab-trigger:hover {
                    transform: scale(1.08);
                    box-shadow: 0 10px 25px rgba(5, 150, 105, 0.55);
                }
                .voice-fab-pulse {
                    position: absolute;
                    width: 100%;
                    height: 100%;
                    border-radius: 50%;
                    border: 2px solid #34d399;
                    animation: fabPulse 2s infinite;
                    pointer-events: none;
                }
                @keyframes fabPulse {
                    0% { transform: scale(1); opacity: 0.8; }
                    100% { transform: scale(1.6); opacity: 0; }
                }
                .voice-popup-panel {
                    display: none;
                    position: absolute;
                    bottom: 70px;
                    right: 0;
                    width: 360px;
                    max-width: calc(100vw - 40px);
                    background: #ffffff;
                    border-radius: 20px;
                    box-shadow: 0 15px 40px rgba(0, 0, 0, 0.18);
                    border: 1.5px solid #d1fae5;
                    overflow: hidden;
                    animation: slideUpVoice 0.3s cubic-bezier(0.16, 1, 0.3, 1);
                }
                @keyframes slideUpVoice {
                    from { opacity: 0; transform: translateY(15px); }
                    to { opacity: 1; transform: translateY(0); }
                }
                .voice-panel-header {
                    background: linear-gradient(135deg, #064e3b 0%, #047857 100%);
                    color: white;
                    padding: 14px 18px;
                    display: flex;
                    align-items: center;
                    justify-content: space-between;
                }
                .voice-panel-title {
                    font-weight: 700;
                    font-size: 14px;
                    display: flex;
                    align-items: center;
                    gap: 8px;
                }
                .voice-panel-close {
                    background: transparent;
                    border: none;
                    color: white;
                    font-size: 18px;
                    cursor: pointer;
                    opacity: 0.85;
                }
                .voice-panel-close:hover { opacity: 1; }
                .voice-panel-body {
                    padding: 16px;
                }
                .voice-lang-bar {
                    display: flex;
                    gap: 6px;
                    overflow-x: auto;
                    padding-bottom: 8px;
                    margin-bottom: 12px;
                    border-bottom: 1px solid #f1f5f9;
                }
                .voice-lang-pill {
                    background: #f1f5f9;
                    border: 1px solid #e2e8f0;
                    padding: 5px 10px;
                    border-radius: 9999px;
                    font-size: 12px;
                    font-weight: 700;
                    cursor: pointer;
                    white-space: nowrap;
                    color: #475569;
                    transition: all 0.2s;
                }
                .voice-lang-pill.active {
                    background: #ecfdf5;
                    border-color: #059669;
                    color: #047857;
                }
                .voice-status-box {
                    text-align: center;
                    margin-bottom: 14px;
                }
                .voice-mic-main-btn {
                    width: 64px;
                    height: 64px;
                    border-radius: 50%;
                    background: #f0fdf4;
                    border: 2px solid #059669;
                    color: #059669;
                    font-size: 28px;
                    cursor: pointer;
                    display: inline-flex;
                    align-items: center;
                    justify-content: center;
                    transition: all 0.2s;
                    box-shadow: 0 4px 12px rgba(5, 150, 105, 0.15);
                }
                .voice-mic-main-btn.listening {
                    background: #dc2626;
                    border-color: #b91c1c;
                    color: white;
                    animation: pulseListen 1.2s infinite;
                }
                @keyframes pulseListen {
                    0% { transform: scale(1); box-shadow: 0 0 0 0 rgba(220, 38, 38, 0.6); }
                    70% { transform: scale(1.08); box-shadow: 0 0 0 12px rgba(220, 38, 38, 0); }
                    100% { transform: scale(1); box-shadow: 0 0 0 0 rgba(220, 38, 38, 0); }
                }
                .voice-status-lbl {
                    font-size: 13px;
                    color: #475569;
                    font-weight: 600;
                    margin-top: 8px;
                }
                .voice-text-form {
                    display: flex;
                    gap: 6px;
                    margin-bottom: 12px;
                }
                .voice-text-input {
                    flex: 1;
                    padding: 8px 12px;
                    border: 1.5px solid #d1d5db;
                    border-radius: 10px;
                    font-size: 13px;
                    outline: none;
                }
                .voice-text-input:focus {
                    border-color: #059669;
                }
                .voice-send-btn {
                    background: #059669;
                    color: white;
                    border: none;
                    padding: 8px 14px;
                    border-radius: 10px;
                    cursor: pointer;
                    font-weight: 700;
                    font-size: 13px;
                }
                .voice-response-card {
                    display: none;
                    background: #f8fafc;
                    border-radius: 12px;
                    padding: 12px;
                    border: 1px solid #e2e8f0;
                    margin-top: 10px;
                    max-height: 160px;
                    overflow-y: auto;
                }
                .voice-response-txt {
                    font-size: 13px;
                    color: #0f172a;
                    line-height: 1.5;
                    margin: 0 0 8px 0;
                }
                .voice-response-actions {
                    display: flex;
                    gap: 8px;
                }
                .voice-action-btn {
                    background: white;
                    border: 1px solid #cbd5e1;
                    padding: 4px 10px;
                    border-radius: 8px;
                    font-size: 11px;
                    font-weight: 700;
                    cursor: pointer;
                    color: #334155;
                }
                .voice-action-btn:hover { background: #f1f5f9; }
            </style>

            <!-- Floating Action Button -->
            <button class="voice-fab-trigger" id="voice-fab-btn" onclick="window.SmartCropVoice.togglePanel()" title="Multilingual Voice Assistant">
                <div class="voice-fab-pulse"></div>
                🎤
            </button>

            <!-- Popup Panel -->
            <div class="voice-popup-panel" id="voice-popup-panel">
                <div class="voice-panel-header">
                    <div class="voice-panel-title">
                        <span>🌾</span>
                        <span id="voice-header-title">ಧ್ವನಿ ಸಹಾಯಕ (Voice Assistant)</span>
                    </div>
                    <button class="voice-panel-close" onclick="window.SmartCropVoice.togglePanel()">✕</button>
                </div>

                <div class="voice-panel-body">
                    <!-- Language Switcher Bar -->
                    <div class="voice-lang-bar">
                        <button class="voice-lang-pill" data-lang="kn-IN" onclick="window.SmartCropVoice.setLanguage('kn-IN')">ಕನ್ನಡ</button>
                        <button class="voice-lang-pill" data-lang="hi-IN" onclick="window.SmartCropVoice.setLanguage('hi-IN')">हिंदी</button>
                        <button class="voice-lang-pill" data-lang="te-IN" onclick="window.SmartCropVoice.setLanguage('te-IN')">తెలుగు</button>
                        <button class="voice-lang-pill" data-lang="ta-IN" onclick="window.SmartCropVoice.setLanguage('ta-IN')">தமிழ்</button>
                        <button class="voice-lang-pill" data-lang="en-IN" onclick="window.SmartCropVoice.setLanguage('en-IN')">English</button>
                    </div>

                    <!-- Microphone & Status -->
                    <div class="voice-status-box">
                        <button class="voice-mic-main-btn" id="voice-mic-main" onclick="window.SmartCropVoice.toggleRecording()">
                            🎤
                        </button>
                        <div class="voice-status-lbl" id="voice-status-lbl">ಮೈಕ್ರೊಫೋನ್ ಒತ್ತಿ ಮಾತನಾಡಿ</div>
                    </div>

                    <!-- Manual Input / Transcript -->
                    <form class="voice-text-form" onsubmit="window.SmartCropVoice.submitTextForm(event)">
                        <input type="text" id="voice-text-box" class="voice-text-input" placeholder="ಮಾತನಾಡಿ ಅಥವಾ ಟೈಪ್ ಮಾಡಿ...">
                        <button type="submit" class="voice-send-btn">Ask</button>
                    </form>

                    <!-- Spoken Output Card -->
                    <div class="voice-response-card" id="voice-response-card">
                        <p class="voice-response-txt" id="voice-response-txt"></p>
                        <div class="voice-response-actions">
                            <button type="button" class="voice-action-btn" onclick="window.SmartCropVoice.replayLastSpeech()">🔊 Replay</button>
                            <button type="button" class="voice-action-btn" onclick="window.SmartCropVoice.stopSpeech()">⏹️ Stop</button>
                        </div>
                    </div>
                </div>
            </div>
        `;

        document.body.appendChild(dock);
        updateLanguagePillUI();
    }

    // Update active language UI
    function updateLanguagePillUI() {
        document.querySelectorAll('.voice-lang-pill').forEach(btn => {
            if (btn.getAttribute('data-lang') === currentLanguage) {
                btn.classList.add('active');
            } else {
                btn.classList.remove('active');
            }
        });
        const cfg = LANGUAGE_CONFIG[currentLanguage] || LANGUAGE_CONFIG['en-IN'];
        const input = document.getElementById('voice-text-box');
        if (input) input.placeholder = cfg.placeholder;
        const lbl = document.getElementById('voice-status-lbl');
        if (lbl && !isListening) lbl.textContent = cfg.ready;
    }

    // Toggle popup panel visibility
    function togglePanel() {
        const panel = document.getElementById('voice-popup-panel');
        if (!panel) return;
        const isHidden = (panel.style.display === 'none' || !panel.style.display);
        panel.style.display = isHidden ? 'block' : 'none';
        if (isHidden) {
            updateLanguagePillUI();
        }
    }

    // Set active language
    function setLanguage(lang) {
        currentLanguage = lang;
        localStorage.setItem('smart_crop_voice_lang', lang);
        updateLanguagePillUI();
        if (recognition) {
            recognition.lang = lang;
        }
    }

    // Speech Recognition
    function initRecognition() {
        const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
        if (!SpeechRecognition) {
            alert('Speech Recognition is not supported by this browser. You can type your query in the text box.');
            return null;
        }

        const rec = new SpeechRecognition();
        rec.continuous = false;
        rec.interimResults = true;
        rec.lang = currentLanguage;

        rec.onstart = () => {
            isListening = true;
            const micBtn = document.getElementById('voice-mic-main');
            if (micBtn) micBtn.classList.add('listening');
            const lbl = document.getElementById('voice-status-lbl');
            const cfg = LANGUAGE_CONFIG[currentLanguage] || LANGUAGE_CONFIG['en-IN'];
            if (lbl) lbl.textContent = cfg.listening;
        };

        rec.onresult = (event) => {
            let transcript = '';
            for (let i = event.resultIndex; i < event.results.length; i++) {
                transcript += event.results[i][0].transcript;
            }
            const box = document.getElementById('voice-text-box');
            if (box) box.value = transcript;
        };

        rec.onerror = (event) => {
            console.warn('Speech recognition error:', event.error);
            stopRecording();
            const lbl = document.getElementById('voice-status-lbl');
            if (lbl) lbl.textContent = '⚠️ Voice capture stopped. Click mic to retry.';
        };

        rec.onend = () => {
            stopRecording();
            const box = document.getElementById('voice-text-box');
            const query = box ? box.value.trim() : '';
            if (query) {
                processVoiceQuery(query);
            }
        };

        return rec;
    }

    function toggleRecording() {
        if (isListening) {
            if (recognition) recognition.stop();
            stopRecording();
        } else {
            stopSpeech();
            recognition = initRecognition();
            if (recognition) {
                recognition.lang = currentLanguage;
                recognition.start();
            }
        }
    }

    function stopRecording() {
        isListening = false;
        const micBtn = document.getElementById('voice-mic-main');
        if (micBtn) micBtn.classList.remove('listening');
        const lbl = document.getElementById('voice-status-lbl');
        const cfg = LANGUAGE_CONFIG[currentLanguage] || LANGUAGE_CONFIG['en-IN'];
        if (lbl) lbl.textContent = cfg.ready;
    }

    // Submit Text / Spoken Query
    function submitTextForm(e) {
        if (e) e.preventDefault();
        const box = document.getElementById('voice-text-box');
        const query = box ? box.value.trim() : '';
        if (query) {
            processVoiceQuery(query);
        }
    }

    // Process Voice Query through Backend Router
    async function processVoiceQuery(query) {
        const lbl = document.getElementById('voice-status-lbl');
        const cfg = LANGUAGE_CONFIG[currentLanguage] || LANGUAGE_CONFIG['en-IN'];
        if (lbl) lbl.textContent = cfg.processing;

        // Auto-detect language if different script used
        const detectedLang = detectLanguageFromText(query);
        if (detectedLang !== currentLanguage) {
            setLanguage(detectedLang);
        }

        try {
            const resp = await fetch('/api/voice_assistant', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    question: query,
                    language: currentLanguage,
                    module: window.CURRENT_MODULE || 'general',
                    context: voiceContext
                })
            });

            const data = await resp.json();
            handleAssistantResult(data, query);
        } catch (err) {
            console.error('Voice processing error:', err);
            if (lbl) lbl.textContent = '❌ Error communicating with assistant.';
        }
    }

    // Handle Assistant Result & Dispatch to Active Module
    function handleAssistantResult(data, originalQuery) {
        const lbl = document.getElementById('voice-status-lbl');
        if (lbl) lbl.textContent = '✅ Answer ready!';

        const card = document.getElementById('voice-response-card');
        const txt = document.getElementById('voice-response-txt');
        if (card && txt) {
            card.style.display = 'block';
            txt.textContent = data.answer || 'Answer received.';
        }

        lastSpokenText = data.answer || '';
        if (data.crop) voiceContext.last_crop = data.crop;
        if (data.district) voiceContext.last_district = data.district;

        // Speak aloud
        speakText(lastSpokenText, currentLanguage);

        // Module-specific Actions:
        // 1. Crop Recommendation: Auto-fill inputs if available
        if (window.CURRENT_MODULE === 'crop_recommendation' && data.parsed_parameters) {
            const p = data.parsed_parameters;
            if (document.getElementById('n_input') && p.N !== undefined) document.getElementById('n_input').value = p.N;
            if (document.getElementById('p_input') && p.P !== undefined) document.getElementById('p_input').value = p.P;
            if (document.getElementById('k_input') && p.K !== undefined) document.getElementById('k_input').value = p.K;
            if (document.getElementById('ph_input') && p.ph !== undefined) document.getElementById('ph_input').value = p.ph;
            if (document.getElementById('temp_input') && p.temperature !== undefined) document.getElementById('temp_input').value = p.temperature;
            if (document.getElementById('humidity_input') && p.humidity !== undefined) document.getElementById('humidity_input').value = p.humidity;
            if (document.getElementById('rain_input') && p.rainfall !== undefined) document.getElementById('rain_input').value = p.rainfall;

            // If farmer asked to recommend, auto-trigger form submission
            if (typeof window.submitCropForm === 'function' && (data.intent === 'crop_recommendation' || p.N)) {
                window.submitCropForm();
            }
        }

        // 2. Market Prices: Auto-fill commodity & trigger search
        if (window.CURRENT_MODULE === 'market_prices' && data.crop) {
            const commInput = document.getElementById('commodity') || document.getElementById('commodity_input');
            if (commInput) {
                commInput.value = data.crop;
            }
            const distSelect = document.getElementById('district') || document.getElementById('district_select');
            if (data.district && distSelect) {
                distSelect.value = data.district;
            }
            const searchForm = document.getElementById('marketSearchForm');
            if (searchForm) {
                searchForm.submit();
            }
        }
    }

    // Text-to-Speech (Synthesis)
    function speakText(text, lang) {
        if (!('speechSynthesis' in window)) return;
        window.speechSynthesis.cancel();

        const utterance = new SpeechSynthesisUtterance(text);
        utterance.lang = lang || currentLanguage;
        utterance.rate = 0.95;
        utterance.pitch = 1.0;

        utterance.onstart = () => { isSpeaking = true; };
        utterance.onend = () => { isSpeaking = false; };
        utterance.onerror = () => { isSpeaking = false; };

        // Attempt Indian regional voice matching
        const voices = window.speechSynthesis.getVoices();
        const langCode = (lang || currentLanguage).split('-')[0].toLowerCase();
        const matchedVoice = voices.find(v => v.lang.toLowerCase().includes(langCode));
        if (matchedVoice) {
            utterance.voice = matchedVoice;
        }

        window.speechSynthesis.speak(utterance);
    }

    function stopSpeech() {
        if ('speechSynthesis' in window) {
            window.speechSynthesis.cancel();
            isSpeaking = false;
        }
    }

    function replayLastSpeech() {
        if (lastSpokenText) {
            speakText(lastSpokenText, currentLanguage);
        }
    }

    // Public API for page-level buttons
    window.SmartCropVoice = {
        init: initVoiceUI,
        togglePanel: togglePanel,
        toggleRecording: toggleRecording,
        setLanguage: setLanguage,
        submitTextForm: submitTextForm,
        speakText: speakText,
        stopSpeech: stopSpeech,
        replayLastSpeech: replayLastSpeech,
        askQuestion: processVoiceQuery,
        getCurrentLanguage: () => currentLanguage
    };

    // Auto-initialize when DOM is ready
    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', initVoiceUI);
    } else {
        initVoiceUI();
    }

})();
