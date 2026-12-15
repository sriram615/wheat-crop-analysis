"""English / Hindi / Punjabi text for the farmer-facing parts of the app.

Technical captions (scores, calibration, model details) stay in English. The Hindi and Punjabi text was
written for this prototype and should be checked by a native speaker before real use.
"""
from __future__ import annotations

LANGS = {"en": "English", "hi": "हिन्दी (Hindi)", "pa": "ਪੰਜਾਬੀ (Punjabi)"}
LLM_LANGUAGE = {"en": "English", "hi": "Hindi (Devanagari script)", "pa": "Punjabi (Gurmukhi script)"}

CLASS_NAMES = {
    "healthy": {"en": "Healthy", "hi": "स्वस्थ", "pa": "ਸਿਹਤਮੰਦ"},
    "yellow_rust": {"en": "Yellow (stripe) rust", "hi": "पीला रतुआ", "pa": "ਪੀਲੀ ਕੁੰਗੀ"},
    "septoria": {"en": "Septoria", "hi": "सेप्टोरिया पत्ती धब्बा", "pa": "ਸੈਪਟੋਰੀਆ ਪੱਤਾ ਧੱਬਾ"},
    "other_wheat_condition": {"en": "Other wheat condition", "hi": "कोई और समस्या", "pa": "ਕੋਈ ਹੋਰ ਸਮੱਸਿਆ"},
    "unclear": {"en": "Can't tell", "hi": "पता नहीं चल रहा", "pa": "ਪਤਾ ਨਹੀਂ ਲੱਗ ਰਿਹਾ"},
    "not_wheat": {"en": "Not a wheat leaf", "hi": "गेहूँ की पत्ती नहीं", "pa": "ਕਣਕ ਦਾ ਪੱਤਾ ਨਹੀਂ"},
}

S = {
    "language": {"en": "Language", "hi": "भाषा", "pa": "ਭਾਸ਼ਾ"},
    "language_note": {
        "en": "Advice, the second opinion and the chat follow this language. Technical details stay in English.",
        "hi": "सलाह, दूसरी राय और चैट इस भाषा में होंगे। तकनीकी जानकारी अंग्रेज़ी में रहेगी।",
        "pa": "ਸਲਾਹ, ਦੂਜੀ ਰਾਏ ਅਤੇ ਚੈਟ ਇਸ ਭਾਸ਼ਾ ਵਿੱਚ ਹੋਣਗੇ। ਤਕਨੀਕੀ ਜਾਣਕਾਰੀ ਅੰਗਰੇਜ਼ੀ ਵਿੱਚ ਰਹੇਗੀ।",
    },
    "page_title": {"en": "Check a wheat leaf", "hi": "गेहूँ की पत्ती जाँचें", "pa": "ਕਣਕ ਦਾ ਪੱਤਾ ਜਾਂਚੋ"},
    "upload": {
        "en": "Take or upload a photo of one wheat leaf (JPEG or PNG)",
        "hi": "गेहूँ की एक पत्ती की फ़ोटो लें या अपलोड करें (JPEG या PNG)",
        "pa": "ਕਣਕ ਦੇ ਇੱਕ ਪੱਤੇ ਦੀ ਫ਼ੋਟੋ ਲਓ ਜਾਂ ਅਪਲੋਡ ਕਰੋ (JPEG ਜਾਂ PNG)",
    },
    "short_warning": {
        "en": "This is a student research app, not a diagnosis. Confirm any disease with your KVK or agriculture officer before spraying.",
        "hi": "यह छात्रों का शोध ऐप है, पक्की जाँच नहीं। छिड़काव से पहले किसी भी रोग की पुष्टि कृषि विज्ञान केंद्र या कृषि अधिकारी से करवाएँ।",
        "pa": "ਇਹ ਵਿਦਿਆਰਥੀਆਂ ਦੀ ਖੋਜ ਐਪ ਹੈ, ਪੱਕੀ ਜਾਂਚ ਨਹੀਂ। ਛਿੜਕਾਅ ਤੋਂ ਪਹਿਲਾਂ ਕਿਸੇ ਵੀ ਬਿਮਾਰੀ ਦੀ ਪੁਸ਼ਟੀ ਕ੍ਰਿਸ਼ੀ ਵਿਗਿਆਨ ਕੇਂਦਰ ਜਾਂ ਖੇਤੀਬਾੜੀ ਅਫ਼ਸਰ ਤੋਂ ਕਰਵਾਓ।",
    },
    "photo_tips": {
        "en": "Photo tips: one leaf, in focus, in daylight, filling most of the frame.",
        "hi": "फ़ोटो के सुझाव: एक पत्ती, साफ़ फ़ोकस में, दिन की रोशनी में, फ़्रेम के ज़्यादातर हिस्से में।",
        "pa": "ਫ਼ੋਟੋ ਦੇ ਸੁਝਾਅ: ਇੱਕ ਪੱਤਾ, ਸਾਫ਼ ਫ਼ੋਕਸ ਵਿੱਚ, ਦਿਨ ਦੀ ਰੌਸ਼ਨੀ ਵਿੱਚ, ਫ਼ਰੇਮ ਦੇ ਬਹੁਤੇ ਹਿੱਸੇ ਵਿੱਚ।",
    },
    "result_label": {"en": "Result", "hi": "नतीजा", "pa": "ਨਤੀਜਾ"},
    "not_sure": {"en": "Not sure", "hi": "पक्का नहीं", "pa": "ਪੱਕਾ ਨਹੀਂ"},
    "unfamiliar": {"en": "Photo not clear enough to judge", "hi": "फ़ोटो से अंदाज़ा नहीं लग सका",
                   "pa": "ਫ਼ੋਟੋ ਤੋਂ ਅੰਦਾਜ਼ਾ ਨਹੀਂ ਲੱਗ ਸਕਿਆ"},
    "what_to_do": {"en": "What to do", "hi": "क्या करें", "pa": "ਕੀ ਕਰੀਏ"},
    "do_now": {"en": "Do now", "hi": "अभी करें", "pa": "ਹੁਣੇ ਕਰੋ"},
    "prevent": {"en": "Prevent next season", "hi": "अगले मौसम में बचाव", "pa": "ਅਗਲੇ ਸੀਜ਼ਨ ਵਿੱਚ ਬਚਾਅ"},
    "sources": {"en": "Sources", "hi": "स्रोत", "pa": "ਸਰੋਤ"},
    "advice_note": {
        "en": "General advice from Indian public sources, not a prescription. Always read the pesticide label.",
        "hi": "भारतीय सरकारी/सार्वजनिक स्रोतों से सामान्य सलाह, नुस्ख़ा नहीं। दवा का लेबल हमेशा पढ़ें।",
        "pa": "ਭਾਰਤੀ ਸਰਕਾਰੀ/ਜਨਤਕ ਸਰੋਤਾਂ ਤੋਂ ਆਮ ਸਲਾਹ, ਨੁਸਖ਼ਾ ਨਹੀਂ। ਦਵਾਈ ਦਾ ਲੇਬਲ ਹਮੇਸ਼ਾ ਪੜ੍ਹੋ।",
    },
    "advice_based_on": {
        "en": "Advice for: {name}", "hi": "इसके लिए सलाह: {name}", "pa": "ਇਸ ਲਈ ਸਲਾਹ: {name}",
    },
    # ---- second opinion ----
    "so_title": {"en": "Second opinion (AI vision model)", "hi": "दूसरी राय (AI विज़न मॉडल)",
                 "pa": "ਦੂਜੀ ਰਾਏ (AI ਵਿਜ਼ਨ ਮਾਡਲ)"},
    "so_explain": {
        "en": "A general AI model that can look at photos gives its own view. It is a separate opinion: it does not "
              "make the app more accurate, and it can be wrong too.",
        "hi": "फ़ोटो देख सकने वाला एक सामान्य AI मॉडल अपनी राय देता है। यह अलग राय है: इससे ऐप ज़्यादा सटीक नहीं होता, "
              "और यह भी गलत हो सकता है।",
        "pa": "ਫ਼ੋਟੋ ਦੇਖ ਸਕਣ ਵਾਲਾ ਇੱਕ ਆਮ AI ਮਾਡਲ ਆਪਣੀ ਰਾਏ ਦਿੰਦਾ ਹੈ। ਇਹ ਵੱਖਰੀ ਰਾਏ ਹੈ: ਇਸ ਨਾਲ ਐਪ ਵੱਧ ਸਹੀ ਨਹੀਂ ਹੁੰਦੀ, "
              "ਅਤੇ ਇਹ ਵੀ ਗਲਤ ਹੋ ਸਕਦੀ ਹੈ।",
    },
    "so_privacy": {
        "en": "This sends a smaller copy of the photo ({kb} KB) to Groq's AI service ({model}). Nothing is sent until you press the button.",
        "hi": "इससे फ़ोटो की छोटी कॉपी ({kb} KB) Groq की AI सेवा ({model}) को भेजी जाती है। बटन दबाने तक कुछ नहीं भेजा जाता।",
        "pa": "ਇਸ ਨਾਲ ਫ਼ੋਟੋ ਦੀ ਛੋਟੀ ਕਾਪੀ ({kb} KB) Groq ਦੀ AI ਸੇਵਾ ({model}) ਨੂੰ ਭੇਜੀ ਜਾਂਦੀ ਹੈ। ਬਟਨ ਦਬਾਉਣ ਤੱਕ ਕੁਝ ਨਹੀਂ ਭੇਜਿਆ ਜਾਂਦਾ।",
    },
    "so_button": {"en": "Get a second opinion", "hi": "दूसरी राय लें", "pa": "ਦੂਜੀ ਰਾਏ ਲਓ"},
    "so_waiting": {"en": "Asking the vision model...", "hi": "विज़न मॉडल से पूछ रहे हैं...",
                   "pa": "ਵਿਜ਼ਨ ਮਾਡਲ ਤੋਂ ਪੁੱਛ ਰਹੇ ਹਾਂ..."},
    "so_no_key": {
        "en": "The second opinion is switched off because no Groq API key is set (GROQ_API_KEY in the app's .env file).",
        "hi": "दूसरी राय बंद है क्योंकि Groq API key सेट नहीं है (ऐप की .env फ़ाइल में GROQ_API_KEY)।",
        "pa": "ਦੂਜੀ ਰਾਏ ਬੰਦ ਹੈ ਕਿਉਂਕਿ Groq API key ਸੈੱਟ ਨਹੀਂ ਹੈ (ਐਪ ਦੀ .env ਫ਼ਾਈਲ ਵਿੱਚ GROQ_API_KEY)।",
    },
    "so_offline": {
        "en": "Could not get a second opinion: {err} The app's own result above still works without internet.",
        "hi": "दूसरी राय नहीं मिल सकी: {err} ऊपर दिया ऐप का अपना नतीजा बिना इंटरनेट के भी काम करता है।",
        "pa": "ਦੂਜੀ ਰਾਏ ਨਹੀਂ ਮਿਲ ਸਕੀ: {err} ਉੱਪਰ ਦਿੱਤਾ ਐਪ ਦਾ ਆਪਣਾ ਨਤੀਜਾ ਬਿਨਾਂ ਇੰਟਰਨੈੱਟ ਦੇ ਵੀ ਕੰਮ ਕਰਦਾ ਹੈ।",
    },
    "so_app": {"en": "This app's model", "hi": "इस ऐप का मॉडल", "pa": "ਇਸ ਐਪ ਦਾ ਮਾਡਲ"},
    "so_ai": {"en": "AI vision model", "hi": "AI विज़न मॉडल", "pa": "AI ਵਿਜ਼ਨ ਮਾਡਲ"},
    "so_confidence": {"en": "How sure it says it is: {c}", "hi": "यह कितना पक्का कहता है: {c}",
                      "pa": "ਇਹ ਕਿੰਨਾ ਪੱਕਾ ਕਹਿੰਦਾ ਹੈ: {c}"},
    "conf_low": {"en": "low", "hi": "कम", "pa": "ਘੱਟ"},
    "conf_medium": {"en": "medium", "hi": "मध्यम", "pa": "ਦਰਮਿਆਨਾ"},
    "conf_high": {"en": "high", "hi": "ज़्यादा", "pa": "ਵੱਧ"},
    "so_sees": {"en": "What it sees", "hi": "इसे क्या दिखा", "pa": "ਇਸ ਨੂੰ ਕੀ ਦਿਸਿਆ"},
    "agree": {
        "en": "Both agree. That makes the result more believable, but still confirm with your KVK before spraying.",
        "hi": "दोनों सहमत हैं। इससे नतीजे पर भरोसा बढ़ता है, फिर भी छिड़काव से पहले कृषि विज्ञान केंद्र से पुष्टि करें।",
        "pa": "ਦੋਵੇਂ ਸਹਿਮਤ ਹਨ। ਇਸ ਨਾਲ ਨਤੀਜੇ 'ਤੇ ਭਰੋਸਾ ਵਧਦਾ ਹੈ, ਫਿਰ ਵੀ ਛਿੜਕਾਅ ਤੋਂ ਪਹਿਲਾਂ ਕ੍ਰਿਸ਼ੀ ਵਿਗਿਆਨ ਕੇਂਦਰ ਤੋਂ ਪੁਸ਼ਟੀ ਕਰੋ।",
    },
    "disagree": {
        "en": "The two disagree. Do not act on either answer alone: show a leaf sample to your KVK or call the Kisan Call Centre.",
        "hi": "दोनों की राय अलग है। किसी एक जवाब पर अकेले भरोसा न करें: पत्ती का नमूना कृषि विज्ञान केंद्र को दिखाएँ या किसान कॉल सेंटर पर फ़ोन करें।",
        "pa": "ਦੋਵਾਂ ਦੀ ਰਾਏ ਵੱਖਰੀ ਹੈ। ਕਿਸੇ ਇੱਕ ਜਵਾਬ 'ਤੇ ਇਕੱਲੇ ਭਰੋਸਾ ਨਾ ਕਰੋ: ਪੱਤੇ ਦਾ ਨਮੂਨਾ ਕ੍ਰਿਸ਼ੀ ਵਿਗਿਆਨ ਕੇਂਦਰ ਨੂੰ ਦਿਖਾਓ ਜਾਂ ਕਿਸਾਨ ਕਾਲ ਸੈਂਟਰ 'ਤੇ ਫ਼ੋਨ ਕਰੋ।",
    },
    "unclear": {
        "en": "No clear comparison: at least one of them could not tell from this photo. Try a clearer photo of one leaf.",
        "hi": "साफ़ तुलना नहीं हो सकी: कम से कम एक इस फ़ोटो से पहचान नहीं कर सका। एक पत्ती की ज़्यादा साफ़ फ़ोटो लें।",
        "pa": "ਸਾਫ਼ ਤੁਲਨਾ ਨਹੀਂ ਹੋ ਸਕੀ: ਘੱਟੋ-ਘੱਟ ਇੱਕ ਇਸ ਫ਼ੋਟੋ ਤੋਂ ਪਛਾਣ ਨਹੀਂ ਕਰ ਸਕਿਆ। ਇੱਕ ਪੱਤੇ ਦੀ ਹੋਰ ਸਾਫ਼ ਫ਼ੋਟੋ ਲਓ।",
    },
    "so_other_name": {"en": "It thinks this may be: {n}", "hi": "इसके अनुसार यह हो सकता है: {n}",
                      "pa": "ਇਸ ਮੁਤਾਬਕ ਇਹ ਹੋ ਸਕਦਾ ਹੈ: {n}"},
    # ---- chat ----
    "chat_title": {"en": "Ask about this result", "hi": "इस नतीजे के बारे में पूछें", "pa": "ਇਸ ਨਤੀਜੇ ਬਾਰੇ ਪੁੱਛੋ"},
    "chat_placeholder": {
        "en": "e.g. How sure is this? What should I do next?",
        "hi": "जैसे: यह कितना पक्का है? मुझे आगे क्या करना चाहिए?",
        "pa": "ਜਿਵੇਂ: ਇਹ ਕਿੰਨਾ ਪੱਕਾ ਹੈ? ਮੈਨੂੰ ਅੱਗੇ ਕੀ ਕਰਨਾ ਚਾਹੀਦਾ ਹੈ?",
    },
}


def t(key: str, lang: str = "en", **kw) -> str:
    entry = S[key]
    text = entry.get(lang) or entry["en"]
    return text.format(**kw) if kw else text


def class_name(label: str, lang: str = "en") -> str:
    names = CLASS_NAMES.get(label, {"en": label})
    local = names.get(lang) or names["en"]
    return local if lang == "en" else f"{local} ({names['en']})"

