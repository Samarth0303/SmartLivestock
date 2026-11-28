import React, { useState, useEffect, useMemo, useRef } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import {
  Activity,
  UserPlus,
  Key,
  Mail,
  User,
  Phone,
  AlertCircle,
  CheckCircle2,
  Globe,
  Volume2,
  VolumeX,
  Play,
  Pause,
  Square
} from 'lucide-react';
import {
  LANGUAGES,
  getTranslation,
  translateError,
  getSavedLanguage,
  saveLanguage,
  getSavedVoiceEnabled,
  saveVoiceEnabled,
  findVoiceForLang
} from '../locales/registrationTranslations';

const RegisterPage = () => {
  const [currentLang, setCurrentLang] = useState(getSavedLanguage);
  const [formData, setFormData] = useState({
    full_name: '',
    email: '',
    password: '',
    confirm_password: '',
    phone: '',
    role: 'FARMER'
  });
  const [errorState, setErrorState] = useState({ key: '', raw: '' });
  const [success, setSuccess] = useState(false);
  const { register, loading } = useAuth();
  const navigate = useNavigate();

  // Voice State (Off by default, specific to Hindi and Marathi)
  const [voiceEnabled, setVoiceEnabled] = useState(getSavedVoiceEnabled);
  const [voiceStatus, setVoiceStatus] = useState('idle'); // 'idle' | 'speaking' | 'paused'
  const [voices, setVoices] = useState([]);
  const utteranceRef = useRef(null);

  const t = (key) => getTranslation(key, currentLang);

  // Check Web Speech API support
  const speechSupported = typeof window !== 'undefined' && 'speechSynthesis' in window;

  // Initialize and listen for available system TTS voices
  useEffect(() => {
    if (!speechSupported) return;

    const updateVoices = () => {
      try {
        const available = window.speechSynthesis.getVoices();
        if (available && available.length > 0) {
          setVoices(available);
        }
      } catch {
        // Safe fallback in restricted environments
      }
    };

    updateVoices();
    window.speechSynthesis.onvoiceschanged = updateVoices;

    // Additional probe for asynchronous voice population in Chromium browsers
    const probeTimer = setTimeout(updateVoices, 250);

    return () => {
      clearTimeout(probeTimer);
      if (window.speechSynthesis) {
        window.speechSynthesis.onvoiceschanged = null;
        window.speechSynthesis.cancel();
      }
    };
  }, [speechSupported]);

  // Find installed voice matching the selected language (Hindi or Marathi)
  const matchingVoice = useMemo(() => {
    if (!speechSupported) return null;
    return findVoiceForLang(currentLang, voices);
  }, [speechSupported, currentLang, voices]);

  // Cleanup speech synthesis on unmount
  useEffect(() => {
    return () => {
      if (typeof window !== 'undefined' && 'speechSynthesis' in window) {
        window.speechSynthesis.cancel();
      }
    };
  }, []);

  const handleLanguageChange = (langCode) => {
    // Immediately stop ongoing speech when language switches
    if (typeof window !== 'undefined' && 'speechSynthesis' in window) {
      window.speechSynthesis.cancel();
    }
    setVoiceStatus('idle');
    setCurrentLang(langCode);
    saveLanguage(langCode);
  };

  const handleToggleVoice = () => {
    setVoiceEnabled((prev) => {
      const next = !prev;
      saveVoiceEnabled(next);
      if (!next) {
        // Disabling voice cancels any ongoing speech
        if (typeof window !== 'undefined' && 'speechSynthesis' in window) {
          window.speechSynthesis.cancel();
        }
        setVoiceStatus('idle');
      }
      return next;
    });
  };

  const handleChange = (e) => {
    setFormData((prev) => ({ ...prev, [e.target.name]: e.target.value }));
    if (errorState.key || errorState.raw) {
      setErrorState({ key: '', raw: '' });
    }
  };

  // Derive active error message in the selected language
  const currentErrorMessage = errorState.key
    ? t(errorState.key)
    : errorState.raw
    ? translateError(errorState.raw, currentLang)
    : '';

  // Speech Controls (Strictly privacy-safe: never speaks user inputs)
  const handleStartListening = () => {
    if (!speechSupported || !matchingVoice) return;

    window.speechSynthesis.cancel();

    // Construct text using static localized elements only (Zero personal data)
    const contentToRead = [
      `${t('heading')}. ${t('subheading')}.`,
      currentErrorMessage ? `${currentErrorMessage}.` : '',
      success ? `${t('successRegistration')}.` : '',
      `${t('fullNameLabel')}.`,
      `${t('emailLabel')}.`,
      `${t('passwordLabel')}, ${t('passwordHint')}.`,
      `${t('confirmPasswordLabel')}.`,
      `${t('phoneLabel')} ${t('optionalBadge')}.`,
      `${t('roleLabel')}: ${t('roleFarmer')}, ${t('roleVet')}, ${t('roleAdmin')}.`,
      `${t('submitButton')}.`,
      `${t('alreadyRegistered')}, ${t('loginLink')}.`
    ].filter(Boolean).join(' ');

    const utterance = new SpeechSynthesisUtterance(contentToRead);
    utterance.voice = matchingVoice;
    utterance.lang = currentLang === 'hi' ? 'hi-IN' : 'mr-IN';
    utterance.rate = 0.9; // Clear and understandable speed for farmers
    utterance.pitch = 1.0;

    utterance.onstart = () => {
      setVoiceStatus('speaking');
    };

    utterance.onend = () => {
      setVoiceStatus('idle');
    };

    utterance.onerror = (e) => {
      if (e.error !== 'canceled' && e.error !== 'interrupted') {
        console.warn('Speech synthesis error:', e.error);
      }
      setVoiceStatus('idle');
    };

    utterance.onpause = () => {
      setVoiceStatus('paused');
    };

    utterance.onresume = () => {
      setVoiceStatus('speaking');
    };

    utteranceRef.current = utterance;
    window.speechSynthesis.speak(utterance);
  };

  const handlePause = () => {
    if (typeof window !== 'undefined' && 'speechSynthesis' in window) {
      window.speechSynthesis.pause();
      setVoiceStatus('paused');
    }
  };

  const handleResume = () => {
    if (typeof window !== 'undefined' && 'speechSynthesis' in window) {
      window.speechSynthesis.resume();
      setVoiceStatus('speaking');
    }
  };

  const handleStop = () => {
    if (typeof window !== 'undefined' && 'speechSynthesis' in window) {
      window.speechSynthesis.cancel();
    }
    setVoiceStatus('idle');
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setErrorState({ key: '', raw: '' });

    // 1. Required fields check
    if (
      !formData.full_name.trim() ||
      !formData.email.trim() ||
      !formData.password ||
      !formData.confirm_password
    ) {
      setErrorState({ key: 'errRequiredFields', raw: '' });
      return;
    }

    // 2. Email format validation
    const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
    if (!emailRegex.test(formData.email.trim())) {
      setErrorState({ key: 'errInvalidEmail', raw: '' });
      return;
    }

    // 3. Password length check
    if (formData.password.length < 6) {
      setErrorState({ key: 'errPasswordLength', raw: '' });
      return;
    }

    // 4. Password confirmation mismatch check
    if (formData.password !== formData.confirm_password) {
      setErrorState({ key: 'errPasswordMismatch', raw: '' });
      return;
    }

    // 5. Phone validation (optional field, but if filled, validate reasonable length)
    if (formData.phone.trim()) {
      const digitsOnly = formData.phone.replace(/\D/g, '');
      if (digitsOnly.length < 7 || digitsOnly.length > 15) {
        setErrorState({ key: 'errInvalidPhone', raw: '' });
        return;
      }
    }

    // 6. Registration API payload (strictly matches backend schema)
    const payload = {
      full_name: formData.full_name.trim(),
      email: formData.email.trim(),
      password: formData.password,
      phone: formData.phone.trim() || null,
      role: formData.role
    };

    const res = await register(payload);
    if (res.success) {
      setSuccess(true);
      setTimeout(() => {
        navigate('/dashboard');
      }, 700);
    } else {
      setErrorState({ key: '', raw: res.error || 'Registration failed' });
    }
  };

  return (
    <div className="min-h-screen bg-slate-950 flex items-center justify-center p-4">
      <div className="max-w-md w-full glass-panel p-6 sm:p-8 rounded-2xl border border-slate-800 space-y-6 shadow-2xl">
        
        {/* Language Selector Header */}
        <div className="flex items-center justify-between pb-3 border-b border-slate-800/80">
          <div className="flex items-center gap-1.5 text-xs font-medium text-slate-400">
            <Globe className="w-3.5 h-3.5 text-emerald-400" />
            <span>{t('languageLabel')}:</span>
          </div>
          <div
            role="group"
            aria-label={t('languageLabel')}
            className="inline-flex p-1 bg-slate-900 border border-slate-800 rounded-xl gap-1 shadow-inner"
          >
            {LANGUAGES.map((lang) => {
              const isSelected = currentLang === lang.code;
              return (
                <button
                  key={lang.code}
                  type="button"
                  onClick={() => handleLanguageChange(lang.code)}
                  className={`px-2.5 sm:px-3 py-1 rounded-lg text-xs font-semibold transition-all duration-200 cursor-pointer focus:ring-2 focus:ring-emerald-400 focus:outline-none ${
                    isSelected
                      ? 'bg-emerald-500 text-slate-950 font-bold shadow-sm shadow-emerald-500/25'
                      : 'text-slate-400 hover:text-slate-200 hover:bg-slate-800/60'
                  }`}
                  aria-pressed={isSelected}
                  aria-label={lang.label}
                >
                  {lang.label}
                </button>
              );
            })}
          </div>
        </div>

        {/* Voice Control Section (Specifically for Hindi and Marathi) */}
        {(currentLang === 'hi' || currentLang === 'mr') && (
          <div
            role="region"
            aria-label={t('voiceLabel')}
            className="bg-slate-900/90 border border-slate-800 rounded-xl p-3 space-y-2.5 shadow-inner"
          >
            <div className="flex items-center justify-between gap-2">
              <div className="flex items-center gap-2">
                <div
                  className={`p-1.5 rounded-lg transition-colors ${
                    voiceEnabled
                      ? 'bg-emerald-500/10 text-emerald-400 border border-emerald-500/20'
                      : 'bg-slate-800/80 text-slate-500 border border-slate-700/50'
                  }`}
                >
                  {voiceEnabled ? (
                    <Volume2 className="w-4 h-4" />
                  ) : (
                    <VolumeX className="w-4 h-4" />
                  )}
                </div>
                <div className="flex flex-col">
                  <span className="text-xs font-semibold text-slate-200">
                    {t('voiceLabel')}
                  </span>
                  <span className="text-[11px] font-mono">
                    {voiceEnabled ? (
                      <span className="text-emerald-400 font-bold">ON</span>
                    ) : (
                      <span className="text-slate-500">OFF</span>
                    )}
                  </span>
                </div>
              </div>

              {/* Voice ON / OFF Toggle Button */}
              <button
                type="button"
                onClick={handleToggleVoice}
                className={`px-3 py-1.5 rounded-lg text-xs font-semibold transition-all duration-200 cursor-pointer focus:ring-2 focus:ring-emerald-400 focus:outline-none ${
                  voiceEnabled
                    ? 'bg-slate-800 hover:bg-slate-700 text-slate-300 border border-slate-700'
                    : 'bg-emerald-500 hover:bg-emerald-400 text-slate-950 font-bold shadow-sm shadow-emerald-500/20'
                }`}
                aria-pressed={voiceEnabled}
                aria-label={voiceEnabled ? t('voiceDisable') : t('voiceEnable')}
              >
                {voiceEnabled ? t('voiceDisable') : t('voiceEnable')}
              </button>
            </div>

            {/* Narration Controls (Shown when Voice is Enabled) */}
            {voiceEnabled && (
              <div className="pt-2 border-t border-slate-800/80 space-y-2">
                {!speechSupported ? (
                  <div
                    role="alert"
                    className="p-2 bg-amber-500/10 border border-amber-500/20 rounded-lg text-amber-300 text-xs flex items-center gap-2"
                  >
                    <AlertCircle className="w-4 h-4 shrink-0 text-amber-400" />
                    <span>{t('voiceUnsupported')}</span>
                  </div>
                ) : !matchingVoice ? (
                  <div
                    role="alert"
                    className="p-2 bg-amber-500/10 border border-amber-500/20 rounded-lg text-amber-300 text-xs flex items-center gap-2"
                  >
                    <AlertCircle className="w-4 h-4 shrink-0 text-amber-400" />
                    <span>{t('voiceUnavailable')}</span>
                  </div>
                ) : (
                  <div className="flex flex-wrap items-center gap-2">
                    {voiceStatus === 'idle' && (
                      <button
                        type="button"
                        onClick={handleStartListening}
                        className="flex-1 min-w-[130px] py-2 px-3 bg-emerald-500 hover:bg-emerald-400 text-slate-950 font-bold rounded-lg text-xs flex items-center justify-center gap-1.5 transition cursor-pointer shadow-sm shadow-emerald-500/20 focus:ring-2 focus:ring-emerald-400 focus:outline-none"
                        aria-label={t('voiceListen')}
                      >
                        <Volume2 className="w-3.5 h-3.5" />
                        <span>{t('voiceListen')}</span>
                      </button>
                    )}

                    {voiceStatus === 'speaking' && (
                      <>
                        <div
                          aria-live="polite"
                          className="flex-1 flex items-center gap-1.5 px-2.5 py-1.5 bg-emerald-500/10 border border-emerald-500/20 rounded-lg text-xs font-semibold text-emerald-400"
                        >
                          <Volume2 className="w-3.5 h-3.5 animate-pulse" />
                          <span>{t('voiceSpeaking')}</span>
                        </div>
                        <button
                          type="button"
                          onClick={handlePause}
                          className="py-1.5 px-3 bg-amber-500/20 hover:bg-amber-500/30 text-amber-300 border border-amber-500/30 rounded-lg text-xs font-semibold flex items-center gap-1 transition cursor-pointer focus:ring-2 focus:ring-amber-400 focus:outline-none"
                          aria-label={t('voicePause')}
                        >
                          <Pause className="w-3.5 h-3.5" />
                          <span>{t('voicePause')}</span>
                        </button>
                        <button
                          type="button"
                          onClick={handleStop}
                          className="py-1.5 px-3 bg-rose-500/20 hover:bg-rose-500/30 text-rose-300 border border-rose-500/30 rounded-lg text-xs font-semibold flex items-center gap-1 transition cursor-pointer focus:ring-2 focus:ring-rose-400 focus:outline-none"
                          aria-label={t('voiceStop')}
                        >
                          <Square className="w-3.5 h-3.5" />
                          <span>{t('voiceStop')}</span>
                        </button>
                      </>
                    )}

                    {voiceStatus === 'paused' && (
                      <>
                        <div
                          aria-live="polite"
                          className="flex-1 flex items-center gap-1.5 px-2.5 py-1.5 bg-amber-500/10 border border-amber-500/20 rounded-lg text-xs font-semibold text-amber-400"
                        >
                          <Pause className="w-3.5 h-3.5" />
                          <span>{t('voicePaused')}</span>
                        </div>
                        <button
                          type="button"
                          onClick={handleResume}
                          className="py-1.5 px-3 bg-emerald-500/20 hover:bg-emerald-500/30 text-emerald-300 border border-emerald-500/30 rounded-lg text-xs font-semibold flex items-center gap-1 transition cursor-pointer focus:ring-2 focus:ring-emerald-400 focus:outline-none"
                          aria-label={t('voiceResume')}
                        >
                          <Play className="w-3.5 h-3.5" />
                          <span>{t('voiceResume')}</span>
                        </button>
                        <button
                          type="button"
                          onClick={handleStop}
                          className="py-1.5 px-3 bg-rose-500/20 hover:bg-rose-500/30 text-rose-300 border border-rose-500/30 rounded-lg text-xs font-semibold flex items-center gap-1 transition cursor-pointer focus:ring-2 focus:ring-rose-400 focus:outline-none"
                          aria-label={t('voiceStop')}
                        >
                          <Square className="w-3.5 h-3.5" />
                          <span>{t('voiceStop')}</span>
                        </button>
                      </>
                    )}
                  </div>
                )}
              </div>
            )}
          </div>
        )}

        {/* Brand & Heading */}
        <div className="text-center space-y-2">
          <div className="w-12 h-12 rounded-2xl bg-gradient-to-tr from-emerald-600 to-teal-400 mx-auto flex items-center justify-center shadow-glow-emerald">
            <Activity className="w-7 h-7 text-white" />
          </div>
          <h2 className="text-2xl font-black text-white tracking-tight">{t('heading')}</h2>
          <p className="text-xs text-slate-400 font-medium">{t('subheading')}</p>
        </div>

        {/* Error Alert Banner */}
        {currentErrorMessage && (
          <div
            role="alert"
            className="p-3 bg-rose-500/10 border border-rose-500/30 rounded-xl text-rose-400 text-xs flex items-center gap-2"
          >
            <AlertCircle className="w-4 h-4 shrink-0" />
            <span>{currentErrorMessage}</span>
          </div>
        )}

        {/* Success Alert Banner */}
        {success && (
          <div
            role="status"
            className="p-3 bg-emerald-500/10 border border-emerald-500/30 rounded-xl text-emerald-400 text-xs flex items-center gap-2"
          >
            <CheckCircle2 className="w-4 h-4 shrink-0" />
            <span>{t('successRegistration')}</span>
          </div>
        )}

        {/* Registration Form */}
        <form onSubmit={handleSubmit} noValidate className="space-y-4">
          
          {/* Full Name */}
          <div>
            <label className="block text-xs font-semibold text-slate-300 mb-1.5 uppercase tracking-wider">
              {t('fullNameLabel')} <span className="text-rose-400">*</span>
            </label>
            <div className="relative">
              <User className="w-4 h-4 text-slate-500 absolute left-3.5 top-3" />
              <input
                type="text"
                name="full_name"
                required
                value={formData.full_name}
                onChange={handleChange}
                placeholder={t('fullNamePlaceholder')}
                className="w-full bg-slate-900 border border-slate-700 focus:border-emerald-500 rounded-xl py-2.5 pl-10 pr-4 text-sm text-slate-100 placeholder-slate-500 outline-none transition"
              />
            </div>
          </div>

          {/* Email Address */}
          <div>
            <label className="block text-xs font-semibold text-slate-300 mb-1.5 uppercase tracking-wider">
              {t('emailLabel')} <span className="text-rose-400">*</span>
            </label>
            <div className="relative">
              <Mail className="w-4 h-4 text-slate-500 absolute left-3.5 top-3" />
              <input
                type="email"
                name="email"
                required
                value={formData.email}
                onChange={handleChange}
                placeholder={t('emailPlaceholder')}
                className="w-full bg-slate-900 border border-slate-700 focus:border-emerald-500 rounded-xl py-2.5 pl-10 pr-4 text-sm text-slate-100 placeholder-slate-500 outline-none transition"
              />
            </div>
          </div>

          {/* Password */}
          <div>
            <div className="flex items-center justify-between mb-1.5">
              <label className="block text-xs font-semibold text-slate-300 uppercase tracking-wider">
                {t('passwordLabel')} <span className="text-rose-400">*</span>
              </label>
              <span className="text-[11px] text-slate-500">{t('passwordHint')}</span>
            </div>
            <div className="relative">
              <Key className="w-4 h-4 text-slate-500 absolute left-3.5 top-3" />
              <input
                type="password"
                name="password"
                required
                value={formData.password}
                onChange={handleChange}
                placeholder={t('passwordPlaceholder')}
                className="w-full bg-slate-900 border border-slate-700 focus:border-emerald-500 rounded-xl py-2.5 pl-10 pr-4 text-sm text-slate-100 placeholder-slate-500 outline-none transition"
              />
            </div>
          </div>

          {/* Confirm Password */}
          <div>
            <label className="block text-xs font-semibold text-slate-300 mb-1.5 uppercase tracking-wider">
              {t('confirmPasswordLabel')} <span className="text-rose-400">*</span>
            </label>
            <div className="relative">
              <Key className="w-4 h-4 text-slate-500 absolute left-3.5 top-3" />
              <input
                type="password"
                name="confirm_password"
                required
                value={formData.confirm_password}
                onChange={handleChange}
                placeholder={t('confirmPasswordPlaceholder')}
                className="w-full bg-slate-900 border border-slate-700 focus:border-emerald-500 rounded-xl py-2.5 pl-10 pr-4 text-sm text-slate-100 placeholder-slate-500 outline-none transition"
              />
            </div>
          </div>

          {/* Phone Number */}
          <div>
            <div className="flex items-center justify-between mb-1.5">
              <label className="block text-xs font-semibold text-slate-300 uppercase tracking-wider">
                {t('phoneLabel')}
              </label>
              <span className="text-[11px] text-slate-500">{t('optionalBadge')}</span>
            </div>
            <div className="relative">
              <Phone className="w-4 h-4 text-slate-500 absolute left-3.5 top-3" />
              <input
                type="tel"
                name="phone"
                value={formData.phone}
                onChange={handleChange}
                placeholder={t('phonePlaceholder')}
                className="w-full bg-slate-900 border border-slate-700 focus:border-emerald-500 rounded-xl py-2.5 pl-10 pr-4 text-sm text-slate-100 placeholder-slate-500 outline-none transition"
              />
            </div>
          </div>

          {/* Account Role */}
          <div>
            <label className="block text-xs font-semibold text-slate-300 mb-1.5 uppercase tracking-wider">
              {t('roleLabel')}
            </label>
            <select
              name="role"
              value={formData.role}
              onChange={handleChange}
              className="w-full bg-slate-900 border border-slate-700 focus:border-emerald-500 rounded-xl py-2.5 px-3.5 text-sm text-slate-100 outline-none transition cursor-pointer"
            >
              <option value="FARMER">{t('roleFarmer')}</option>
              <option value="VETERINARIAN">{t('roleVet')}</option>
              <option value="ADMIN">{t('roleAdmin')}</option>
            </select>
          </div>

          {/* Submit Button */}
          <button
            type="submit"
            disabled={loading || success}
            className="w-full py-3 bg-emerald-500 hover:bg-emerald-400 text-slate-950 font-bold rounded-xl transition shadow-glow-emerald flex items-center justify-center gap-2 text-sm disabled:opacity-50 cursor-pointer"
          >
            <UserPlus className="w-4 h-4" />
            <span>{loading ? t('loadingButton') : t('submitButton')}</span>
          </button>
        </form>

        {/* Existing Account Link */}
        <div className="text-center text-xs text-slate-400">
          {t('alreadyRegistered')}{' '}
          <Link to="/login" className="text-emerald-400 font-semibold hover:underline">
            {t('loginLink')}
          </Link>
        </div>
      </div>
    </div>
  );
};

export default RegisterPage;
