class TTSService {
    constructor() {
        this.synth = window.speechSynthesis;
        this.isSpeaking = false;
        this.voices = [];

        // Load voices
        const loadVoices = () => {
            this.voices = this.synth.getVoices();
        };

        if (this.synth.onvoiceschanged !== undefined) {
            this.synth.onvoiceschanged = loadVoices;
        }
        loadVoices();
    }

    getBestVoice(langCode) {
        const voices = this.synth.getVoices();
        const langMap = {
            'en': 'en-US',
            'ta': 'ta-IN',
            'si': 'si-LK'
        };
        const target = langMap[langCode] || langCode;

        let voice = voices.find(v => v.lang === target);
        if (!voice) {
            voice = voices.find(v => v.lang.startsWith(langCode));
        }
        return voice;
    }

    speak(text, lang = 'en') {
        if (!this.synth) return;

        // Stop current speech to avoid overlap
        this.synth.cancel();

        const utterance = new SpeechSynthesisUtterance(text);
        const voice = this.getBestVoice(lang);

        if (voice) {
            utterance.voice = voice;
        } else {
            console.warn(`No native voice found for ${lang}. Using default.`);
            const langMap = {
                'en': 'en-US',
                'ta': 'ta-IN',
                'si': 'si-LK'
            };
            utterance.lang = langMap[lang] || lang;
        }

        utterance.rate = 0.9;
        utterance.pitch = 1.0;
        utterance.volume = 1.0;

        utterance.onstart = () => {
            this.isSpeaking = true;
        };

        utterance.onend = () => {
            this.isSpeaking = false;
        };

        this.synth.speak(utterance);
    }

    stop() {
        if (this.synth) {
            this.synth.cancel();
        }
    }
}

export default new TTSService();
