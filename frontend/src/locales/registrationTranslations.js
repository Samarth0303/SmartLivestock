/**
 * Multilingual Translations & Speech Synthesis Helpers for SmartLivestock Registration Page
 * Supports: English (en), Hindi (hi), and Marathi (mr)
 * Formatted for farmers with simple, natural Devanagari terminology.
 */

export const LANGUAGES = [
  { code: 'en', label: 'English', nativeName: 'English' },
  { code: 'hi', label: 'हिंदी', nativeName: 'हिंदी' },
  { code: 'mr', label: 'मराठी', nativeName: 'मराठी' },
];

export const STORAGE_LANG_KEY = 'smartlivestock_registration_lang';
export const STORAGE_VOICE_KEY = 'smartlivestock_registration_voice_enabled';

export const translations = {
  en: {
    // Language Selector
    languageLabel: 'Language',
    selectLanguage: 'Select Language',

    // Voice Assistant Controls
    voiceLabel: 'Voice Assistant',
    voiceEnable: 'Enable voice',
    voiceDisable: 'Disable voice',
    voiceListen: 'Listen to page',
    voicePause: 'Pause',
    voiceResume: 'Resume',
    voiceStop: 'Stop',
    voiceSpeaking: 'Speaking...',
    voicePaused: 'Paused',
    voiceUnavailable: 'Speech voice is not installed on this device or browser.',
    voiceUnsupported: 'Speech synthesis is not supported on this browser.',

    // Header & Welcome
    heading: 'Create Your Account',
    subheading: 'Join SmartLivestock DBMS Network',

    // Form Field Labels
    fullNameLabel: 'Full Name',
    fullNamePlaceholder: 'Ramesh Kumar',

    emailLabel: 'Email Address',
    emailPlaceholder: 'ramesh@greenvalley.com',

    passwordLabel: 'Password',
    passwordPlaceholder: '••••••••',
    passwordHint: 'Minimum 6 characters',

    confirmPasswordLabel: 'Confirm Password',
    confirmPasswordPlaceholder: '••••••••',

    phoneLabel: 'Phone Number',
    phonePlaceholder: '+91 98765 43210',
    optionalBadge: '(Optional)',

    roleLabel: 'Account Role',
    roleFarmer: 'FARMER (Farm Owner / Manager)',
    roleVet: 'VETERINARIAN (Clinical Care Specialist)',
    roleAdmin: 'ADMIN (System Administrator)',

    // Buttons & Links
    submitButton: 'Register Account',
    loadingButton: 'Creating Account...',
    alreadyRegistered: 'Already have an account?',
    loginLink: 'Sign in here',

    // Validation & Error Messages
    errRequiredFields: 'Please fill in all required fields.',
    errPasswordMismatch: 'Passwords do not match.',
    errPasswordLength: 'Password must be at least 6 characters long.',
    errInvalidEmail: 'Please enter a valid email address.',
    errInvalidPhone: 'Please enter a valid phone number.',
    errEmailInUse: 'Email already registered',
    errRegistrationFailed: 'Registration failed. Please try again.',
    successRegistration: 'Registration successful! Redirecting...',
  },
  hi: {
    // Language Selector
    languageLabel: 'भाषा',
    selectLanguage: 'भाषा चुनें',

    // Voice Assistant Controls
    voiceLabel: 'आवाज़ सहायता',
    voiceEnable: 'आवाज़ चालू करें',
    voiceDisable: 'आवाज़ बंद करें',
    voiceListen: 'पेज सुनें',
    voicePause: 'रोकें',
    voiceResume: 'फिर से शुरू करें',
    voiceStop: 'बंद करें',
    voiceSpeaking: 'बोल रहा है...',
    voicePaused: 'रोका गया',
    voiceUnavailable: 'इस डिवाइस पर हिंदी आवाज़ (TTS Voice) उपलब्ध नहीं है।',
    voiceUnsupported: 'इस ब्राउज़र में आवाज़ सुविधा समर्थित नहीं है।',

    // Header & Welcome
    heading: 'अपना खाता बनाएँ',
    subheading: 'स्मार्ट लाइवस्टॉक डीबीएमएस नेटवर्क से जुड़ें',

    // Form Field Labels
    fullNameLabel: 'पूरा नाम',
    fullNamePlaceholder: 'रमेश कुमार',

    emailLabel: 'ईमेल पता',
    emailPlaceholder: 'ramesh@greenvalley.com',

    passwordLabel: 'पासवर्ड',
    passwordPlaceholder: '••••••••',
    passwordHint: 'कम से कम 6 अक्षर',

    confirmPasswordLabel: 'पासवर्ड की पुष्टि करें',
    confirmPasswordPlaceholder: '••••••••',

    phoneLabel: 'मोबाइल नंबर',
    phonePlaceholder: '+91 98765 43210',
    optionalBadge: '(वैकल्पिक)',

    roleLabel: 'खाते का प्रकार',
    roleFarmer: 'किसान (फार्म मालिक / प्रबंधक)',
    roleVet: 'पशु चिकित्सक (क्लिनिकल केयर विशेषज्ञ)',
    roleAdmin: 'व्यवस्थापक (सिस्टम एडमिन)',

    // Buttons & Links
    submitButton: 'रजिस्टर करें',
    loadingButton: 'खाता बन रहा है...',
    alreadyRegistered: 'पहले से खाता है?',
    loginLink: 'यहाँ लॉगिन करें',

    // Validation & Error Messages
    errRequiredFields: 'कृपया सभी आवश्यक जानकारी भरें।',
    errPasswordMismatch: 'दोनों पासवर्ड मेल नहीं खाते।',
    errPasswordLength: 'पासवर्ड कम से कम 6 अक्षरों का होना चाहिए।',
    errInvalidEmail: 'कृपया एक मान्य ईमेल पता दर्ज करें।',
    errInvalidPhone: 'कृपया एक मान्य मोबाइल नंबर दर्ज करें।',
    errEmailInUse: 'यह ईमेल पहले से पंजीकृत है।',
    errRegistrationFailed: 'पंजीकरण विफल रहा। कृपया पुन: प्रयास करें।',
    successRegistration: 'पंजीकरण सफल रहा! पुनर्निर्देशित किया जा रहा है...',
  },
  mr: {
    // Language Selector
    languageLabel: 'भाषा',
    selectLanguage: 'भाषा निवडा',

    // Voice Assistant Controls
    voiceLabel: 'आवाज सहाय्य',
    voiceEnable: 'आवाज सुरू करा',
    voiceDisable: 'आवाज बंद करा',
    voiceListen: 'पान ऐका',
    voicePause: 'थांबवा',
    voiceResume: 'पुन्हा सुरू करा',
    voiceStop: 'बंद करा',
    voiceSpeaking: 'वाचत आहे...',
    voicePaused: 'थांबवले',
    voiceUnavailable: 'या डिव्हाइसवर मराठी आवाज (TTS Voice) उपलब्ध नाही.',
    voiceUnsupported: 'या ब्राउझरमध्ये आवाज सुविधा समर्थित नाही.',

    // Header & Welcome
    heading: 'तुमचे खाते तयार करा',
    subheading: 'स्मार्ट लाइव्हस्टॉक डीबीएमएस नेटवर्कमध्ये सामील व्हा',

    // Form Field Labels
    fullNameLabel: 'पूर्ण नाव',
    fullNamePlaceholder: 'रमेश कुमार',

    emailLabel: 'ईमेल पत्ता',
    emailPlaceholder: 'ramesh@greenvalley.com',

    passwordLabel: 'पासवर्ड',
    passwordPlaceholder: '••••••••',
    passwordHint: 'किमान 6 वर्ण',

    confirmPasswordLabel: 'पासवर्डची पुष्टी करा',
    confirmPasswordPlaceholder: '••••••••',

    phoneLabel: 'मोबाईल क्रमांक',
    phonePlaceholder: '+91 98765 43210',
    optionalBadge: '(पर्यायी)',

    roleLabel: 'खात्याचा प्रकार',
    roleFarmer: 'शेतकरी (फार्म मालक / व्यवस्थापक)',
    roleVet: 'पशुवैद्य (क्लिनिकल केअर तज्ज्ञ)',
    roleAdmin: 'प्रशासक (सिस्टम ॲडमिन)',

    // Buttons & Links
    submitButton: 'नोंदणी करा',
    loadingButton: 'खाते तयार होत आहे...',
    alreadyRegistered: 'आधीच खाते आहे?',
    loginLink: 'येथे लॉगिन करा',

    // Validation & Error Messages
    errRequiredFields: 'कृपया सर्व आवश्यक माहिती भरा.',
    errPasswordMismatch: 'दोन्ही पासवर्ड जुळत नाहीत.',
    errPasswordLength: 'पासवर्ड किमान 6 अक्षरांचा असणे आवश्यक आहे.',
    errInvalidEmail: 'कृपया एक वैध ईमेल पत्ता प्रविष्ट करा.',
    errInvalidPhone: 'कृपया एक वैध मोबाईल क्रमांक प्रविष्ट करा.',
    errEmailInUse: 'हा ईमेल आधीच नोंदणीकृत आहे.',
    errRegistrationFailed: 'नोंदणी अयशस्वी झाली. कृपया पुन्हा प्रयत्न करा.',
    successRegistration: 'नोंदणी यशस्वी झाली! पुनर्निर्देशित करत आहे...',
  },
};

/**
 * Retrieves a translated string by key with English fallback.
 */
export const getTranslation = (key, lang = 'en') => {
  const currentDict = translations[lang] || translations.en;
  if (currentDict && currentDict[key] !== undefined) {
    return currentDict[key];
  }
  if (translations.en && translations.en[key] !== undefined) {
    return translations.en[key];
  }
  return key;
};

/**
 * Maps known error keys or backend error messages into the selected language.
 */
export const translateError = (errorMsgOrKey, lang = 'en') => {
  if (!errorMsgOrKey) return '';

  // Direct key lookup
  const direct = getTranslation(errorMsgOrKey, lang);
  if (direct !== errorMsgOrKey) {
    return direct;
  }

  // Common backend error mappings
  const normalized = String(errorMsgOrKey).toLowerCase();
  if (normalized.includes('email already registered') || normalized.includes('email already exists')) {
    return getTranslation('errEmailInUse', lang);
  }
  if (normalized.includes('registration failed')) {
    return getTranslation('errRegistrationFailed', lang);
  }
  if (normalized.includes('password') && normalized.includes('short')) {
    return getTranslation('errPasswordLength', lang);
  }

  return errorMsgOrKey;
};

/**
 * Reads the preferred language from localStorage with fallback to English.
 */
export const getSavedLanguage = () => {
  try {
    const saved = localStorage.getItem(STORAGE_LANG_KEY);
    if (saved && (saved === 'en' || saved === 'hi' || saved === 'mr')) {
      return saved;
    }
  } catch {
    // LocalStorage access might fail in restricted environments
  }
  return 'en';
};

/**
 * Persists the selected language to localStorage.
 */
export const saveLanguage = (lang) => {
  try {
    localStorage.setItem(STORAGE_LANG_KEY, lang);
  } catch {
    // LocalStorage access might fail in restricted environments
  }
};

/**
 * Reads whether voice support was toggled ON by the user.
 * Defaults to false (voice OFF by default).
 */
export const getSavedVoiceEnabled = () => {
  try {
    return localStorage.getItem(STORAGE_VOICE_KEY) === 'true';
  } catch {
    return false;
  }
};

/**
 * Persists voice toggle preference.
 */
export const saveVoiceEnabled = (enabled) => {
  try {
    localStorage.setItem(STORAGE_VOICE_KEY, String(enabled));
  } catch {
    // LocalStorage access might fail in restricted environments
  }
};

/**
 * Finds a matching installed SpeechSynthesis voice for Hindi ('hi') or Marathi ('mr').
 * Avoids picking an unrelated English voice.
 */
export const findVoiceForLang = (lang, voices = []) => {
  if (!voices || voices.length === 0) return null;

  const targetPrefix = lang === 'hi' ? 'hi' : lang === 'mr' ? 'mr' : 'en';
  const targetTag = `${targetPrefix}-in`;

  // 1. Exact match on BCP-47 language tag (e.g. 'hi-in' or 'mr-in')
  let match = voices.find(
    (v) => v.lang && v.lang.toLowerCase().replace('_', '-') === targetTag
  );
  if (match) return match;

  // 2. Starts with target prefix (e.g. 'hi', 'hi-IN', 'mr', 'mr-IN')
  match = voices.find(
    (v) => v.lang && v.lang.toLowerCase().replace('_', '-').startsWith(targetPrefix)
  );
  if (match) return match;

  // 3. Match voice name for known Hindi/Marathi keywords
  if (targetPrefix === 'hi') {
    match = voices.find((v) => /hindi|हिन्दी|हिंदी/i.test(v.name));
  } else if (targetPrefix === 'mr') {
    match = voices.find((v) => /marathi|मराठी/i.test(v.name));
  }

  return match || null;
};
