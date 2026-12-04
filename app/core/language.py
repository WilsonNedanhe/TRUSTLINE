"""Machine-drafted safety copy. Human review is tracked in docs/translation_review.json."""
from app.core.prompts import DISCLAIMER

SAFETY = {
    "en": {
        "explanation": "TrustLine could not analyse this message. Wait until you can verify it independently.",
        "actions": ["Do not reply, send money or share your PIN or OTP.",
                    "Keep a copy of the message as evidence.",
                    "Contact your provider through its official channels."],
        "disclaimer": DISCLAIMER,
        "reason": "Live analysis is unavailable.",
        "generic_flag": "Message contains fraud indicators identified by analysis",
    },
    "sn": {
        "explanation": "TrustLine yatadza kuongorora mashoko aya. Hazvina chokwadi kuti ndeechokwadi here. Mira kusvikira waongorora neimwe nzira yakavimbika.",
        "actions": ["Usapindura, usatumira mari uye usapa munhu PIN kana OTP yako.",
                    "Chengeta mashoko aya sehumbowo.",
                    "Bvunza kambani yako nenzira yayo yepamutemo."],
        "disclaimer": "TrustLine inopa rubatsiro rwekuchengeteka. Haisi zano renyanzvi. Dziviriro pamirayiro yakaipa inogona kukundikana. Kana usina chokwadi, bvunza kambani yako yemari zvakananga.",
        "reason": "Ongororo yeAI haisi kuwanikwa.",
        "generic_flag": "Ongororo yaona zviratidzo zvehutsotsi mumashoko aya.",
    },
    "nd": {
        "explanation": "I-TrustLine yehlulekile ukuhlola umlayezo lo. Akuqinisekanga ukuthi uqotho. Linda uze uqinisekise ngomunye umzila othembekileyo.",
        "actions": ["Ungaphenduli, ungathumeli imali njalo ungatsheli muntu i-PIN loba i-OTP yakho.",
                    "Gcina umlayezo lo njengobufakazi.",
                    "Buza inkampani yakho ngemizila yayo esemthethweni."],
        "disclaimer": "I-TrustLine inceda ngezokuphepha. Kayithathi indawo yeseluleko sengcitshi. Ukuvikelwa emiyalelweni eyingozi kungaphambanisa. Nxa ungelaqiniso buza inkampani yakho yemali ngqo.",
        "reason": "Ukuhlola kwe-AI akutholakali.",
        "generic_flag": "Ukuhlola kuthole izimpawu zobuqili emlayezweni lo.",
    },
}

