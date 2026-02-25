import React, { useState, useEffect, useCallback } from 'react';
import axios from 'axios';
import { Activity, Thermometer, Volume2, Play, Square, Sparkles, Globe } from 'lucide-react';
import GeminiService from './services/GeminiService';
import TTSService from './services/TTSService';

const STATUS_URL = 'http://127.0.0.1:5000/get_status';
const VIDEO_STREAM_URL = 'http://127.0.0.1:5000/video_feed';

const translations = {
  en: {
    title: 'Pose Master',
    subtitle: 'AI-Powered Fitness Correction',
    exercise: 'Exercise',
    form: 'Form',
    coach: 'Coach AI',
    start: 'START TRAINING',
    stop: 'STOP SESSION',
    standby: 'Camera Standby',
    pressStart: 'Press Start to Begin',
    voiceActive: 'Voice Feedback Active',
    waiting: 'Waiting for movement...',
    getReady: 'Get ready for your workout!',
    starting: "Starting session... Let's go!",
    idle: 'Idle',
    status: 'Status'
  },
  ta: {
    title: 'போஸ் மாஸ்டர்',
    subtitle: 'AI-ஆல் இயக்கப்படும் உடற்பயிற்சி திருத்தம்',
    exercise: 'உடற்பயிற்சி',
    form: 'நிலை',
    coach: 'AI பயிற்சியாளர்',
    start: 'பயிற்சியைத் தொடங்கு',
    stop: 'பயிற்சியை நிறுத்து',
    standby: 'கேமரா காத்திருப்பில் உள்ளது',
    pressStart: 'தொடங்க அழுத்தவும்',
    voiceActive: 'குரல் பின்னூட்டம் செயலில் உள்ளது',
    waiting: 'இயக்கத்திற்காக காத்திருக்கிறது...',
    getReady: 'உடற்பயிற்சிக்கு தயாராகுங்கள்!',
    starting: 'பயிற்சி தொடங்குகிறது... ஆரம்பிக்கலாம்!',
    idle: 'செயலற்றது',
    status: 'நிலை'
  },
  si: {
    title: 'පෝස් මාස්ටර්',
    subtitle: 'AI මඟින් ක්‍රියාත්මක වන ව්‍යායාම නිවැරදි කිරීම්',
    exercise: 'ව්‍යායාමය',
    form: 'ඉරියව්ව',
    coach: 'AI පුහුණුකරු',
    start: 'පුහුණුව අරඹන්න',
    stop: 'පුහුණුව නවත්වන්න',
    standby: 'කැමරාව සූදානම් වෙමින් පවතී',
    pressStart: 'ආරම්භ කිරීමට ඔබන්න',
    voiceActive: 'හඬ ප්‍රතිපෝෂණය සක්‍රීයයි',
    waiting: 'චලනයන් සඳහා රැඳී සිටී...',
    getReady: 'ඔබේ ව්‍යායාමයට සූදානම් වන්න!',
    starting: 'සැසිය ආරම්භ වේ... යමු!',
    idle: 'අක්‍රීයයි',
    status: 'තත්ත්වය'
  }
};

function App() {
  const [language, setLanguage] = useState('en');
  const t = translations[language];

  const [isProcessing, setIsProcessing] = useState(false);
  const [lastFeedback, setLastFeedback] = useState(t.waiting);
  const [geminiFeedback, setGeminiFeedback] = useState(t.getReady);
  const [exerciseType, setExerciseType] = useState('None');
  const [status, setStatus] = useState(t.idle);
  const [streamUrl, setStreamUrl] = useState('');

  // Update initial messages when language changes
  useEffect(() => {
    if (!isProcessing) {
      setLastFeedback(t.waiting);
      setGeminiFeedback(t.getReady);
      setStatus(t.idle);
    }
  }, [language, t]);

  // Poll status from backend
  const pollStatus = useCallback(async () => {
    if (!isProcessing) return;

    try {
      const response = await axios.get(STATUS_URL);
      const { exercise_type, feedback, status: backendStatus } = response.data;

      if (feedback !== lastFeedback || exercise_type !== exerciseType) {
        setExerciseType(exercise_type);
        setLastFeedback(feedback);
        setStatus(backendStatus);

        if (backendStatus === 'Bad') {
          const aiMsg = await GeminiService.getFeedback(exercise_type, feedback, language);
          setGeminiFeedback(aiMsg);
          TTSService.speak(aiMsg, language);
        }
      }
    } catch (error) {
      console.error("Status Polling Error:", error);
    }
  }, [isProcessing, lastFeedback, exerciseType, language]);

  useEffect(() => {
    let interval;
    if (isProcessing) {
      setStreamUrl(`${VIDEO_STREAM_URL}?t=${new Date().getTime()}`);
      interval = setInterval(pollStatus, 500);
    } else {
      setStreamUrl('');
    }
    return () => clearInterval(interval);
  }, [isProcessing, pollStatus]);

  const toggleProcessing = () => {
    if (isProcessing) {
      setIsProcessing(false);
      TTSService.stop();
    } else {
      setIsProcessing(true);
      setGeminiFeedback(t.starting);
      TTSService.speak(t.starting, language);
    }
  };

  return (
    <div className="min-h-screen bg-cyber-dark text-white p-4 md:p-8 max-w-7xl mx-auto flex flex-col items-center overflow-x-hidden">
      <header className="w-full flex flex-col md:flex-row items-center justify-between mb-8 md:mb-12 gap-6">
        <div className="flex-1 hidden md:block"></div>
        <div className="text-center">
          <h1 className="text-3xl md:text-5xl font-extrabold bg-gradient-to-r from-cyber-cyan to-cyber-purple bg-clip-text text-transparent flex items-center justify-center gap-3 md:gap-4">
            {t.title} <Sparkles size={32} className="text-cyber-cyan md:w-12 md:h-12" />
          </h1>
          <p className="text-white/40 text-xs md:text-sm mt-2 uppercase tracking-[0.2em] font-medium">{t.subtitle}</p>
        </div>

        <div className="flex-1 flex justify-center md:justify-end">
          <div className="bg-white/5 backdrop-blur-md border border-white/10 rounded-xl p-1 flex items-center gap-1 shadow-lg">
            <div className="p-2 text-cyber-cyan">
              <Globe size={18} />
            </div>
            <select
              value={language}
              onChange={(e) => setLanguage(e.target.value)}
              className="bg-transparent text-sm font-bold pr-4 outline-none cursor-pointer"
            >
              <option value="en" className="bg-cyber-dark">English</option>
              <option value="ta" className="bg-cyber-dark">தமிழ் (Tamil)</option>
              <option value="si" className="bg-cyber-dark">සිංහල (Sinhala)</option>
            </select>
          </div>
        </div>
      </header>

      <div className="grid grid-cols-1 lg:grid-cols-[1fr,350px] gap-6 md:gap-8 w-full">
        {/* Video Area */}
        <div className="relative rounded-2xl md:rounded-3xl overflow-hidden bg-cyber-gray shadow-[0_0_50px_rgba(0,243,255,0.1)] border border-white/5 flex items-center justify-center aspect-video lg:h-[70vh]">
          {isProcessing && streamUrl ? (
            <center><img
              src={streamUrl}
              alt="Live Video Feed"
              className="w-full h-full object-cover center"
              onError={(e) => {
                console.error("Stream error, retrying...");
                setTimeout(() => {
                  setStreamUrl(`${VIDEO_STREAM_URL}?t=${new Date().getTime()}`);
                }, 1000);
              }}
            /></center>
          ) : (
            <div className="text-center p-6 md:p-10">
              <div className="w-16 h-16 md:w-20 md:h-20 bg-white/5 rounded-full flex items-center justify-center mx-auto mb-6 border border-white/10">
                <Play size={32} className="text-white/20 ml-1" />
              </div>
              <p className="text-white/40 font-bold uppercase tracking-widest text-sm md:text-base">{t.standby}</p>
              <p className="text-white/20 text-xs mt-2 italic">{t.pressStart}</p>
            </div>
          )}

          {/* Mobile Overlay Stat */}
          {isProcessing && (
            <div className="absolute top-4 left-4 bg-black/60 backdrop-blur-md px-3 py-1 rounded-lg border border-white/10 lg:hidden">
              <span className="text-[10px] text-cyber-cyan uppercase font-bold tracking-tighter block leading-none">{t.status}</span>
              <span className={`text-xs font-bold leading-none ${status === 'Good' ? 'text-green-400' : 'text-red-400'}`}>
                {status}
              </span>
            </div>
          )}
        </div>

        {/* Stats Panel */}
        <div className="flex flex-col gap-4 md:gap-6 h-full">
          <div className="grid grid-cols-2 lg:grid-cols-1 gap-4 md:gap-6">
            <div className="bg-white/5 backdrop-blur-xl border border-white/10 rounded-xl md:rounded-2xl p-4 md:p-6 shadow-xl transition-all hover:border-cyber-cyan/30">
              <h3 className="text-[10px] md:text-xs font-bold text-cyber-cyan uppercase tracking-widest mb-2 md:mb-4 flex items-center gap-2">
                <Activity size={14} className="md:w-4 md:h-4" /> {t.exercise}
              </h3>
              <p className="text-lg md:text-2xl font-black text-cyber-cyan truncate leading-tight">
                {exerciseType.toUpperCase()}
              </p>
            </div>

            <div className="bg-white/5 backdrop-blur-xl border border-white/10 rounded-xl md:rounded-2xl p-4 md:p-6 shadow-xl transition-all hover:border-cyber-cyan/30">
              <h3 className="text-[10px] md:text-xs font-bold text-cyber-cyan uppercase tracking-widest mb-2 md:mb-4 flex items-center gap-2">
                <Thermometer size={14} className="md:w-4 md:h-4" /> {t.form}
              </h3>
              <p className="text-sm md:text-xl font-bold truncate leading-tight mb-2">{lastFeedback}</p>
              <span className={`px-4 py-1 rounded-full text-[9px] md:text-xs font-black uppercase tracking-wider ${status === 'Good' ? 'bg-green-500/20 text-green-400' : 'bg-red-500/20 text-red-400'
                }`}>
                {status}
              </span>
            </div>
          </div>

          <div className="bg-gradient-to-br from-cyber-purple/20 to-blue-500/5 backdrop-blur-xl border-l-[6px] border-cyber-purple rounded-xl md:rounded-2xl p-4 md:p-6 shadow-xl relative overflow-hidden group">
            <div className="absolute top-0 right-0 p-2 opacity-10 group-hover:opacity-20 transition-opacity">
              <Sparkles size={40} className="text-cyber-purple" />
            </div>
            <h3 className="text-[10px] md:text-xs font-bold text-cyber-purple uppercase tracking-widest mb-2 md:mb-4 flex items-center gap-2">
              <Sparkles size={14} className="md:w-4 md:h-4" /> {t.coach}
            </h3>
            <p className="text-[13px] md:text-lg font-medium italic leading-relaxed text-white/90 relative z-10">
              "{geminiFeedback}"
            </p>
            <div className="mt-3 md:mt-4 flex items-center gap-2 text-cyber-purple/80">
              <Volume2 size={16} />
              <span className="text-[9px] md:text-[10px] font-black uppercase tracking-tighter">{t.voiceActive}</span>
            </div>
          </div>

          <button
            className={`mt-4 lg:mt-auto w-full py-4 md:py-5 rounded-xl md:rounded-2xl font-black text-sm md:text-lg transition-all transform active:scale-95 ${isProcessing
              ? 'bg-red-500 text-white hover:bg-red-600 shadow-lg'
              : 'bg-cyber-cyan text-black hover:shadow-neon shadow-neon'
              } flex items-center justify-center gap-3`}
            onClick={toggleProcessing}
          >
            {isProcessing ? (
              <><Square size={20} className="md:w-6 md:h-6" fill="currentColor" /> {t.stop}</>
            ) : (
              <><Play size={20} className="md:w-6 md:h-6" fill="currentColor" /> {t.start}</>
            )}
          </button>
        </div>
      </div>

      <footer className="mt-auto pt-16 pb-8 text-white/10 text-[10px] uppercase tracking-[0.3em] font-bold">
        &copy; 2026 Pose Master v1.3 / Multi-lingual Support
      </footer>
    </div>
  );
}

export default App;
