"""What-to-do advice for Indian wheat growers, per four-class result, in English, Hindi and Punjabi.

Every tip comes from one of the sources in SOURCES and lists which. Doses are given only where an
Indian public source states them (ICAR-IIWBR's yellow rust advice); otherwise the advice is to ask the
local Krishi Vigyan Kendra (KVK) or agriculture officer. The Hindi and Punjabi text was written for this
prototype and should be checked by a native speaker and an agronomist before real use.
"""
from __future__ import annotations

SOURCES = {
    "iiwbr": ("ICAR-IIWBR Karnal rust advisory, 11 Mar 2025 (as reported by Global Agriculture)",
              "https://www.global-agriculture.com/farming-agriculture/icar-iiwbr-warns-farmers-against-rust-diseases-in-wheat-crop/"),
    "ppqs": ("Directorate of Plant Protection, Quarantine & Storage (PPQS), yellow rust advisory, 2022",
             "https://ppqs.gov.in/sites/default/files/advisroy_yellow_rust.pdf"),
    "spot": ("Roy et al. 2023, Managing spot blotch disease in wheat, Frontiers in Plant Science",
             "https://www.frontiersin.org/journals/plant-science/articles/10.3389/fpls.2023.1098648/full"),
    "kcc": ("Kisan Call Centre, Ministry of Agriculture & Farmers Welfare (mKisan)",
            "https://mkisan.gov.in/Home/AboutKCC"),
    "kvk": ("KVK portal, ICAR (find your nearest Krishi Vigyan Kendra)", "https://kvk.icar.gov.in"),
}

KCC_NUMBER = "1800-180-1551"

HELPLINE = {
    "en": f"**Need help?** Call the **Kisan Call Centre, {KCC_NUMBER}** (free, 6 am to 10 pm, every day, "
          "in your own language), or take a leaf sample to your nearest **Krishi Vigyan Kendra (KVK)**.",
    "hi": f"**मदद चाहिए?** **किसान कॉल सेंटर, {KCC_NUMBER}** पर फ़ोन करें (मुफ़्त, सुबह 6 से रात 10 बजे तक, "
          "हर दिन, अपनी भाषा में), या पत्ती का नमूना अपने नज़दीकी **कृषि विज्ञान केंद्र (KVK)** पर ले जाएँ।",
    "pa": f"**ਮਦਦ ਚਾਹੀਦੀ ਹੈ?** **ਕਿਸਾਨ ਕਾਲ ਸੈਂਟਰ, {KCC_NUMBER}** 'ਤੇ ਫ਼ੋਨ ਕਰੋ (ਮੁਫ਼ਤ, ਸਵੇਰੇ 6 ਤੋਂ ਰਾਤ 10 ਵਜੇ ਤੱਕ, "
          "ਹਰ ਰੋਜ਼, ਆਪਣੀ ਭਾਸ਼ਾ ਵਿੱਚ), ਜਾਂ ਪੱਤੇ ਦਾ ਨਮੂਨਾ ਆਪਣੇ ਨੇੜਲੇ **ਕ੍ਰਿਸ਼ੀ ਵਿਗਿਆਨ ਕੇਂਦਰ (KVK)** ਲੈ ਜਾਓ।",
}

# Each entry: what it is, do now, prevent next season; each tip is (text, source keys).
ADVICE = {
    "yellow_rust": {
        "en": {
            "what": "Yellow rust (stripe rust): rows of bright yellow powder in stripes along the leaf. It spreads "
                    "fast in cool weather with on-and-off rain.",
            "do": [
                ("Check several plants across the field. Rub a leaf: yellow powder on your finger is a sign of rust.", ["ppqs"]),
                ("Get it confirmed by your KVK or agriculture officer before you spray.", ["iiwbr", "kvk"]),
                ("If rust is confirmed: Propiconazole 25 EC, 1 ml per litre of water (200 ml in 200 litres for one acre).", ["iiwbr"]),
                ("Spray only in clear weather, not when it is rainy, foggy or dewy. Follow the label, including the waiting time before harvest.", ["iiwbr", "ppqs"]),
            ],
            "prevent": [
                ("Sow rust-resistant varieties recommended for your area.", ["ppqs"]),
                ("Do not use too much nitrogen fertiliser, and avoid waterlogging.", ["ppqs"]),
                ("Remove infected crop remains and keep the field clean.", ["ppqs"]),
            ],
        },
        "hi": {
            "what": "पीला रतुआ (धारीदार रतुआ): पत्ती पर लंबी धारियों में चमकीला पीला पाउडर। ठंडे मौसम और "
                    "रुक-रुक कर होने वाली बारिश में यह तेज़ी से फैलता है।",
            "do": [
                ("खेत में कई पौधों की जाँच करें। पत्ती को उंगली से रगड़ें: उंगली पर पीला पाउडर रतुआ का संकेत है।", ["ppqs"]),
                ("छिड़काव से पहले अपने कृषि विज्ञान केंद्र या कृषि अधिकारी से पुष्टि करवाएँ।", ["iiwbr", "kvk"]),
                ("रतुआ की पुष्टि हो तो: प्रोपिकोनाज़ोल 25 EC, 1 मि.ली. प्रति लीटर पानी (एक एकड़ के लिए 200 मि.ली. 200 लीटर पानी में)।", ["iiwbr"]),
                ("छिड़काव केवल साफ़ मौसम में करें, बारिश, कोहरे या ओस में नहीं। लेबल का पालन करें, कटाई से पहले का प्रतीक्षा समय भी।", ["iiwbr", "ppqs"]),
            ],
            "prevent": [
                ("अपने क्षेत्र के लिए सुझाई गई रतुआ-रोधी किस्में बोएँ।", ["ppqs"]),
                ("नाइट्रोजन खाद ज़्यादा न डालें और खेत में पानी जमा न होने दें।", ["ppqs"]),
                ("संक्रमित फसल अवशेष हटाएँ और खेत साफ़ रखें।", ["ppqs"]),
            ],
        },
        "pa": {
            "what": "ਪੀਲੀ ਕੁੰਗੀ (ਧਾਰੀਦਾਰ ਕੁੰਗੀ): ਪੱਤੇ 'ਤੇ ਲੰਬੀਆਂ ਧਾਰੀਆਂ ਵਿੱਚ ਚਮਕੀਲਾ ਪੀਲਾ ਪਾਊਡਰ। ਠੰਢੇ ਮੌਸਮ ਅਤੇ "
                    "ਰੁਕ-ਰੁਕ ਕੇ ਪੈਂਦੇ ਮੀਂਹ ਵਿੱਚ ਇਹ ਤੇਜ਼ੀ ਨਾਲ ਫੈਲਦੀ ਹੈ।",
            "do": [
                ("ਖੇਤ ਵਿੱਚ ਕਈ ਬੂਟਿਆਂ ਦੀ ਜਾਂਚ ਕਰੋ। ਪੱਤੇ ਨੂੰ ਉਂਗਲ ਨਾਲ ਰਗੜੋ: ਉਂਗਲ 'ਤੇ ਪੀਲਾ ਪਾਊਡਰ ਕੁੰਗੀ ਦੀ ਨਿਸ਼ਾਨੀ ਹੈ।", ["ppqs"]),
                ("ਛਿੜਕਾਅ ਤੋਂ ਪਹਿਲਾਂ ਆਪਣੇ ਕ੍ਰਿਸ਼ੀ ਵਿਗਿਆਨ ਕੇਂਦਰ ਜਾਂ ਖੇਤੀਬਾੜੀ ਅਫ਼ਸਰ ਤੋਂ ਪੁਸ਼ਟੀ ਕਰਵਾਓ।", ["iiwbr", "kvk"]),
                ("ਕੁੰਗੀ ਦੀ ਪੁਸ਼ਟੀ ਹੋਵੇ ਤਾਂ: ਪ੍ਰੋਪੀਕੋਨਾਜ਼ੋਲ 25 EC, 1 ਮਿ.ਲੀ. ਪ੍ਰਤੀ ਲੀਟਰ ਪਾਣੀ (ਇੱਕ ਏਕੜ ਲਈ 200 ਮਿ.ਲੀ. 200 ਲੀਟਰ ਪਾਣੀ ਵਿੱਚ)।", ["iiwbr"]),
                ("ਛਿੜਕਾਅ ਸਿਰਫ਼ ਸਾਫ਼ ਮੌਸਮ ਵਿੱਚ ਕਰੋ, ਮੀਂਹ, ਧੁੰਦ ਜਾਂ ਤ੍ਰੇਲ ਵਿੱਚ ਨਹੀਂ। ਲੇਬਲ ਦੀ ਪਾਲਣਾ ਕਰੋ, ਵਾਢੀ ਤੋਂ ਪਹਿਲਾਂ ਦਾ ਉਡੀਕ ਸਮਾਂ ਵੀ।", ["iiwbr", "ppqs"]),
            ],
            "prevent": [
                ("ਆਪਣੇ ਇਲਾਕੇ ਲਈ ਸਿਫ਼ਾਰਸ਼ ਕੀਤੀਆਂ ਕੁੰਗੀ-ਰੋਧਕ ਕਿਸਮਾਂ ਬੀਜੋ।", ["ppqs"]),
                ("ਨਾਈਟ੍ਰੋਜਨ ਖਾਦ ਵੱਧ ਨਾ ਪਾਓ ਅਤੇ ਖੇਤ ਵਿੱਚ ਪਾਣੀ ਨਾ ਖੜ੍ਹਨ ਦਿਓ।", ["ppqs"]),
                ("ਬਿਮਾਰ ਫ਼ਸਲ ਦੀ ਰਹਿੰਦ-ਖੂੰਹਦ ਹਟਾਓ ਅਤੇ ਖੇਤ ਸਾਫ਼ ਰੱਖੋ।", ["ppqs"]),
            ],
        },
    },
    "septoria": {
        "en": {
            "what": "Septoria leaf blotch: long brown patches, often with tiny black dots. It is uncommon in most "
                    "Indian wheat areas. Brown leaf spots in India are more often spot blotch or leaf blight, which look similar.",
            "do": [
                ("Do not spray based on this app alone. Take a leaf sample to your KVK to find out which leaf disease it is.", ["kvk", "spot"]),
                ("If a fungal leaf blight is confirmed, use the fungicide and dose your KVK or agriculture officer recommends, and follow the label.", ["kvk", "spot"]),
            ],
            "prevent": [
                ("Rotate crops and sow on time; early sowing helps against spot blotch.", ["spot"]),
                ("Sow varieties recommended for your area; ask your KVK which ones resist leaf blight.", ["spot", "kvk"]),
            ],
        },
        "hi": {
            "what": "सेप्टोरिया पत्ती धब्बा: लंबे भूरे धब्बे, अक्सर छोटे काले बिंदुओं के साथ। भारत के ज़्यादातर गेहूँ क्षेत्रों में "
                    "यह कम मिलता है। भारत में भूरे धब्बे ज़्यादातर स्पॉट ब्लॉच या पत्ती झुलसा होते हैं, जो इसके जैसे दिखते हैं।",
            "do": [
                ("सिर्फ़ इस ऐप के भरोसे छिड़काव न करें। पत्ती का नमूना अपने कृषि विज्ञान केंद्र ले जाकर रोग की पहचान करवाएँ।", ["kvk", "spot"]),
                ("फफूंद वाला पत्ती झुलसा पक्का हो तो कृषि विज्ञान केंद्र या कृषि अधिकारी की बताई दवा और मात्रा का उपयोग करें, और लेबल का पालन करें।", ["kvk", "spot"]),
            ],
            "prevent": [
                ("फसल चक्र अपनाएँ और समय पर बुवाई करें; जल्दी बुवाई स्पॉट ब्लॉच से बचाव में मदद करती है।", ["spot"]),
                ("अपने क्षेत्र के लिए सुझाई गई किस्में बोएँ; कृषि विज्ञान केंद्र से पूछें कि कौन सी पत्ती झुलसा रोधी हैं।", ["spot", "kvk"]),
            ],
        },
        "pa": {
            "what": "ਸੈਪਟੋਰੀਆ ਪੱਤਾ ਧੱਬਾ: ਲੰਬੇ ਭੂਰੇ ਧੱਬੇ, ਅਕਸਰ ਛੋਟੇ ਕਾਲੇ ਬਿੰਦੂਆਂ ਨਾਲ। ਭਾਰਤ ਦੇ ਬਹੁਤੇ ਕਣਕ ਇਲਾਕਿਆਂ ਵਿੱਚ "
                    "ਇਹ ਘੱਟ ਮਿਲਦਾ ਹੈ। ਭਾਰਤ ਵਿੱਚ ਭੂਰੇ ਧੱਬੇ ਬਹੁਤੀ ਵਾਰ ਸਪੌਟ ਬਲੌਚ ਜਾਂ ਪੱਤਾ ਝੁਲਸ ਹੁੰਦੇ ਹਨ, ਜੋ ਇਸ ਵਰਗੇ ਦਿਸਦੇ ਹਨ।",
            "do": [
                ("ਸਿਰਫ਼ ਇਸ ਐਪ ਦੇ ਭਰੋਸੇ ਛਿੜਕਾਅ ਨਾ ਕਰੋ। ਪੱਤੇ ਦਾ ਨਮੂਨਾ ਆਪਣੇ ਕ੍ਰਿਸ਼ੀ ਵਿਗਿਆਨ ਕੇਂਦਰ ਲੈ ਜਾ ਕੇ ਬਿਮਾਰੀ ਦੀ ਪਛਾਣ ਕਰਵਾਓ।", ["kvk", "spot"]),
                ("ਉੱਲੀ ਵਾਲਾ ਪੱਤਾ ਝੁਲਸ ਪੱਕਾ ਹੋਵੇ ਤਾਂ ਕ੍ਰਿਸ਼ੀ ਵਿਗਿਆਨ ਕੇਂਦਰ ਜਾਂ ਖੇਤੀਬਾੜੀ ਅਫ਼ਸਰ ਦੀ ਦੱਸੀ ਦਵਾਈ ਅਤੇ ਮਾਤਰਾ ਵਰਤੋ, ਅਤੇ ਲੇਬਲ ਦੀ ਪਾਲਣਾ ਕਰੋ।", ["kvk", "spot"]),
            ],
            "prevent": [
                ("ਫ਼ਸਲੀ ਚੱਕਰ ਅਪਣਾਓ ਅਤੇ ਸਮੇਂ ਸਿਰ ਬਿਜਾਈ ਕਰੋ; ਅਗੇਤੀ ਬਿਜਾਈ ਸਪੌਟ ਬਲੌਚ ਤੋਂ ਬਚਾਅ ਵਿੱਚ ਮਦਦ ਕਰਦੀ ਹੈ।", ["spot"]),
                ("ਆਪਣੇ ਇਲਾਕੇ ਲਈ ਸਿਫ਼ਾਰਸ਼ ਕੀਤੀਆਂ ਕਿਸਮਾਂ ਬੀਜੋ; ਕ੍ਰਿਸ਼ੀ ਵਿਗਿਆਨ ਕੇਂਦਰ ਤੋਂ ਪੁੱਛੋ ਕਿ ਕਿਹੜੀਆਂ ਪੱਤਾ ਝੁਲਸ ਰੋਧਕ ਹਨ।", ["spot", "kvk"]),
            ],
        },
    },
    "healthy": {
        "en": {
            "what": "No disease was found in this photo. One photo shows only one leaf, so keep checking the field.",
            "do": [
                ("Check several plants in different parts of the field every week, more often in cool, damp weather when yellow rust spreads.", ["ppqs"]),
            ],
            "prevent": [
                ("Sow resistant varieties, use balanced fertiliser and avoid waterlogging.", ["ppqs"]),
            ],
        },
        "hi": {
            "what": "इस फ़ोटो में कोई रोग नहीं मिला। एक फ़ोटो में सिर्फ़ एक पत्ती दिखती है, इसलिए खेत की जाँच करते रहें।",
            "do": [
                ("हर हफ़्ते खेत के अलग-अलग हिस्सों में कई पौधे देखें; ठंडे, नम मौसम में, जब पीला रतुआ फैलता है, और ज़्यादा बार देखें।", ["ppqs"]),
            ],
            "prevent": [
                ("रोग-रोधी किस्में बोएँ, संतुलित खाद डालें और खेत में पानी जमा न होने दें।", ["ppqs"]),
            ],
        },
        "pa": {
            "what": "ਇਸ ਫ਼ੋਟੋ ਵਿੱਚ ਕੋਈ ਬਿਮਾਰੀ ਨਹੀਂ ਮਿਲੀ। ਇੱਕ ਫ਼ੋਟੋ ਵਿੱਚ ਸਿਰਫ਼ ਇੱਕ ਪੱਤਾ ਦਿਸਦਾ ਹੈ, ਇਸ ਲਈ ਖੇਤ ਦੀ ਜਾਂਚ ਕਰਦੇ ਰਹੋ।",
            "do": [
                ("ਹਰ ਹਫ਼ਤੇ ਖੇਤ ਦੇ ਵੱਖ-ਵੱਖ ਹਿੱਸਿਆਂ ਵਿੱਚ ਕਈ ਬੂਟੇ ਦੇਖੋ; ਠੰਢੇ, ਸਿੱਲ੍ਹੇ ਮੌਸਮ ਵਿੱਚ, ਜਦੋਂ ਪੀਲੀ ਕੁੰਗੀ ਫੈਲਦੀ ਹੈ, ਹੋਰ ਵਾਰ ਦੇਖੋ।", ["ppqs"]),
            ],
            "prevent": [
                ("ਰੋਗ-ਰੋਧਕ ਕਿਸਮਾਂ ਬੀਜੋ, ਸੰਤੁਲਿਤ ਖਾਦ ਪਾਓ ਅਤੇ ਖੇਤ ਵਿੱਚ ਪਾਣੀ ਨਾ ਖੜ੍ਹਨ ਦਿਓ।", ["ppqs"]),
            ],
        },
    },
    "other_wheat_condition": {
        "en": {
            "what": "Something else: another disease, pest damage or a nutrient problem. The app cannot name it.",
            "do": [
                ("Do not spray yet. Show a leaf sample to your KVK or call the Kisan Call Centre to find out what it is.", ["kvk", "kcc"]),
            ],
            "prevent": [],
        },
        "hi": {
            "what": "कुछ और: कोई दूसरा रोग, कीट से नुकसान या पोषक तत्व की कमी। ऐप इसका नाम नहीं बता सकता।",
            "do": [
                ("अभी छिड़काव न करें। पत्ती का नमूना कृषि विज्ञान केंद्र को दिखाएँ या किसान कॉल सेंटर पर फ़ोन करके पता करें कि यह क्या है।", ["kvk", "kcc"]),
            ],
            "prevent": [],
        },
        "pa": {
            "what": "ਕੁਝ ਹੋਰ: ਕੋਈ ਹੋਰ ਬਿਮਾਰੀ, ਕੀੜਿਆਂ ਦਾ ਨੁਕਸਾਨ ਜਾਂ ਖ਼ੁਰਾਕੀ ਤੱਤਾਂ ਦੀ ਘਾਟ। ਐਪ ਇਸ ਦਾ ਨਾਮ ਨਹੀਂ ਦੱਸ ਸਕਦੀ।",
            "do": [
                ("ਅਜੇ ਛਿੜਕਾਅ ਨਾ ਕਰੋ। ਪੱਤੇ ਦਾ ਨਮੂਨਾ ਕ੍ਰਿਸ਼ੀ ਵਿਗਿਆਨ ਕੇਂਦਰ ਨੂੰ ਦਿਖਾਓ ਜਾਂ ਕਿਸਾਨ ਕਾਲ ਸੈਂਟਰ 'ਤੇ ਫ਼ੋਨ ਕਰਕੇ ਪਤਾ ਕਰੋ ਕਿ ਇਹ ਕੀ ਹੈ।", ["kvk", "kcc"]),
            ],
            "prevent": [],
        },
    },
}

# Shown instead of disease advice when the app withheld its estimate (not sure / unfamiliar photo).
UNSURE = {
    "en": {"what": "The app could not tell from this photo.",
           "do": [("Take a new photo: one leaf, in focus, in daylight, filling most of the frame. If you still see "
                   "spots or powder on the leaves, show a sample to your KVK.", ["kvk"])],
           "prevent": []},
    "hi": {"what": "इस फ़ोटो से ऐप पहचान नहीं कर सका।",
           "do": [("नई फ़ोटो लें: एक पत्ती, साफ़ फ़ोकस में, दिन की रोशनी में, फ़्रेम के ज़्यादातर हिस्से में। अगर पत्तियों पर "
                   "धब्बे या पाउडर फिर भी दिखे, तो नमूना कृषि विज्ञान केंद्र को दिखाएँ।", ["kvk"])],
           "prevent": []},
    "pa": {"what": "ਇਸ ਫ਼ੋਟੋ ਤੋਂ ਐਪ ਪਛਾਣ ਨਹੀਂ ਕਰ ਸਕੀ।",
           "do": [("ਨਵੀਂ ਫ਼ੋਟੋ ਲਓ: ਇੱਕ ਪੱਤਾ, ਸਾਫ਼ ਫ਼ੋਕਸ ਵਿੱਚ, ਦਿਨ ਦੀ ਰੌਸ਼ਨੀ ਵਿੱਚ, ਫ਼ਰੇਮ ਦੇ ਬਹੁਤੇ ਹਿੱਸੇ ਵਿੱਚ। ਜੇ ਪੱਤਿਆਂ 'ਤੇ "
                   "ਧੱਬੇ ਜਾਂ ਪਾਊਡਰ ਫਿਰ ਵੀ ਦਿਸੇ, ਤਾਂ ਨਮੂਨਾ ਕ੍ਰਿਸ਼ੀ ਵਿਗਿਆਨ ਕੇਂਦਰ ਨੂੰ ਦਿਖਾਓ।", ["kvk"])],
           "prevent": []},
}


def advice_for(label: str | None, lang: str = "en") -> dict:
    """Advice block for a class label (None = estimate withheld). Falls back to English."""
    table = UNSURE if label is None else ADVICE.get(label, UNSURE)
    return table.get(lang) or table["en"]


def sources_used(block: dict) -> list[tuple[str, str]]:
    keys = []
    for text, srcs in block["do"] + block["prevent"]:
        keys += [k for k in srcs if k not in keys]
    keys += [k for k in ("kcc",) if k not in keys]  # the helpline is always shown
    return [SOURCES[k] for k in keys]


def as_text(label: str | None) -> str:
    """English advice as plain text, given to the chat so its answers match what the page shows."""
    b = advice_for(label, "en")
    lines = [b["what"]] + ["Do now: " + t for t, _ in b["do"]] + ["Prevent: " + t for t, _ in b["prevent"]]
    return "\n".join(lines)
