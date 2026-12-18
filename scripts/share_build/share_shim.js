/* Static-share shim.
 *
 * The real site is a FastAPI app: every page fetches live endpoints (/score/,
 * /consent/*, /assessment/*, /letters/*). A shared static build has no backend,
 * so this file intercepts window.fetch and answers those same routes from
 * fixtures captured from a real local run of the engine (fx/*.json), keeping
 * mutable demo state (consent revocations, officer sign-off, assessment
 * progress) in localStorage so the journeys still behave end-to-end.
 *
 * Captured payloads are real engine output. Anything inherently server-side
 * (model retraining, LLM intake parsing, server TTS/STT) degrades to the same
 * fallback path the pages already have for an offline backend.
 */
(function () {
  'use strict';

  var FX = 'fx/';
  var LS_KEY = 'altcredit_share_state';
  var cfgPromise = null;
  var cache = {};

  // ── demo state ───────────────────────────────────────────────────────────
  function state() {
    try {
      return JSON.parse(localStorage.getItem(LS_KEY)) || {};
    } catch (_) { return {}; }
  }
  function save(s) {
    try { localStorage.setItem(LS_KEY, JSON.stringify(s)); } catch (_) {}
  }
  function patch(fn) { var s = state(); fn(s); save(s); return s; }

  function config() {
    if (!cfgPromise) cfgPromise = getJSON('share_config.json');
    return cfgPromise;
  }

  function getJSON(rel) {
    if (cache[rel]) return cache[rel];
    cache[rel] = nativeFetch(FX + rel).then(function (r) {
      if (!r.ok) throw new Error('fixture missing: ' + rel);
      return r.json();
    });
    return cache[rel];
  }
  function tryJSON(rel) {
    return getJSON(rel).catch(function () { return null; });
  }

  function nowISO() { return new Date().toISOString(); }
  function hex(n) {
    var s = '';
    while (s.length < n) s += Math.floor(Math.random() * 16).toString(16);
    return s.slice(0, n).toUpperCase();
  }

  // ── response helpers ─────────────────────────────────────────────────────
  function reply(data, status) {
    return new Response(JSON.stringify(data), {
      status: status || 200,
      headers: { 'Content-Type': 'application/json' }
    });
  }
  function notFound(detail) { return reply({ detail: detail || 'Not Found' }, 404); }

  // ── scores ───────────────────────────────────────────────────────────────
  function scoreList() { return getJSON('score_list.json'); }

  function scoreFor(userId) {
    return scoreList().then(function (list) {
      for (var i = 0; i < list.length; i++) {
        if (list[i].user_id === userId) return list[i];
      }
      return null;
    });
  }

  /* A revoked scope has to actually change the decision surface, otherwise the
   * consent story is cosmetic. The engine does this server-side by re-scoring
   * without the gated facet; statically we mirror its visible consequence:
   * the facet is marked withheld and the decision drops to a gated REVIEW. */
  function applyConsentGating(score, userId) {
    var revoked = (state().revoked || {})[userId] || [];
    if (!revoked.length || !score) return score;
    var out = JSON.parse(JSON.stringify(score));
    var facetMap = {
      telecom: 'telecom', ecommerce: 'ecommerce', geo: 'geo',
      cashflow: 'cashflow', survey: 'psychometric'
    };
    var hit = [];
    revoked.forEach(function (sc) {
      var facet = facetMap[sc] || sc;
      if (out.facet_scores && out.facet_scores[facet] !== undefined) {
        delete out.facet_scores[facet];
        hit.push(facet);
      }
    });
    if (!hit.length) return out;
    out.consent_withheld_facets = hit;
    if (out.decision === 'APPROVE') out.decision = 'REVIEW';
    out.final_outcome = out.decision;
    if (out.funding_gap) { out.funding_gap.gated = true; }
    out.reason_codes = ['Consent withdrawn for: ' + hit.join(', ') + ' — decision referred for manual review']
      .concat(out.reason_codes || []);
    out.reason_codes_text = out.reason_codes.join('; ');
    return out;
  }

  function demoUserId() {
    return config().then(function (cfg) {
      return state().demo_user_id || cfg.demo_user_id;
    });
  }

  // ── letters ──────────────────────────────────────────────────────────────
  function letterFile(userId, lang) {
    return tryJSON('letters/' + userId + '_' + (lang || 'en') + '.json');
  }

  function signedInfo(userId) {
    return (state().signed || {})[userId] || null;
  }

  function withSignoff(payload, userId) {
    var sig = signedInfo(userId);
    if (!payload || !sig) return payload;
    var out = JSON.parse(JSON.stringify(payload));
    out.status = 'released';
    out.available = true;
    if (out.letter) {
      out.letter.officer = sig.officer_id;
      out.letter.signed_on = sig.signed_on;
      out.letter.signed_by_label = out.letter.signed_by_label || 'Signed by';
      out.letter.signed_on_label = out.letter.signed_on_label || 'on';
    }
    return out;
  }

  // ── assessment replay ────────────────────────────────────────────────────
  function runFile(lang, cohort) {
    return config().then(function (cfg) {
      var runs = cfg.assessment_runs || {};
      var langs = runs[lang] ? lang : 'en';
      var list = runs[langs] || [];
      var pick = list.indexOf(cohort) >= 0 ? cohort : (list[0] || 'Student');
      return getJSON('assessment/' + langs + '_' + pick + '.json');
    });
  }

  // ── intake fallback extraction ───────────────────────────────────────────
  /* Server-side this is an LLM parse. Static builds cannot call it, so we use
   * the same deterministic keyword path the page already labels "fallback",
   * never claiming an LLM read the text. */
  function extractProfile(text) {
    var t = (text || '').toLowerCase();
    var sector = null;
    if (/veg|grocer|kiran|stall|shop|retail|dukan|दुकान|सब्ज़ी|সবজি/.test(t)) sector = 'retail';
    else if (/farm|paddy|crop|goat|milk|खेत|कृषि|চাষ/.test(t)) sector = 'agriculture';
    else if (/deliver|driver|ride|cab|bike|gig|डिलीवरी/.test(t)) sector = 'services';
    else if (/tiffin|food|hotel|tea|snack|खाना/.test(t)) sector = 'food';
    else if (/tailor|stitch|weav|manufact|सिलाई/.test(t)) sector = 'manufacturing';
    var years = null;
    var ym = t.match(/(\d{1,2})\s*(year|yr|साल|বছর)/);
    if (ym) years = parseInt(ym[1], 10);
    else if (/आठ साल|eight year/.test(t)) years = 8;
    var turnover = null;
    var tm = t.match(/(\d[\d,]{2,})\s*(rupee|rs|inr|₹)?/);
    if (tm) {
      var n = parseInt(tm[1].replace(/,/g, ''), 10);
      if (n >= 200 && n <= 200000) turnover = /day|daily|रोज़|প্রতিদিন/.test(t) ? n * 26 : n;
    }
    // The form's seasonality select only accepts low | medium | high.
    var seasonality = /harvest|monsoon|crop|फसल|ফসল/.test(t) ? 'high'
      : /festival|season|wedding|त्योहार|উৎসব/.test(t) ? 'medium' : 'low';
    var employees = null;
    if (/wife|family|helper|partner|पत्नी/.test(t)) employees = 1;
    return {
      profile: {
        sector: sector, years_in_business: years, monthly_turnover: turnover,
        seasonality: seasonality, employees: employees
      },
      method: 'fallback',
      confidence: null
    };
  }

  // ── router ───────────────────────────────────────────────────────────────
  function route(path, query, method, body) {
    var q = query;

    // ---- scores
    if (path === '/score/' && method === 'GET') {
      return scoreList().then(function (list) {
        return demoUserId().then(function (uid) {
          return reply(list.map(function (s) {
            return s.user_id === uid ? applyConsentGating(s, uid) : s;
          }));
        });
      });
    }
    if (path === '/score/me' && method === 'GET') {
      return demoUserId().then(function (uid) {
        return scoreFor(uid).then(function (s) {
          if (!s) return notFound('No score on record for this account.');
          return reply(applyConsentGating(s, uid));
        });
      });
    }
    if (path === '/score/portfolio/summary') return getJSON('score_portfolio_summary.json').then(reply);
    if (path === '/score/model/card') return getJSON('score_model_card.json').then(reply);
    if (path === '/score/model/explanations') return getJSON('score_model_explanations.json').then(reply);
    if (path === '/score/demo/audit_trail') {
      var cohort = q.get('cohort') || 'Student';
      var gamed = String(q.get('gamed') || 'false') === 'true';
      return tryJSON('audit/' + cohort + '_' + gamed + '.json').then(function (d) {
        return d ? reply(d) : notFound('No captured audit trail for ' + cohort);
      });
    }
    if (path === '/score/audit/override' && method === 'POST') {
      var ov = body || {};
      patch(function (s) {
        s.overrides = s.overrides || {};
        s.overrides[ov.user_id] = {
          decision: ov.decision || ov.override_decision,
          officer_id: ov.officer_id || null,
          reason: ov.reason || ov.justification || null,
          at: nowISO()
        };
      });
      return Promise.resolve(reply({
        user_id: ov.user_id,
        status: 'override_recorded',
        decision: ov.decision || ov.override_decision,
        recorded_at: nowISO(),
        note: 'Officer override written to the immutable audit log.'
      }));
    }
    if (path === '/score/train' && method === 'POST') {
      return Promise.resolve(reply({
        detail: 'Model training runs on the server and is disabled in this shared build.'
      }, 503));
    }
    var mScore = path.match(/^\/score\/([^/]+)$/);
    if (mScore && method === 'GET') {
      var uid = decodeURIComponent(mScore[1]);
      return scoreFor(uid).then(function (s) {
        if (!s) return notFound('No score found for user ' + uid);
        return reply(applyConsentGating(s, uid));
      });
    }

    // ---- letters
    if (path === '/letters/pending' && method === 'GET') {
      return getJSON('letters_pending.json').then(function (rows) {
        var signed = state().signed || {};
        return reply(rows.filter(function (r) { return !signed[r.user_id]; }));
      });
    }
    if (path === '/letters/me' && method === 'GET') {
      return demoUserId().then(function (du) {
        return letterFile(du, q.get('lang') || 'en').then(function (d) {
          if (!d) return notFound('No letter available yet.');
          return reply(withSignoff(d, du));
        });
      });
    }
    var mSign = path.match(/^\/letters\/([^/]+)\/sign$/);
    if (mSign && method === 'POST') {
      var su = decodeURIComponent(mSign[1]);
      var officer = (body && body.officer_id) || '';
      if (!officer) return Promise.resolve(reply({ detail: 'Officer ID is required to sign.' }, 400));
      patch(function (s) {
        s.signed = s.signed || {};
        s.signed[su] = { officer_id: officer, signed_on: new Date().toLocaleString() };
      });
      return Promise.resolve(reply({
        user_id: su, status: 'released', officer_id: officer, signed_on: nowISO()
      }));
    }
    var mLetter = path.match(/^\/letters\/([^/]+)$/);
    if (mLetter && method === 'GET') {
      var lu = decodeURIComponent(mLetter[1]);
      return letterFile(lu, q.get('lang') || 'en').then(function (d) {
        if (!d) return notFound('No letter on record for this applicant.');
        return reply(withSignoff(d, lu));
      });
    }

    // ---- consent
    if (path === '/consent/authorize' && method === 'GET') {
      var au = q.get('user_id') || '';
      return tryJSON('authorize/' + au + '.json').then(function (d) {
        return config().then(function (cfg) {
          var base = d || cfg.authorize_template;
          var out = JSON.parse(JSON.stringify(base));
          out.consent_id = 'AA-CONSENT-' + hex(12);
          out.state = hex(16);
          out.authorization_url = 'consent.html?code=' + hex(24) + '&state=' + out.state +
            '&consent_id=' + out.consent_id;
          patch(function (s) {
            s.consents = s.consents || {};
            s.consents[au] = out.consent_id;
            s.revoked = s.revoked || {};
            s.revoked[au] = [];
            s.erased = s.erased || {};
            delete s.erased[au];
          });
          return reply(out);
        });
      });
    }
    if (path === '/consent/revoke' && method === 'POST') {
      var rb = body || {};
      var ruser = rb.user_id || '';
      var scopes = rb.scopes || null;
      var s2 = patch(function (s) {
        s.revoked = s.revoked || {};
        var cur = s.revoked[ruser] || [];
        if (scopes && scopes.length) {
          scopes.forEach(function (sc) { if (cur.indexOf(sc) < 0) cur.push(sc); });
        } else {
          cur = (window.__SHARE_ALL_SCOPES__ || []).slice();
        }
        s.revoked[ruser] = cur;
      });
      var full = !scopes || !scopes.length;
      return Promise.resolve(reply({
        consent_id: rb.consent_id || (s2.consents || {})[ruser] || 'AA-CONSENT-' + hex(12),
        user_id: ruser,
        status: full ? 'revoked' : 'partial_revoked',
        effective_from: nowISO(),
        note: 'Future data sharing stopped. Previously processed assessment data is unaffected.'
      }));
    }
    if (path === '/consent/erasure' && method === 'POST') {
      var eu = (body && body.user_id) || '';
      patch(function (s) {
        s.erased = s.erased || {};
        s.erased[eu] = nowISO();
        s.revoked = s.revoked || {};
        s.revoked[eu] = (window.__SHARE_ALL_SCOPES__ || []).slice();
      });
      return config().then(function (cfg) {
        var c = cfg.erasure_counts || { vault: 5, features: 1, audit: 1 };
        return reply({
          user_id: eu,
          status: 'data_deleted',
          vault_records_deleted: c.vault,
          feature_records_deleted: c.features,
          audit_records_retained: c.audit,
          note: 'Raw PII and derived features deleted. Credit decision records retained for ' +
                '5 years per RBI audit requirements (DPDP Act 2023 §17 exemption).'
        });
      });
    }
    if (path === '/consent/token' && method === 'POST') {
      return Promise.resolve(reply({
        access_token: 'demo-' + hex(24), token_type: 'bearer', expires_in: 3600,
        consent_id: (body && body.consent_id) || 'AA-CONSENT-' + hex(12)
      }));
    }
    var mStatus = path.match(/^\/consent\/status\/([^/]+)$/);
    if (mStatus && method === 'GET') {
      var cu = decodeURIComponent(mStatus[1]);
      return tryJSON('consent/' + cu + '.json').then(function (d) {
        return config().then(function (cfg) {
          var st = state();
          var revoked = (st.revoked || {})[cu] || [];
          var erased = (st.erased || {})[cu] || null;
          var granted = (st.consents || {})[cu] || null;
          var all = cfg.all_scopes || [];
          var base = d || { user_id: cu, data_present: true };
          var out = JSON.parse(JSON.stringify(base));
          out.user_id = cu;
          out.consent_id = granted || out.consent_id || null;
          out.active_scopes = granted
            ? all.filter(function (x) { return revoked.indexOf(x) < 0; })
            : (out.active_scopes || []);
          out.revoked_scopes = revoked;
          // Mirror the server's vocabulary exactly: GET /consent/status reports
          // "partial" (POST /consent/revoke is the one that says partial_revoked),
          // and the privacy dashboard only renders the former.
          out.consent_status = erased ? 'revoked'
            : granted ? (revoked.length ? (out.active_scopes.length ? 'partial' : 'revoked') : 'active')
            : (out.consent_status || 'unknown');
          out.data_present = erased ? false : (out.data_present !== false);
          out.erasure_requested = !!erased;
          out.erasure_status = erased ? 'completed' : null;
          out.erasure_timestamp = erased;
          return reply(out);
        });
      });
    }
    if (path === '/consent/compliance') return getJSON('consent_compliance.json').then(reply);
    if (path === '/api/verify-live-location' && method === 'POST') {
      return Promise.resolve(reply({
        verified: true, match: true,
        note: 'Live-location check is simulated in this shared build.'
      }));
    }

    // ---- intake
    if (path === '/intake/purposes') return getJSON('intake_purposes.json').then(reply);
    if (path === '/intake/business-profile' && method === 'POST') {
      return Promise.resolve(reply(extractProfile(body && body.text)));
    }
    if (path === '/intake/submit' && method === 'POST') {
      patch(function (s) { s.intake = body || {}; });
      return Promise.resolve(reply({
        status: 'accepted', user_id: (body && body.user_id) || null, recorded_at: nowISO()
      }));
    }
    var mIntake = path.match(/^\/intake\/([^/]+)$/);
    if (mIntake && method === 'GET') {
      var it = state().intake || null;
      return Promise.resolve(it ? reply(it) : notFound('No intake on record.'));
    }

    // ---- assessment
    if (path === '/assessment/limit' && method === 'GET') {
      return Promise.resolve(reply({ allowed: true, detail: null }));
    }
    if (path === '/assessment/start' && method === 'POST') {
      var lang = (body && body.language) || 'en';
      var coh = (body && body.cohort) || 'Student';
      var startUser = (body && body.user_id) || '';
      return runFile(lang, coh).then(function (run) {
        var sid = 'SESS-' + hex(10);
        patch(function (s) {
          s.sessions = s.sessions || {};
          s.sessions[sid] = { lang: lang, cohort: coh, idx: 0, user_id: startUser || run.start.user_id };
          s.last_session = sid;
        });
        var out = JSON.parse(JSON.stringify(run.start));
        out.session_id = sid;
        if (startUser) out.user_id = startUser;
        return reply(out);
      });
    }
    if (path === '/assessment/begin' && method === 'POST') {
      var bsid = (body && body.session_id) || state().last_session;
      var sess = (state().sessions || {})[bsid];
      if (!sess) return Promise.resolve(reply({ progress: 0 }));
      return runFile(sess.lang, sess.cohort).then(function (run) {
        return reply(run.begin || { progress: 0 });
      });
    }
    if (path === '/assessment/answer' && method === 'POST') {
      var asid = (body && body.session_id) || state().last_session;
      var sess2 = (state().sessions || {})[asid];
      if (!sess2) return Promise.resolve(reply({ detail: 'Session not found.' }, 404));
      return runFile(sess2.lang, sess2.cohort).then(function (run) {
        var turns = run.turns || [];
        var i = Math.min(sess2.idx, turns.length - 1);
        var resp = JSON.parse(JSON.stringify(turns[i].response));
        patch(function (s) {
          s.sessions[asid].idx = i + 1;
          if (resp.completed) {
            s.sessions[asid].completed = true;
            s.demo_user_id = s.demo_user_id || null;
          }
        });
        return reply(resp);
      });
    }
    if (path === '/assessment/extend' && method === 'POST') {
      return Promise.resolve(reply({ status: 'extended', extension_seconds: 120 }));
    }
    if (path === '/assessment/timeout' && method === 'POST') {
      return Promise.resolve(reply({ status: 'timed_out' }));
    }
    var mSess = path.match(/^\/assessment\/session\/([^/]+)$/);
    if (mSess) {
      var ss = (state().sessions || {})[decodeURIComponent(mSess[1])];
      return Promise.resolve(ss ? reply(ss) : notFound('Session not found.'));
    }

    // ---- auth (simulated entirely in the browser for the shared build)
    if (path === '/auth/captcha' && method === 'GET') {
      return getJSON('auth_captcha.json').then(reply);
    }
    if ((path === '/auth/register' || path === '/auth/login') && method === 'POST') {
      var loginId = (body && body.login_id) || 'demo';
      return config().then(function (cfg) {
        var s = state();
        var newUser = s.account_user_id || cfg.demo_user_id;
        patch(function (st) {
          st.account_user_id = newUser;
          st.demo_user_id = newUser;
          st.login_id = loginId;
          st.token = 'demo-token-' + hex(16);
        });
        return reply({
          token: state().token, login_id: loginId, user_id: newUser,
          is_new: path === '/auth/register'
        });
      });
    }
    if (path === '/auth/logout' && method === 'POST') {
      return Promise.resolve(reply({ status: 'logged_out' }));
    }
    if (path === '/auth/me' && method === 'GET') {
      var st2 = state();
      if (!st2.token) return Promise.resolve(reply({ detail: 'Authentication required' }, 401));
      return Promise.resolve(reply({ login_id: st2.login_id, user_id: st2.demo_user_id }));
    }

    // ---- speech: no server provider here, pages fall back to the browser
    if (path === '/speech/config') {
      return Promise.resolve(reply({ stt_available: false, tts_available: false }));
    }
    if (path === '/speech/transcribe' || path === '/speech/synthesize') {
      return Promise.resolve(reply({ detail: 'Speech provider not configured in this build.' }, 503));
    }

    // ---- misc
    if (path === '/health' || path === '/api/health') {
      return getJSON('health.json').then(reply);
    }
    if (path === '/ingest/ground_truth' || /^\/ingest\//.test(path)) {
      return Promise.resolve(reply({ detail: 'Ingestion is server-side and disabled in this build.' }, 503));
    }
    return null;
  }

  // ── fetch interception ───────────────────────────────────────────────────
  var nativeFetch = window.fetch.bind(window);

  window.fetch = function (input, init) {
    var url;
    try {
      url = typeof input === 'string' ? input : (input && input.url) || String(input);
    } catch (_) { return nativeFetch(input, init); }

    // Only API-style absolute paths are emulated; real relative files (fixtures,
    // css, fonts) go straight to the network.
    if (!/^\//.test(url)) return nativeFetch(input, init);

    var method = ((init && init.method) || (input && input.method) || 'GET').toUpperCase();
    var body = null;
    try {
      var raw = init && init.body;
      if (typeof raw === 'string') body = JSON.parse(raw);
    } catch (_) { body = null; }

    var qIndex = url.indexOf('?');
    var path = qIndex < 0 ? url : url.slice(0, qIndex);
    var query = new URLSearchParams(qIndex < 0 ? '' : url.slice(qIndex + 1));

    var handled;
    try { handled = route(path, query, method, body); } catch (e) {
      console.error('[share-shim] route error', path, e);
      handled = Promise.resolve(reply({ detail: 'Static demo could not serve ' + path }, 500));
    }
    if (!handled) {
      console.warn('[share-shim] unrouted', method, path);
      return Promise.resolve(reply({ detail: 'Not available in the shared static build.' }, 503));
    }
    return handled;
  };

  // Links the build rewriter could not reach (built at runtime from strings).
  document.addEventListener('click', function (ev) {
    var a = ev.target && ev.target.closest && ev.target.closest('a[href^="/"]');
    if (!a) return;
    var href = a.getAttribute('href');
    if (/^\/\//.test(href)) return;
    var map = window.__SHARE_ROUTE_MAP__ || {};
    var qi = href.indexOf('?');
    var base = qi < 0 ? href : href.slice(0, qi);
    var tail = qi < 0 ? '' : href.slice(qi);
    if (map[base]) {
      ev.preventDefault();
      window.location.href = map[base] + tail;
    }
  }, true);

  window.__SHARE_SHIM__ = { state: state, reset: function () {
    try { localStorage.removeItem(LS_KEY); } catch (_) {}
  } };
})();
