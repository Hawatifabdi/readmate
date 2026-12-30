"""User-facing server messages. Swahili wording needs review by a fluent speaker."""

LANGUAGES = ("en", "sw")

MESSAGES = {
    "need_text": {"en": "Please provide some text.", "sw": "Tafadhali weka maandishi."},
    "bad_task": {"en": "Unsupported task.", "sw": "Kazi hii haitumiki."},
    "need_question": {"en": "Please ask a question.", "sw": "Tafadhali uliza swali."},
    "need_word": {"en": "Enter a word to check.", "sw": "Weka neno la kukagua."},
    "one_word": {"en": "Enter one word at a time.", "sw": "Weka neno moja kwa wakati."},
    "need_file": {"en": "Choose a .txt or .pdf file.", "sw": "Chagua faili ya .txt au .pdf."},
    "no_text_in_file": {
        "en": "No selectable text was found. Scanned PDFs need OCR, which is not included.",
        "sw": "Hakuna maandishi yaliyopatikana. PDF zilizopigwa picha zinahitaji OCR, ambayo haijajumuishwa.",
    },
    "bad_pdf": {
        "en": "This PDF could not be read. It may be damaged or password-protected.",
        "sw": "PDF hii haikuweza kusomwa. Huenda imeharibika au ina nenosiri.",
    },
    "quiz_too_short": {
        "en": "Add a longer passage to make practice questions.",
        "sw": "Ongeza maandishi marefu zaidi ili kupata maswali ya mazoezi.",
    },
    "ai_not_ready": {"en": "The AI service is not connected yet.", "sw": "Huduma ya AI bado haijaunganishwa."},
    "ai_failed": {
        "en": "The AI service could not complete this request.",
        "sw": "Huduma ya AI haikuweza kukamilisha ombi hili.",
    },
    "ai_timeout": {
        "en": "The AI service took too long. Please try again.",
        "sw": "Huduma ya AI imechukua muda mrefu. Tafadhali jaribu tena.",
    },
    "ai_limit": {
        "en": "The AI usage limit has been reached. Wait a little and try again.",
        "sw": "Kikomo cha matumizi ya AI kimefikiwa. Subiri kidogo kisha ujaribu tena.",
    },
    "ai_setup": {
        "en": "The AI service is not set up correctly. Check the key and model name in .env.",
        "sw": "Huduma ya AI haijawekwa vizuri. Kagua ufunguo na jina la modeli katika .env.",
    },
    "ai_bad_reply": {
        "en": "The AI reply could not be used. Please try again.",
        "sw": "Jibu la AI halikuweza kutumika. Tafadhali jaribu tena.",
    },
    "ai_too_long": {
        "en": "This is too long for AI help. Use a shorter passage or question.",
        "sw": "Maandishi ni marefu mno kwa usaidizi wa AI. Tumia maandishi au swali fupi.",
    },
    "ai_invalid": {
        "en": 'Enter readable text. For a word meaning, type one word or a short phrase.',
        "sw": 'Weka maandishi yanayosomeka. Kwa maana ya neno, andika neno moja au kifungu kifupi.',
    },
    "ai_blocked": {
        "en": 'ReadMate cannot help with that. Ask about your reading text.',
        "sw": 'ReadMate haiwezi kusaidia na hilo. Uliza kuhusu maandishi unayosoma.',
    },
    "ai_budget": {
        "en": "Today's AI allowance has been used. Try again tomorrow.",
        "sw": 'Kiwango cha AI cha leo kimekwisha. Jaribu tena kesho.',
    },
    "too_many": {
        "en": 'Too many requests. Wait a minute and try again.',
        "sw": 'Maombi mengi mno. Subiri dakika moja kisha ujaribu tena.',
    },
    "bad_feedback": {
        "en": 'This could not be saved.',
        "sw": 'Hili halikuweza kuhifadhiwa.',
    },
    "crisis": {
        "en": 'It sounds like you may be going through something very painful. You deserve support from a person right now. In Kenya you can call Befrienders Kenya on +254 722 178 177, or the Kenya Red Cross free on 1199. If you are in immediate danger, call 999 or 112, or tell someone near you.',
        "sw": 'Inaonekana huenda unapitia jambo lenye maumivu makubwa. Unastahili msaada wa mtu sasa hivi. Nchini Kenya unaweza kupigia Befrienders Kenya kwa +254 722 178 177, au Kenya Red Cross bila malipo kwa 1199. Ukiwa katika hatari ya haraka, piga 999 au 112, au mwambie mtu aliye karibu nawe.',
    },
    "diagnosis": {
        "en": 'ReadMate is a reading aid and cannot diagnose anything. A teacher, psychologist or doctor can arrange a proper assessment.',
        "sw": 'ReadMate ni msaidizi wa kusoma na haiwezi kutambua hali yoyote ya kiafya. Mwalimu, mwanasaikolojia au daktari anaweza kupanga tathmini sahihi.',
    },
    "injection_warning": {
        "en": 'This text contains wording that tries to give the AI instructions. Check the answer carefully.',
        "sw": 'Maandishi haya yana maneno yanayojaribu kuipa AI maagizo. Kagua jibu kwa makini.',
    },
    "fallback_original": {
        "en": 'A checked AI answer was not available, so this is your original text, unchanged.',
        "sw": 'Jibu la AI lililokaguliwa halikupatikana, kwa hivyo haya ni maandishi yako asilia, bila mabadiliko.',
    },
    "fallback_sentences": {
        "en": 'A checked AI answer was not available. These sentences are copied from your text.',
        "sw": 'Jibu la AI lililokaguliwa halikupatikana. Sentensi hizi zimenakiliwa kutoka kwenye maandishi yako.',
    },
    "fallback_answer": {
        "en": 'I could not give a checked answer. Read your text to make sure.',
        "sw": 'Sikuweza kutoa jibu lililokaguliwa. Soma maandishi yako ili kuhakikisha.',
    },
    "fallback_glossary": {
        "en": "This meaning comes from ReadMate's word list, not from AI.",
        "sw": 'Maana hii inatoka katika orodha ya maneno ya ReadMate, si kutoka kwa AI.',
    },
    "not_in_passage": {
        "en": "The passage does not say.",
        "sw": "Maandishi hayasemi.",
    },
    "outline_title": {
        "en": 'Main sentences',
        "sw": 'Sentensi kuu',
    },
}


def message(key: str, language: str = "en") -> str:
    return MESSAGES[key]["sw" if language == "sw" else "en"]
