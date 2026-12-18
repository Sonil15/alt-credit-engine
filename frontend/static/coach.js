// What-if coach panel, shared by the borrower result page and the officer's Score
// Explainer. Renders the `coach` block of a score payload (see convergence/coach.py).
// Strings live here in EN/HI/BN so both pages render it the same way.
(function () {
  const I18N = {
    en: {
      'title-approve': 'Your path to approval',
      'title-review': 'Your path to a review',
      'title-partial': 'What would raise your score',
      'intro': 'Each step below is a change you can make. The points come straight from the scoring model, re-run with that change.',
      'points': 'points',
      'rule-lifted': 'removes the automatic rejection rule',
      'after': 'Score after this step',
      'sum-approve': 'Do all of these and your score reaches {score}: Approve.',
      'sum-approve-1': 'Do this and your score reaches {score}: Approve.',
      'sum-review': 'Do all of these and your score reaches {score}, so a loan officer will review your application instead of rejecting it.',
      'sum-partial': 'These steps add {points} points (to {score}). That is not yet enough for automatic approval, so a loan officer will look at your application.',
      'blocked': 'Your score would pass the approval line ({line}), but a safety check still sends the application to a loan officer: {gate}.',
      'peer-typical': 'Each step only asks for what a typical borrower like you already does.',
      'peer-strong': 'Each step asks for what the stronger half of borrowers like you already do.',
      'time': 'Changes count once they show up in your data, which usually takes a few months.',
      'none-approved': 'Your application is already approved, so there is nothing to change.',
      'none-peer': 'You are already at or above a typical borrower like you on everything you can change. A loan officer will make the final call.',
      'none-data': 'We could not suggest changes, because the data you shared has nothing a person can change in the short term.',
      'gate-affordability': 'the amount requested is more than your income can repay',
      'gate-anomaly': 'the overall profile looks unusual and needs a person to check it',
      'gate-conformal': 'the model is not confident enough to decide alone',
      'gate-panel': 'the checking models disagree with the main model',
      'gate-thin_file': 'there is too little data to decide automatically',
      'gate-confidence': 'there is too little data to decide automatically',
      'gate-red_flag': 'a lending policy rule applies',
      'outcome-APPROVE': 'Approve', 'outcome-REVIEW': 'Review', 'outcome-REJECT': 'Reject',
      'step-avg_days_late': 'Pay bills and recharges on time: bring your average delay down from {from} to {to} days',
      'step-missed_payments_count': 'Don’t miss any more bills, so missed payments on your record fall from {from} to {to}',
      'step-sms_bill_delay': 'Pay bills soon after the SMS reminder: from about {from} days to {to}',
      'step-resilience_coefficient': 'Keep a small buffer in your bank account, so your balance recovers quickly after a lean month',
      'step-trend_slope': 'Save a little each month, so your bank balance grows over time',
      'step-monthly_spend_volatility': 'Keep your online spending steady from month to month (swings of about {to} instead of {from})',
      'step-cashflow_volatility': 'Keep the money going in and out of your account steady from month to month (swings of about {to} instead of {from})',
      'step-cash_burn_rate': 'Spread your spending across the month, not mostly in the week after payday',
      'step-small_dues_payment_promptness': 'Settle small dues and shared bills promptly',
      'step-utility_payment_consistency': 'Pay electricity, gas and water bills every month without gaps',
      'step-upi_spend_consistency': 'Use UPI regularly for everyday spending',
      'step-grocery_spend_stability': 'Keep household grocery spending steady from month to month',
      'step-daily_transaction_count': 'Take more of your daily sales through your UPI QR code so they are on record (about {to} a day instead of {from})',
      'step-input_purchase_consistency': 'Buy seed, fertiliser and other inputs regularly through your Kisan Credit Card or another recorded channel',
      'step-enam_receipt_volume': 'Sell more of your crop through e-NAM mandis, so the sales are on record',
    },
    hi: {
      'title-approve': 'मंज़ूरी तक पहुँचने का रास्ता',
      'title-review': 'समीक्षा तक पहुँचने का रास्ता',
      'title-partial': 'आपका स्कोर कैसे बढ़ सकता है',
      'intro': 'नीचे हर कदम एक ऐसा बदलाव है जो आप कर सकते हैं। अंक सीधे स्कोरिंग मॉडल से आते हैं, उसी बदलाव के साथ दोबारा चलाकर।',
      'points': 'अंक',
      'rule-lifted': 'स्वतः अस्वीकृति का नियम हट जाता है',
      'after': 'इस कदम के बाद स्कोर',
      'sum-approve': 'ये सभी कदम उठाएँ, तो आपका स्कोर {score} तक पहुँचता है: मंज़ूर।',
      'sum-approve-1': 'यह कदम उठाएँ, तो आपका स्कोर {score} तक पहुँचता है: मंज़ूर।',
      'sum-review': 'ये सभी कदम उठाएँ, तो आपका स्कोर {score} तक पहुँचता है, और आपका आवेदन अस्वीकार होने के बजाय ऋण अधिकारी की समीक्षा में जाएगा।',
      'sum-partial': 'ये कदम {points} अंक जोड़ते हैं ({score} तक)। यह स्वतः मंज़ूरी के लिए अभी काफ़ी नहीं है, इसलिए ऋण अधिकारी आपका आवेदन देखेंगे।',
      'blocked': 'आपका स्कोर मंज़ूरी की सीमा ({line}) पार कर लेगा, लेकिन एक सुरक्षा जाँच के कारण आवेदन फिर भी ऋण अधिकारी के पास जाएगा: {gate}।',
      'peer-typical': 'हर कदम में बस उतना ही माँगा गया है जितना आप जैसा एक आम उधारकर्ता पहले से करता है।',
      'peer-strong': 'हर कदम में उतना माँगा गया है जितना आप जैसे बेहतर आधे उधारकर्ता पहले से करते हैं।',
      'time': 'बदलाव तब गिने जाते हैं जब वे आपके डेटा में दिखने लगते हैं, जिसमें आमतौर पर कुछ महीने लगते हैं।',
      'none-approved': 'आपका आवेदन पहले से मंज़ूर है, इसलिए कुछ बदलने की ज़रूरत नहीं है।',
      'none-peer': 'जिन चीज़ों को आप बदल सकते हैं, उन सब में आप पहले से आप जैसे आम उधारकर्ता के बराबर या उससे आगे हैं। अंतिम फ़ैसला ऋण अधिकारी करेंगे।',
      'none-data': 'हम कोई बदलाव नहीं सुझा सके, क्योंकि आपके साझा किए गए डेटा में ऐसा कुछ नहीं है जिसे कम समय में बदला जा सके।',
      'gate-affordability': 'माँगी गई राशि आपकी आय से चुकाई जा सकने वाली राशि से ज़्यादा है',
      'gate-anomaly': 'कुल प्रोफ़ाइल असामान्य दिखती है और किसी व्यक्ति को जाँचनी होगी',
      'gate-conformal': 'मॉडल अकेले फ़ैसला करने के लिए पर्याप्त आश्वस्त नहीं है',
      'gate-panel': 'जाँच करने वाले मॉडल मुख्य मॉडल से असहमत हैं',
      'gate-thin_file': 'स्वतः फ़ैसले के लिए डेटा बहुत कम है',
      'gate-confidence': 'स्वतः फ़ैसले के लिए डेटा बहुत कम है',
      'gate-red_flag': 'ऋण नीति का एक नियम लागू होता है',
      'outcome-APPROVE': 'मंज़ूर', 'outcome-REVIEW': 'समीक्षा', 'outcome-REJECT': 'अस्वीकृत',
      'step-avg_days_late': 'बिल और रिचार्ज समय पर भरें: औसत देरी {from} दिन से घटाकर {to} दिन करें',
      'step-missed_payments_count': 'अब कोई बिल न छोड़ें, ताकि आपके रिकॉर्ड में छूटे भुगतान {from} से घटकर {to} हो जाएँ',
      'step-sms_bill_delay': 'SMS रिमाइंडर आने के तुरंत बाद बिल भरें: लगभग {from} दिन से {to} दिन',
      'step-resilience_coefficient': 'बैंक खाते में थोड़ी बचत हमेशा रखें, ताकि कम कमाई वाले महीने के बाद बैलेंस जल्दी सँभल जाए',
      'step-trend_slope': 'हर महीने थोड़ा बचाएँ, ताकि समय के साथ आपका बैंक बैलेंस बढ़े',
      'step-monthly_spend_volatility': 'हर महीने ऑनलाइन खर्च एक जैसा रखें (उतार-चढ़ाव लगभग {from} की जगह {to})',
      'step-cashflow_volatility': 'खाते में आने-जाने वाला पैसा हर महीने एक जैसा रखें (उतार-चढ़ाव लगभग {from} की जगह {to})',
      'step-cash_burn_rate': 'खर्च पूरे महीने में बाँटें, ज़्यादातर तनख्वाह के बाद वाले हफ़्ते में नहीं',
      'step-small_dues_payment_promptness': 'छोटे बकाया और साझा बिल तुरंत चुकाएँ',
      'step-utility_payment_consistency': 'बिजली, गैस और पानी के बिल हर महीने बिना चूके भरें',
      'step-upi_spend_consistency': 'रोज़ के खर्च के लिए नियमित रूप से UPI इस्तेमाल करें',
      'step-grocery_spend_stability': 'घर का राशन-खर्च हर महीने एक जैसा रखें',
      'step-daily_transaction_count': 'अपनी रोज़ की ज़्यादा बिक्री UPI QR कोड से लें, ताकि वह रिकॉर्ड में आए (रोज़ लगभग {from} की जगह {to})',
      'step-input_purchase_consistency': 'बीज, खाद और दूसरी चीज़ें नियमित रूप से किसान क्रेडिट कार्ड या किसी रिकॉर्ड होने वाले माध्यम से खरीदें',
      'step-enam_receipt_volume': 'अपनी फ़सल का ज़्यादा हिस्सा e-NAM मंडियों में बेचें, ताकि बिक्री रिकॉर्ड में आए',
    },
    bn: {
      'title-approve': 'অনুমোদন পাওয়ার পথ',
      'title-review': 'পর্যালোচনা পর্যন্ত পৌঁছানোর পথ',
      'title-partial': 'কীভাবে আপনার স্কোর বাড়তে পারে',
      'intro': 'নিচের প্রতিটি ধাপ এমন একটি পরিবর্তন যা আপনি করতে পারেন। পয়েন্টগুলো সরাসরি স্কোরিং মডেল থেকে আসে, সেই পরিবর্তন দিয়ে আবার চালিয়ে।',
      'points': 'পয়েন্ট',
      'rule-lifted': 'স্বয়ংক্রিয় প্রত্যাখ্যানের নিয়ম উঠে যায়',
      'after': 'এই ধাপের পরে স্কোর',
      'sum-approve': 'এই সবগুলো করলে আপনার স্কোর {score}-এ পৌঁছায়: অনুমোদিত।',
      'sum-approve-1': 'এটি করলে আপনার স্কোর {score}-এ পৌঁছায়: অনুমোদিত।',
      'sum-review': 'এই সবগুলো করলে আপনার স্কোর {score}-এ পৌঁছায়, ফলে আবেদন প্রত্যাখ্যাত না হয়ে একজন ঋণ কর্মকর্তা সেটি পর্যালোচনা করবেন।',
      'sum-partial': 'এই ধাপগুলো {points} পয়েন্ট যোগ করে ({score} পর্যন্ত)। স্বয়ংক্রিয় অনুমোদনের জন্য এটি এখনও যথেষ্ট নয়, তাই একজন ঋণ কর্মকর্তা আপনার আবেদন দেখবেন।',
      'blocked': 'আপনার স্কোর অনুমোদনের সীমা ({line}) পার হবে, কিন্তু একটি নিরাপত্তা যাচাইয়ের কারণে আবেদনটি তবুও ঋণ কর্মকর্তার কাছে যাবে: {gate}।',
      'peer-typical': 'প্রতিটি ধাপে শুধু ততটুকুই চাওয়া হয়েছে যতটা আপনার মতো একজন সাধারণ ঋণগ্রহীতা ইতিমধ্যেই করেন।',
      'peer-strong': 'প্রতিটি ধাপে ততটা চাওয়া হয়েছে যতটা আপনার মতো ভালো অর্ধেক ঋণগ্রহীতা ইতিমধ্যেই করেন।',
      'time': 'পরিবর্তনগুলো তখনই গোনা হয় যখন সেগুলো আপনার ডেটায় দেখা যায়, যাতে সাধারণত কয়েক মাস লাগে।',
      'none-approved': 'আপনার আবেদন ইতিমধ্যেই অনুমোদিত, তাই কিছু বদলানোর দরকার নেই।',
      'none-peer': 'যা যা আপনি বদলাতে পারেন, সবকিছুতেই আপনি ইতিমধ্যে আপনার মতো একজন সাধারণ ঋণগ্রহীতার সমান বা তার চেয়ে এগিয়ে। চূড়ান্ত সিদ্ধান্ত নেবেন একজন ঋণ কর্মকর্তা।',
      'none-data': 'আমরা কোনো পরিবর্তনের পরামর্শ দিতে পারিনি, কারণ আপনার দেওয়া ডেটায় এমন কিছু নেই যা অল্প সময়ে বদলানো যায়।',
      'gate-affordability': 'চাওয়া অর্থের পরিমাণ আপনার আয় থেকে শোধ করা সম্ভব পরিমাণের চেয়ে বেশি',
      'gate-anomaly': 'সামগ্রিক প্রোফাইলটি অস্বাভাবিক দেখাচ্ছে এবং একজন মানুষের যাচাই দরকার',
      'gate-conformal': 'মডেলটি একা সিদ্ধান্ত নেওয়ার মতো যথেষ্ট নিশ্চিত নয়',
      'gate-panel': 'যাচাইকারী মডেলগুলো মূল মডেলের সঙ্গে একমত নয়',
      'gate-thin_file': 'স্বয়ংক্রিয় সিদ্ধান্তের জন্য ডেটা খুব কম',
      'gate-confidence': 'স্বয়ংক্রিয় সিদ্ধান্তের জন্য ডেটা খুব কম',
      'gate-red_flag': 'ঋণ নীতির একটি নিয়ম প্রযোজ্য',
      'outcome-APPROVE': 'অনুমোদিত', 'outcome-REVIEW': 'পর্যালোচনা', 'outcome-REJECT': 'প্রত্যাখ্যাত',
      'step-avg_days_late': 'বিল ও রিচার্জ সময়মতো দিন: গড় দেরি {from} দিন থেকে কমিয়ে {to} দিন করুন',
      'step-missed_payments_count': 'আর কোনো বিল বাদ দেবেন না, যাতে আপনার রেকর্ডে বাদ পড়া পেমেন্ট {from} থেকে কমে {to} হয়',
      'step-sms_bill_delay': 'SMS রিমাইন্ডার আসার পরপরই বিল দিন: প্রায় {from} দিন থেকে {to} দিন',
      'step-resilience_coefficient': 'ব্যাংক অ্যাকাউন্টে সবসময় কিছু টাকা রাখুন, যাতে কম আয়ের মাসের পরে ব্যালান্স দ্রুত সামলে যায়',
      'step-trend_slope': 'প্রতি মাসে একটু করে সঞ্চয় করুন, যাতে সময়ের সঙ্গে আপনার ব্যাংক ব্যালান্স বাড়ে',
      'step-monthly_spend_volatility': 'প্রতি মাসে অনলাইন খরচ একই রকম রাখুন (ওঠানামা প্রায় {from}-এর বদলে {to})',
      'step-cashflow_volatility': 'অ্যাকাউন্টে টাকা আসা-যাওয়া প্রতি মাসে একই রকম রাখুন (ওঠানামা প্রায় {from}-এর বদলে {to})',
      'step-cash_burn_rate': 'খরচ পুরো মাস জুড়ে ভাগ করুন, বেতনের পরের সপ্তাহেই বেশিরভাগ নয়',
      'step-small_dues_payment_promptness': 'ছোট বকেয়া ও ভাগাভাগি করা বিল দ্রুত মিটিয়ে দিন',
      'step-utility_payment_consistency': 'বিদ্যুৎ, গ্যাস ও জলের বিল প্রতি মাসে বাদ না দিয়ে দিন',
      'step-upi_spend_consistency': 'রোজকার খরচে নিয়মিত UPI ব্যবহার করুন',
      'step-grocery_spend_stability': 'সংসারের মুদি খরচ প্রতি মাসে একই রকম রাখুন',
      'step-daily_transaction_count': 'রোজকার বিক্রির বেশিরভাগ UPI QR কোডে নিন, যাতে তা রেকর্ডে থাকে (দিনে প্রায় {from}-এর বদলে {to})',
      'step-input_purchase_consistency': 'বীজ, সার ও অন্যান্য উপকরণ নিয়মিত কিষাণ ক্রেডিট কার্ড বা অন্য কোনো রেকর্ড থাকা মাধ্যমে কিনুন',
      'step-enam_receipt_volume': 'ফসলের বেশি অংশ e-NAM মান্ডিতে বিক্রি করুন, যাতে বিক্রি রেকর্ডে থাকে',
    },
  };

  function currentLang() {
    try { return (typeof getCurrentLanguage === 'function' && getCurrentLanguage()) || 'en'; } catch (_) { return 'en'; }
  }

  function tr(lang, key, vars) {
    let s = (I18N[lang] && I18N[lang][key]) || I18N.en[key] || key;
    Object.entries(vars || {}).forEach(([k, v]) => { s = s.split('{' + k + '}').join(v); });
    return s;
  }

  function fmtValue(fmt, v) {
    if (v == null || isNaN(v)) return '-';
    if (fmt === 'rupee') return '₹' + (Math.round(v / 100) * 100).toLocaleString('en-IN');
    if (fmt === 'count') return String(Math.round(v));
    if (fmt === 'days') return v < 10 ? v.toFixed(1) : String(Math.round(v));
    return Number(v).toFixed(2);
  }

  function esc(s) {
    return String(s == null ? '' : s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
  }

  const OUTCOME_COLOR = { APPROVE: '#15803d', REVIEW: '#b45309', REJECT: '#b91c1c' };

  // container: element to fill. opts.mode: 'borrower' | 'officer'. opts.lang overrides.
  function renderCoach(container, coach, opts) {
    opts = opts || {};
    const lang = opts.lang || currentLang();
    const officer = opts.mode === 'officer';
    if (!container) return;
    if (!coach) { container.style.display = 'none'; return; }

    if (!coach.available) {
      const key = coach.reason === 'already_approved' ? 'none-approved'
        : coach.reason === 'already_at_peer_level' ? 'none-peer'
        : coach.reason === 'no_actionable_data' ? 'none-data' : null;
      // Borrowers who are already approved don't need an empty panel.
      if (!key || (!officer && coach.reason === 'already_approved')) { container.style.display = 'none'; return; }
      container.innerHTML = `<div style="font-size:13px;color:#475569;line-height:1.5;">${esc(tr(lang, key))}</div>`;
      container.style.display = 'block';
      return;
    }

    const final = coach.final || {};
    const titleKey = coach.reaches_approve ? 'title-approve'
      : (coach.current.outcome === 'REJECT' && final.outcome === 'REVIEW') ? 'title-review' : 'title-partial';

    const steps = (coach.steps || []).map((s, i) => {
      const action = tr(lang, 'step-' + s.feature, { from: fmtValue(s.fmt, s.from_value), to: fmtValue(s.fmt, s.to_value) });
      const pts = s.lifts_red_flag
        ? `<span style="font-size:12px;font-weight:700;color:#15803d;">${esc(tr(lang, 'rule-lifted'))}</span>`
        : `<span style="font-size:15px;font-weight:800;color:#15803d;white-space:nowrap;">+${s.points} ${esc(tr(lang, 'points'))}</span>`;
      const tech = officer
        ? `<div style="font-size:11px;color:#94a3b8;margin-top:3px;font-family:ui-monospace,monospace;">${esc(s.feature)}: ${esc(fmtValue(s.fmt, s.from_value))} → ${esc(fmtValue(s.fmt, s.to_value))}</div>`
        : '';
      return `<div class="coach-step" style="display:flex;gap:12px;align-items:flex-start;padding:12px 0;border-top:1px solid #e2e8f0;">
          <div style="flex-shrink:0;width:24px;height:24px;border-radius:50%;background:#dcfce7;color:#166534;font-weight:800;font-size:13px;display:flex;align-items:center;justify-content:center;">${i + 1}</div>
          <div style="flex:1;min-width:0;">
            <div style="font-size:14px;color:#0f172a;line-height:1.45;">${esc(action)}</div>
            ${tech}
            <div style="font-size:12px;color:#64748b;margin-top:4px;">${esc(tr(lang, 'after'))}: <strong style="color:#0f172a;">${s.score_after}</strong>
              <span style="color:${OUTCOME_COLOR[s.outcome_after] || '#334155'};font-weight:700;">· ${esc(tr(lang, 'outcome-' + s.outcome_after))}</span></div>
          </div>
          <div style="flex-shrink:0;text-align:right;">${pts}</div>
        </div>`;
    }).join('');

    const gained = (final.score || 0) - (coach.current.score || 0);
    let summary;
    if (coach.reaches_approve) {
      summary = tr(lang, coach.steps.length === 1 ? 'sum-approve-1' : 'sum-approve', { score: final.score });
    } else if (final.blocked_by) {
      summary = tr(lang, 'blocked', { line: coach.approve_score, gate: tr(lang, 'gate-' + final.blocked_by) });
    } else if (titleKey === 'title-review') {
      summary = tr(lang, 'sum-review', { score: final.score });
    } else {
      summary = tr(lang, 'sum-partial', { points: gained, score: final.score });
    }

    // Progress bar from the current score to the result, against the approve line.
    const lo = 300, hi = 900;
    const pct = v => Math.max(0, Math.min(100, ((v - lo) / (hi - lo)) * 100));
    const bar = `<div style="position:relative;height:10px;background:#e2e8f0;border-radius:6px;margin:14px 0 6px;">
        <div style="position:absolute;left:0;top:0;bottom:0;width:${pct(coach.current.score)}%;background:#94a3b8;border-radius:6px;"></div>
        <div style="position:absolute;left:${pct(coach.current.score)}%;top:0;bottom:0;width:${Math.max(0, pct(final.score) - pct(coach.current.score))}%;background:#22c55e;border-radius:0 6px 6px 0;"></div>
        <div title="${coach.approve_score}" style="position:absolute;left:${pct(coach.approve_score)}%;top:-4px;bottom:-4px;width:2px;background:#0f172a;"></div>
      </div>
      <div style="display:flex;justify-content:space-between;font-size:11px;color:#64748b;">
        <span>${coach.current.score} → <strong style="color:#15803d;">${final.score}</strong></span>
        <span>${esc(tr(lang, 'outcome-APPROVE'))} ≥ ${coach.approve_score}</span>
      </div>`;

    container.innerHTML = `
      <div style="font-size:16px;font-weight:800;color:#0f172a;margin-bottom:4px;">${esc(tr(lang, titleKey))}</div>
      <div style="font-size:12px;color:#64748b;line-height:1.5;margin-bottom:4px;">${esc(tr(lang, 'intro'))}</div>
      ${bar}
      <div style="margin-top:10px;">${steps}</div>
      <div style="border-top:1px solid #e2e8f0;padding-top:12px;font-size:14px;font-weight:700;color:#0f172a;line-height:1.5;">${esc(summary)}</div>
      <div style="font-size:12px;color:#64748b;margin-top:8px;line-height:1.5;">${esc(tr(lang, coach.peer_level === 'strong' ? 'peer-strong' : 'peer-typical'))} ${esc(tr(lang, 'time'))}</div>`;
    container.style.display = 'block';
  }

  window.renderCoach = renderCoach;
})();
