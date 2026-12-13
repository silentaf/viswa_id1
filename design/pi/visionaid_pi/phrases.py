"""Spoken phrases in English and Hindi (Piper voices en_US-lessac-medium and hi_IN-pratham-medium).
Numbers are written out in Hindi words so the Hindi voice does not have to guess how to read '1.6'."""

HI_DIGITS = ['शून्य', 'एक', 'दो', 'तीन', 'चार', 'पाँच', 'छह', 'सात', 'आठ', 'नौ']
HI_NAMES = {'person': 'व्यक्ति', 'bicycle': 'साइकिल', 'car': 'कार', 'motorbike': 'मोटरसाइकिल', 'bus': 'बस',
            'truck': 'ट्रक', 'train': 'ट्रेन', 'traffic light': 'ट्रैफ़िक लाइट', 'hydrant': 'हाइड्रेंट',
            'stop sign': 'स्टॉप साइन', 'bench': 'बेंच', 'dog': 'कुत्ता', 'cow': 'गाय', 'horse': 'घोड़ा',
            'chair': 'कुर्सी', 'plant pot': 'गमला', 'table': 'मेज़', 'suitcase': 'सूटकेस', 'umbrella': 'छाता',
            'pothole': 'गड्ढा'}
HI_SIDES = {'left': 'बाईं ओर', 'right': 'दाईं ओर', 'ahead': 'सामने'}
HI_SENSORS = {'left': 'बायाँ', 'right': 'दायाँ', 'head': 'ऊपर का', 'floor': 'फ़र्श का'}


IR_MM = None          # set when the LEFT channel is an IR on/off module: its fixed value means 'close', not a distance


def metres(mm, lang='en'):
    if IR_MM is not None and mm == IR_MM:
        return 'पास में' if lang == 'hi' else 'close'
    if lang == 'hi':
        if mm < 500:
            return 'आधे मीटर से कम'
        m = int(round(mm / 100.0))                 # tenths of a metre
        return '%s दशमलव %s मीटर' % (HI_DIGITS[min(m // 10, 9)], HI_DIGITS[m % 10])
    return 'under half a metre' if mm < 500 else '%.1f metres' % (mm / 1000.0)


def drop_off(lang='en'):
    return 'आगे नीचे की ओर कदम है। रुकिए।' if lang == 'hi' else 'Step down ahead. Stop.'


def check_device(which, lang='en'):
    if lang == 'hi':
        return 'डिवाइस जाँचिए: %s सेंसर।' % ' और '.join(HI_SENSORS[w] for w in which)
    return 'Check device: %s sensor.' % ' and '.join(which)


def obstacle(spoken, side, mm, lang='en'):
    if lang == 'hi':
        return '%s, %s, %s' % (HI_NAMES.get(spoken, spoken), HI_SIDES[side], metres(mm, 'hi'))
    return '%s, %s, %s' % (spoken, side, metres(mm))


def pothole(side, lang='en'):
    if lang == 'hi':
        return 'गड्ढा, %s' % HI_SIDES[side]
    return 'pothole, %s' % side


SYSTEM = {
    'ready':       {'en': 'VisionAid ready.', 'hi': 'विज़नएड तैयार है।'},
    'lang':        {'en': 'English.', 'hi': 'हिंदी।'},
    'link_lost':   {'en': 'Safety unit not responding. Use your cane.',
                    'hi': 'सुरक्षा यूनिट जवाब नहीं दे रही। छड़ी का उपयोग करें।'},
    'link_back':   {'en': 'Safety unit connected.', 'hi': 'सुरक्षा यूनिट जुड़ गई।'},
    'reading':     {'en': 'Reading.', 'hi': 'पढ़ रहा हूँ।'},
    'no_text':     {'en': 'No text found.', 'hi': 'कोई लिखावट नहीं मिली।'},
    'calibrated':  {'en': 'Floor calibrated.', 'hi': 'फ़र्श कैलिब्रेट हो गया।'},
    'fall':        {'en': 'Fall detected. Are you okay? Press a button to cancel.',
                    'hi': 'गिरने का पता चला। क्या आप ठीक हैं? रद्द करने के लिए बटन दबाएँ।'},
    'fall_ok':     {'en': 'Okay. Alert cancelled.', 'hi': 'ठीक है। अलर्ट रद्द।'},
    'sos':         {'en': 'Emergency. This person has fallen and needs help.',
                    'hi': 'आपातकाल। यह व्यक्ति गिर गया है और उसे मदद चाहिए।'},
}
