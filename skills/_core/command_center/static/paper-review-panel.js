/* Final judge panel of the PDF Preview tab.
 *
 * Shows the paper-reviewer's passes over the assembled manuscript, read from
 * .papersmith/paper_review.json through GET /api/paper/review: per round the
 * overall score (1-6), confidence (1-5), recommendation and the four 1-4
 * ratings; the verdict on each item the previous round raised; the remaining
 * revisions with their status; and the full report text. A round judged on
 * the systematic-review rubric (`rubric: "systematic-review"`, review papers)
 * shows instead its AMSTAR 2 overall confidence, critical flaws and
 * non-critical weaknesses, the 16 item answers and the PRISMA 2020 reporting
 * gaps; a round without `rubric` renders exactly as before. A round judged on
 * the empirical-study rubric (`rubric: "empirical-study"`, the empirical lines)
 * shows its overall risk of bias, its protocol adherence and deviations, its
 * design validity, the risk of bias per domain and the reporting-checklist
 * gaps. A round judged on the measurement-science rubric
 * (`rubric: "measurement-science"`, the hardware and lab-simulation lines)
 * shows its derived overall rating, its five criteria (design validity,
 * calibration and traceability, uncertainty, reproducibility and open
 * materials, agreement or validation) and the gaps against the line's
 * checklist. A round judged on the data-descriptor rubric
 * (`rubric: "data-descriptor"`, the data-resource line) shows its derived
 * overall rating, its five criteria (documentation completeness, collection
 * and consent, quality and technical validation, access, licence and
 * persistent identifier, reuse potential) and the gaps against the datasheets
 * checklist. A round judged on the qualitative-study rubric
 * (`rubric: "qualitative-study"`, the qualitative-participatory line) shows
 * its variant, its derived overall rating, the five criteria every variant
 * rates (reflexivity, sampling and sufficiency, analytic rigour and audit
 * trail, fit between quotes and claims, transferability), its variant's own
 * criteria (panel, consensus threshold, rounds and feedback, dissent for a
 * consensus study; context, what was done, what it taught, honest limits for
 * an experience report) and the gaps against the variant's checklist, when it
 * has one. Its one button types the next round's request into
 * the agent terminal (/paper-writing hands the compiled paper to the
 * paper-reviewer and records the round with `paper_cli.py review`); nothing
 * here writes the review file or the paper.
 *
 * Above the rounds it shows the comparison with the approved plan (`plan` of the
 * latest round that has one, and the state the server derives): the gaps with
 * what is absent and the operator's decision on each, and the items that hold.
 * Its button types the request that shows the gaps to the operator one by one;
 * the agent records the answers with `paper_cli.py review --decide`.
 *
 * Every value is escaped before insertion. Public surface (window):
 * refreshPaperReview(), launchPaperJudge(), launchPlanDecisions(),
 * PaperReviewPanel (the pure HTML builder, for tests).
 */
(function () {
  'use strict';

  const esc = (v) => String(v ?? '').replace(/[&<>"']/g, (c) => ({
    '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;',
  })[c]);
  const list = (v) => (Array.isArray(v) ? v : []);
  const obj = (v) => (v && typeof v === 'object' && !Array.isArray(v) ? v : {});

  // The dashboard catalogue (i18n.js); a bare key where it is not loaded.
  const t = (key) => (window.i18n ? window.i18n.t(key) : key);

  const VERDICT_BADGE = {
    resolved: 'badge--ok', partly: 'badge--warn', 'not resolved': 'badge--bad',
    done: 'badge--ok', applied: 'badge--ok', pending: 'badge--warn', 'not done': 'badge--bad', skipped: 'badge--info',
  };
  const badge = (v) => `<span class="badge ${VERDICT_BADGE[String(v).toLowerCase()] || 'badge--info'}">${esc(v)}</span>`;

  function roundSummary(r) {
    const ratings = obj(r.ratings);
    const chips = Object.keys(ratings).map((k) => `<span class="badge badge--info">${esc(k)} ${esc(ratings[k])}/4</span>`).join(' ');
    return `
      <div class="review-round__head" style="display:flex;flex-wrap:wrap;gap:0.5rem;align-items:center;">
        <strong>${esc(t('review.round'))} ${esc(r.round)}</strong>
        <span class="panel__meta">${esc(r.date || '')}</span>
        <span class="badge ${Number(r.overall) >= 5 ? 'badge--ok' : Number(r.overall) >= 4 ? 'badge--warn' : 'badge--bad'}">${esc(t('review.overall'))} ${esc(r.overall)}/6</span>
        <span class="badge badge--info">${esc(t('review.confidence'))} ${esc(r.confidence)}/5</span>
      </div>
      <p style="margin:0.4rem 0;"><strong>${esc(t('review.recommendation'))}:</strong> ${esc(r.recommendation || '')}</p>
      ${chips ? `<p style="margin:0.3rem 0;"><strong>${esc(t('review.ratings'))}:</strong> ${chips}</p>` : ''}`;
  }

  const isReview = (r) => r.rubric === 'systematic-review';
  const key = (v) => String(v ?? '').replace(/ /g, '_');
  const ANSWER_BADGE = { yes: 'badge--ok', 'partial yes': 'badge--warn', no: 'badge--bad', 'not applicable': 'badge--info' };
  const LEVEL_BADGE = { high: 'badge--ok', moderate: 'badge--warn', low: 'badge--bad', 'critically low': 'badge--bad' };
  const answerBadge = (a) => `<span class="badge ${ANSWER_BADGE[a] || 'badge--info'}">${esc(t(`review.amstar2.answer.${key(a)}`))}</span>`;
  const levelText = (v) => t(`review.amstar2.level.${key(v)}`);
  const itemList = (v) => (list(v).length ? list(v).map(esc).join(', ') : esc(t('review.amstar2.none')));

  // The systematic-review rubric (AMSTAR 2 and PRISMA 2020): head and tables.
  function reviewSummary(r) {
    const answers = list(r.amstar2).map((a) => `<tr><td>${esc(a.item)}</td>
      <td>${a.critical ? `<span class="badge badge--info">${esc(t('review.amstar2.critical'))}</span>` : ''}</td>
      <td>${answerBadge(a.answer)}</td><td>${esc(a.justification || '')}</td></tr>`);
    const gaps = list(r.prisma_gaps).map((g) => `<tr><td>${esc(g.item)}</td><td>${esc(g.gap || '')}</td></tr>`);
    return `
      <div class="review-round__head" style="display:flex;flex-wrap:wrap;gap:0.5rem;align-items:center;">
        <strong>${esc(t('review.round'))} ${esc(r.round)}</strong>
        <span class="panel__meta">${esc(r.date || '')}</span>
        <span class="badge badge--info">${esc(t('review.rubric.systematic'))}</span>
        <span class="badge ${LEVEL_BADGE[r.overall_confidence] || 'badge--info'}">${esc(t('review.amstar2.confidence'))}: ${esc(levelText(r.overall_confidence))}</span>
      </div>
      <p style="margin:0.4rem 0;"><strong>${esc(t('review.recommendation'))}:</strong> ${esc(r.recommendation || '')}</p>
      <p style="margin:0.3rem 0;"><strong>${esc(t('review.amstar2.flaws'))}:</strong> ${itemList(r.critical_flaws)}
        · <strong>${esc(t('review.amstar2.weaknesses'))}:</strong> ${itemList(r.non_critical_weaknesses)}</p>
      ${answers.length ? `<h4 style="margin:0.8rem 0 0.3rem;">${esc(t('review.amstar2.items'))}</h4>${table([t('review.amstar2.item'), t('review.amstar2.critical'), t('review.amstar2.answer'), t('review.amstar2.justification')], answers)}` : ''}
      ${gaps.length ? `<h4 style="margin:0.8rem 0 0.3rem;">${esc(t('review.prisma.gaps'))}</h4>${table([t('review.prisma.item'), t('review.prisma.gap')], gaps)}` : ''}`;
  }

  // The empirical-study rubric: protocol adherence, design validity, risk of bias, checklist gaps.
  const isEmpirical = (r) => r.rubric === 'empirical-study';
  const BIAS_BADGE = { low: 'badge--ok', 'some concerns': 'badge--warn', high: 'badge--bad' };
  const DESIGN_BADGE = { adequate: 'badge--ok', limited: 'badge--warn', inadequate: 'badge--bad' };
  const ADHERENCE_BADGE = { followed: 'badge--ok', deviated: 'badge--warn', 'no protocol': 'badge--bad' };
  const keyed = (map, prefix, v) => `<span class="badge ${map[v] || 'badge--info'}">${esc(t(`${prefix}.${key(v)}`))}</span>`;
  const biasText = (v) => t(`review.empirical.level.${key(v)}`);

  function empiricalSummary(r) {
    const adherence = obj(r.protocol_adherence);
    const design = obj(r.design_validity);
    const deviations = list(adherence.deviations).map((d) => `<tr><td>${esc(d.deviation || '')}</td>
      <td>${keyed({ true: 'badge--ok', false: 'badge--bad' }, 'review.empirical.declared', String(d.declared === true))}</td></tr>`);
    const domains = list(r.risk_of_bias).map((d) => `<tr><td>${esc(t(`review.empirical.domain.${key(d.domain)}`))}</td>
      <td>${keyed(BIAS_BADGE, 'review.empirical.level', d.rating)}</td><td>${esc(d.justification || '')}</td></tr>`);
    const gaps = list(r.checklist_gaps).map((g) => `<tr><td>${esc(g.item)}</td><td>${esc(g.gap || '')}</td></tr>`);
    return `
      <div class="review-round__head" style="display:flex;flex-wrap:wrap;gap:0.5rem;align-items:center;">
        <strong>${esc(t('review.round'))} ${esc(r.round)}</strong>
        <span class="panel__meta">${esc(r.date || '')}</span>
        <span class="badge badge--info">${esc(t('review.rubric.empirical'))}</span>
        <span class="badge ${BIAS_BADGE[r.overall_risk_of_bias] || 'badge--info'}">${esc(t('review.empirical.overall'))}: ${esc(biasText(r.overall_risk_of_bias))}</span>
      </div>
      <p style="margin:0.4rem 0;"><strong>${esc(t('review.recommendation'))}:</strong> ${esc(r.recommendation || '')}</p>
      <p style="margin:0.3rem 0;"><strong>${esc(t('review.empirical.adherence'))}:</strong>
        ${esc(t('review.empirical.primary_outcome'))} ${keyed(ADHERENCE_BADGE, 'review.empirical.adherence', adherence.primary_outcome)}
        · ${esc(t('review.empirical.analysis_plan'))} ${keyed(ADHERENCE_BADGE, 'review.empirical.adherence', adherence.analysis_plan)}
        · ${esc(t('review.empirical.undeclared'))}: ${esc(adherence.undeclared_deviations ?? 0)}</p>
      ${adherence.justification ? `<p class="panel__meta" style="margin:0.2rem 0;">${esc(adherence.justification)}</p>` : ''}
      <p style="margin:0.3rem 0;"><strong>${esc(t('review.empirical.design'))}:</strong> ${keyed(DESIGN_BADGE, 'review.empirical.design', design.rating)}
        ${esc(design.justification || '')}</p>
      ${deviations.length ? `<h4 style="margin:0.8rem 0 0.3rem;">${esc(t('review.empirical.deviations'))}</h4>${table([t('review.empirical.deviation'), t('review.empirical.declared')], deviations)}` : ''}
      ${domains.length ? `<h4 style="margin:0.8rem 0 0.3rem;">${esc(t('review.empirical.bias'))}</h4>${table([t('review.empirical.domain'), t('review.empirical.rating'), t('review.empirical.justification')], domains)}` : ''}
      ${gaps.length ? `<h4 style="margin:0.8rem 0 0.3rem;">${esc(t('review.empirical.gaps'))}${r.checklist ? ` (${esc(r.checklist)})` : ''}</h4>${table([t('review.empirical.item'), t('review.empirical.gap')], gaps)}` : ''}`;
  }

  // The measurement-science rubric: five rated criteria, the derived overall, checklist gaps.
  const isMeasurement = (r) => r.rubric === 'measurement-science';
  const MEASUREMENT_CRITERIA = ['design_validity', 'calibration_traceability', 'uncertainty', 'reproducibility', 'agreement'];
  const RATING_BADGE = { adequate: 'badge--ok', limited: 'badge--warn', inadequate: 'badge--bad', 'not applicable': 'badge--info' };
  const OVERALL_BADGE = { sound: 'badge--ok', 'minor concerns': 'badge--warn', 'major concerns': 'badge--bad' };
  const measurementText = (v) => t(`review.measurement.overall.${key(v)}`);

  function measurementSummary(r) {
    const criteria = MEASUREMENT_CRITERIA.map((name) => {
      const c = obj(r[name]);
      return `<tr><td>${esc(t(`review.measurement.criterion.${name}`))}</td>
      <td>${keyed(RATING_BADGE, 'review.measurement.rating', c.rating)}</td><td>${esc(c.justification || '')}</td></tr>`;
    });
    const gaps = list(r.checklist_gaps).map((g) => `<tr><td>${esc(g.item)}</td><td>${esc(g.gap || '')}</td></tr>`);
    return `
      <div class="review-round__head" style="display:flex;flex-wrap:wrap;gap:0.5rem;align-items:center;">
        <strong>${esc(t('review.round'))} ${esc(r.round)}</strong>
        <span class="panel__meta">${esc(r.date || '')}</span>
        <span class="badge badge--info">${esc(t('review.rubric.measurement'))}</span>
        <span class="badge ${OVERALL_BADGE[r.overall_rating] || 'badge--info'}">${esc(t('review.measurement.overall'))}: ${esc(measurementText(r.overall_rating))}</span>
      </div>
      <p style="margin:0.4rem 0;"><strong>${esc(t('review.recommendation'))}:</strong> ${esc(r.recommendation || '')}</p>
      <h4 style="margin:0.8rem 0 0.3rem;">${esc(t('review.measurement.criteria'))}</h4>${table([t('review.measurement.criterion'), t('review.measurement.rating'), t('review.measurement.justification')], criteria)}
      ${gaps.length ? `<h4 style="margin:0.8rem 0 0.3rem;">${esc(t('review.measurement.gaps'))}${r.checklist ? ` (${esc(r.checklist)})` : ''}</h4>${table([t('review.measurement.item'), t('review.measurement.gap')], gaps)}` : ''}`;
  }

  // The data-descriptor rubric: five rated criteria, the derived overall, datasheets gaps.
  const isDescriptor = (r) => r.rubric === 'data-descriptor';
  const DESCRIPTOR_CRITERIA = ['documentation_completeness', 'collection_consent', 'technical_validation',
    'access_licence', 'reuse_potential'];
  const descriptorText = (v) => t(`review.descriptor.overall.${key(v)}`);

  function descriptorSummary(r) {
    const criteria = DESCRIPTOR_CRITERIA.map((name) => {
      const c = obj(r[name]);
      return `<tr><td>${esc(t(`review.descriptor.criterion.${name}`))}</td>
      <td>${keyed(RATING_BADGE, 'review.descriptor.rating', c.rating)}</td><td>${esc(c.justification || '')}</td></tr>`;
    });
    const gaps = list(r.checklist_gaps).map((g) => `<tr><td>${esc(g.item)}</td><td>${esc(g.gap || '')}</td></tr>`);
    return `
      <div class="review-round__head" style="display:flex;flex-wrap:wrap;gap:0.5rem;align-items:center;">
        <strong>${esc(t('review.round'))} ${esc(r.round)}</strong>
        <span class="panel__meta">${esc(r.date || '')}</span>
        <span class="badge badge--info">${esc(t('review.rubric.descriptor'))}</span>
        <span class="badge ${OVERALL_BADGE[r.overall_rating] || 'badge--info'}">${esc(t('review.descriptor.overall'))}: ${esc(descriptorText(r.overall_rating))}</span>
      </div>
      <p style="margin:0.4rem 0;"><strong>${esc(t('review.recommendation'))}:</strong> ${esc(r.recommendation || '')}</p>
      <h4 style="margin:0.8rem 0 0.3rem;">${esc(t('review.descriptor.criteria'))}</h4>${table([t('review.descriptor.criterion'), t('review.descriptor.rating'), t('review.descriptor.justification')], criteria)}
      ${gaps.length ? `<h4 style="margin:0.8rem 0 0.3rem;">${esc(t('review.descriptor.gaps'))}${r.checklist ? ` (${esc(r.checklist)})` : ''}</h4>${table([t('review.descriptor.item'), t('review.descriptor.gap')], gaps)}` : ''}`;
  }

  // The qualitative-study rubric: the common criteria, the variant's own, the derived overall, the gaps.
  const isQualitative = (r) => r.rubric === 'qualitative-study';
  const QUALITATIVE_COMMON = ['reflexivity', 'sampling_sufficiency', 'analytic_rigour', 'quote_claim_fit',
    'transferability'];
  const QUALITATIVE_VARIANTS = {
    'qualitative-mixed': [],
    'consensus-foresight': ['panel_composition', 'consensus_threshold', 'rounds_feedback', 'dissent_reported'],
    'experience-report': ['context', 'what_was_done', 'what_it_taught', 'honest_limits'],
  };
  const qualitativeText = (v) => t(`review.qualitative.overall.${key(v)}`);
  const variantKey = (v) => String(v ?? '').replace(/[- ]/g, '_');

  function qualitativeSummary(r) {
    const names = QUALITATIVE_COMMON.concat(QUALITATIVE_VARIANTS[r.variant] || []);
    const criteria = names.map((name) => {
      const c = obj(r[name]);
      return `<tr><td>${esc(t(`review.qualitative.criterion.${name}`))}</td>
      <td>${keyed(RATING_BADGE, 'review.qualitative.rating', c.rating)}</td><td>${esc(c.justification || '')}</td></tr>`;
    });
    const gaps = list(r.checklist_gaps).map((g) => `<tr><td>${esc(g.item)}</td><td>${esc(g.gap || '')}</td></tr>`);
    return `
      <div class="review-round__head" style="display:flex;flex-wrap:wrap;gap:0.5rem;align-items:center;">
        <strong>${esc(t('review.round'))} ${esc(r.round)}</strong>
        <span class="panel__meta">${esc(r.date || '')}</span>
        <span class="badge badge--info">${esc(t('review.rubric.qualitative'))}</span>
        <span class="badge badge--info">${esc(t('review.qualitative.variant'))}: ${esc(t(`review.qualitative.variant.${variantKey(r.variant)}`))}</span>
        <span class="badge ${OVERALL_BADGE[r.overall_rating] || 'badge--info'}">${esc(t('review.qualitative.overall'))}: ${esc(qualitativeText(r.overall_rating))}</span>
      </div>
      <p style="margin:0.4rem 0;"><strong>${esc(t('review.recommendation'))}:</strong> ${esc(r.recommendation || '')}</p>
      <h4 style="margin:0.8rem 0 0.3rem;">${esc(t('review.qualitative.criteria'))}</h4>${table([t('review.qualitative.criterion'), t('review.qualitative.rating'), t('review.qualitative.justification')], criteria)}
      ${gaps.length ? `<h4 style="margin:0.8rem 0 0.3rem;">${esc(t('review.qualitative.gaps'))}${r.checklist ? ` (${esc(r.checklist)})` : ''}</h4>${table([t('review.qualitative.item'), t('review.qualitative.gap')], gaps)}` : ''}`;
  }

  const summary = (r) => (isQualitative(r) ? qualitativeSummary(r) : isDescriptor(r) ? descriptorSummary(r) : isMeasurement(r) ? measurementSummary(r)
    : isEmpirical(r) ? empiricalSummary(r) : isReview(r) ? reviewSummary(r) : roundSummary(r));
  const headline = (r) => (isQualitative(r) ? esc(qualitativeText(r.overall_rating))
    : isDescriptor(r) ? esc(descriptorText(r.overall_rating)) : isMeasurement(r) ? esc(measurementText(r.overall_rating))
    : isEmpirical(r) ? esc(biasText(r.overall_risk_of_bias))
    : isReview(r) ? esc(levelText(r.overall_confidence)) : `${esc(r.overall)}/6`);

  function table(head, rows) {
    if (!rows.length) return '';
    return `<div class="table-responsive"><table class="data-table"><thead><tr>${head.map((h) => `<th>${esc(h)}</th>`).join('')}</tr></thead>
      <tbody>${rows.join('')}</tbody></table></div>`;
  }

  function roundDetail(r) {
    const items = list(r.items).map((i) => `<tr><td>${esc(i.item)}</td><td>${badge(i.verdict)}</td><td>${esc(i.evidence || '')}</td></tr>`);
    const revs = list(r.revisions).map((v) => `<tr><td>${esc(v.rank)}</td><td>${esc(v.text)}</td><td>${badge(v.status || 'pending')}</td><td>${esc(v.note || '')}</td></tr>`);
    const excluded = list(r.excluded);
    return `
      ${items.length ? `<h4 style="margin:0.8rem 0 0.3rem;">${esc(t('review.items'))}</h4>${table([t('review.item'), t('review.verdict'), t('review.evidence')], items)}` : ''}
      ${revs.length ? `<h4 style="margin:0.8rem 0 0.3rem;">${esc(t('review.revisions'))}</h4>${table(['#', t('review.item'), t('review.status'), t('review.evidence')], revs)}` : ''}
      ${excluded.length ? `<p class="panel__meta" style="margin-top:0.5rem;"><strong>${esc(t('review.excluded'))}:</strong> ${excluded.map(esc).join('; ')}</p>` : ''}
      ${r.report ? `<details style="margin-top:0.6rem;"><summary>${esc(t('review.report'))}</summary>
        <pre style="white-space:pre-wrap;font-size:0.78rem;max-height:520px;overflow:auto;">${esc(r.report)}</pre></details>` : ''}`;
  }

  // The comparison with the approved plan: gaps first, then what the paper holds.
  const PLAN_BADGE = { kept: 'badge--ok', tested: 'badge--ok', 'not needed': 'badge--info', internal: 'badge--info',
    partly: 'badge--warn', changed: 'badge--warn', missing: 'badge--bad', 'not tested': 'badge--bad' };
  const PLAN_STATE = { closed: 'badge--ok', stale: 'badge--warn', restore: 'badge--warn', undecided: 'badge--bad',
    'not-compared': 'badge--bad', unreadable: 'badge--bad' };
  const DECISION_BADGE = { restore: 'badge--warn', accept: 'badge--ok' };

  function planDecision(i) {
    const d = obj(i.decision);
    if (!d.decision) return `<span class="badge badge--bad">${esc(t('review.plan.owed'))}</span>`;
    return `${keyed(DECISION_BADGE, 'review.plan.decision', d.decision)} <span class="panel__meta">${esc(d.by || '')} · ${esc(d.date || '')}</span>
      <div>${esc(d.words || '')}</div>`;
  }

  function planBlock(rounds, found) {
    const state = obj(found);
    if (!state.state || state.state === 'no-plan') return '';
    const compared = rounds.find((r) => list(obj(r.plan).items).length);
    const items = list(obj(obj(compared).plan).items);
    const gaps = items.filter((i) => i.gap);
    const rows = gaps.map((i) => `<tr><td>${esc(t(`review.plan.kind.${key(i.kind)}`))}<div class="panel__meta">${esc(i.id)}</div></td><td>${esc(i.text)}</td>
      <td>${keyed(PLAN_BADGE, 'review.plan.answer', i.paper)}</td><td>${keyed(PLAN_BADGE, 'review.plan.answer', i.experiments)}</td>
      <td>${esc(list(i.absent).join('; '))}${i.note ? `<div class="panel__meta">${esc(i.note)}</div>` : ''}</td><td>${planDecision(i)}</td></tr>`);
    const held = items.filter((i) => !i.gap).map((i) => `<tr><td>${esc(t(`review.plan.kind.${key(i.kind)}`))}</td><td>${esc(i.text)}</td>
      <td>${keyed(PLAN_BADGE, 'review.plan.answer', i.paper)}</td><td>${esc(list(i.quotes)[0] || i.note || '')}</td></tr>`);
    const changed = list(state.changed);
    return `<div class="review-plan" style="margin-bottom:0.8rem;">
      <h4 style="margin:0.4rem 0;">${esc(t('review.plan.title'))}
        <span class="badge ${PLAN_STATE[state.state] || 'badge--info'}">${esc(t(`review.plan.state.${String(state.state).replace(/-/g, '_')}`))}</span></h4>
      <p class="panel__meta" style="margin:0.2rem 0;">${esc(t('review.plan.count').replace('{items}', String(state.items ?? 0)).replace('{gaps}', String(state.gaps ?? 0)))}${state.detail ? ` ${esc(state.detail)}` : ''}</p>
      ${changed.length ? `<p class="panel__meta" style="margin:0.2rem 0;">${esc(t('review.plan.changed'))}: ${changed.map(esc).join(', ')}</p>` : ''}
      ${list(state.undecided).length ? `<p style="margin:0.4rem 0;"><button type="button" class="btn btn--primary btn--sm" data-plan-decisions onclick="window.launchPlanDecisions()">${esc(t('review.plan.decide'))}</button></p>` : ''}
      ${rows.length ? table([t('review.plan.item'), t('review.plan.text'), t('review.plan.paper'), t('review.plan.experiments'), t('review.plan.absent'), t('review.plan.decision')], rows) : ''}
      ${held.length ? `<details style="margin-top:0.4rem;"><summary>${esc(t('review.plan.held'))} (${held.length})</summary>${table([t('review.plan.item'), t('review.plan.text'), t('review.plan.paper'), t('review.evidence')], held)}</details>` : ''}
    </div>`;
  }

  // What the plan button types: the operator decides, the agent only asks and records.
  const PLAN_DECISIONS = '/paper-writing Show me the gaps between the paper and the approved plan that wait for my decision '
    + '(python skills/paper-writing/scripts/paper_cli.py review --plan lists the plan and the state; the latest round of '
    + '.papersmith/paper_review.json holds each gap). For each one say what the plan promised, what the paper or the experiments '
    + 'lack and what putting it back would cost, then ask me whether to restore it or accept the change. Record my answer verbatim with '
    + 'python skills/paper-writing/scripts/paper_cli.py review --decide <item> --decision restore|accept --by <me> --words "<my words>". '
    + 'Never decide for me.';

  function launchPlanDecisions() {
    if (typeof window.sendToCli === 'function') window.sendToCli(PLAN_DECISIONS, false, { kind: 'slash' });
  }

  // The round the button asks for: one past the highest recorded (1 when none);
  // 0 while the review file cannot be read, so nothing is launched.
  let nextRound = 0;

  // What the button types into the agent terminal (agent input stays English).
  function judgeCommand(round) {
    const previous = round > 1
      ? ` This round must judge every revision the previous round raised (one verdict per rank in items).`
      : '';
    return `/paper-writing Run the final judge, round ${round}: hand the compiled paper/main.tex to the paper-reviewer agent `
      + `for its full main-track review and its comparison with the approved plan, one answer per item that `
      + `python skills/paper-writing/scripts/paper_cli.py review --plan lists. Save the round JSON it returns to a scratch file and record it with `
      + `python skills/paper-writing/scripts/paper_cli.py review --input <file>; on a refusal, send the round back `
      + `to the agent with the refusal detail instead of editing it.${previous} Then show me every gap with the plan and `
      + `record my decision on each with review --decide; never decide for me.`;
  }

  function launchPaperJudge() {
    if (nextRound > 0 && typeof window.sendToCli === 'function') window.sendToCli(judgeCommand(nextRound), false, { kind: 'slash' });
  }

  function judgeAction(rounds) {
    const label = rounds.length ? t('review.launchAgain').replace('{round}', String(nextRound)) : t('review.launch');
    return `<div class="review-launch" style="display:flex;flex-wrap:wrap;gap:0.5rem;align-items:center;margin-bottom:0.6rem;">
        <button type="button" class="btn ${rounds.length ? '' : 'btn--primary '}btn--sm" data-paper-judge="${nextRound}" onclick="window.launchPaperJudge()">${esc(label)}</button>
        <span class="panel__meta">${esc(t('review.launchHint'))}</span>
      </div>`;
  }

  function render(state) {
    const s = obj(state);
    nextRound = 0;
    if (s.status && s.status !== 'ok' && s.status !== 'absent') return `<p class="banner banner--warn">${esc(t('review.invalid'))}${esc(s.status)}</p>`;
    const rounds = list(s.rounds).slice().sort((a, b) => Number(b.round) - Number(a.round));
    const highest = rounds.length ? Number(rounds[0].round) : 0;
    nextRound = Number.isFinite(highest) && highest > 0 ? Math.floor(highest) + 1 : rounds.length + 1;
    if (!rounds.length) return `${judgeAction(rounds)}${planBlock(rounds, s.plan)}<p class="panel__empty">${esc(t('review.empty'))}</p>`;
    const [latest, ...older] = rounds;
    return `${judgeAction(rounds)}${planBlock(rounds, s.plan)}
      <div class="review-round">${summary(latest)}${roundDetail(latest)}</div>
      ${older.length ? `<h4 style="margin:1rem 0 0.3rem;">${esc(t('review.history'))}</h4>${older.map((r) => `
        <details class="review-round" style="margin:0.3rem 0;"><summary>${esc(t('review.round'))} ${esc(r.round)} · ${headline(r)} · ${esc(r.recommendation || '')}</summary>
          ${summary(r)}${roundDetail(r)}</details>`).join('')}` : ''}`;
  }

  async function refreshPaperReview() {
    const host = document.getElementById('paperReviewPanel');
    if (!host) return;
    try {
      const res = await fetch('/api/paper/review', { cache: 'no-store' });
      host.innerHTML = render(await res.json());
    } catch (e) {
      host.innerHTML = `<p class="banner banner--warn">${esc(t('review.invalid'))}${esc(e && e.message)}</p>`;
    }
  }

  window.refreshPaperReview = refreshPaperReview;
  window.launchPaperJudge = launchPaperJudge;
  window.launchPlanDecisions = launchPlanDecisions;
  window.PaperReviewPanel = { render };
  document.addEventListener('languagechange', refreshPaperReview);
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', refreshPaperReview);
  else refreshPaperReview();
})();
