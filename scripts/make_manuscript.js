// Builds the manuscript draft. usage: node scripts/make_manuscript.js ORIG REBUILD   (run from the study folder)
const fs = require('fs');
const d = require('docx');
const { Document, Packer, Paragraph, TextRun, Table, TableRow, TableCell, WidthType, ShadingType, BorderStyle,
  AlignmentType, HeadingLevel, ImageRun, Footer, PageNumber } = d;
const ORIG = process.argv[2], RB = process.argv[3];

function csv(path) {
  const lines = fs.readFileSync(path, 'utf8').trim().split(/\r?\n/);
  const split = s => { const o = []; let c = '', q = false; for (const ch of s) { if (ch === '"') q = !q; else if (ch === ',' && !q) { o.push(c); c = ''; } else c += ch; } o.push(c); return o; };
  const h = split(lines[0]);
  return lines.slice(1).map(l => Object.fromEntries(split(l).map((v, i) => [h[i], v])));
}
const sample = csv('results/m_sample.csv');
const metrics = csv('results/m_metrics.csv');
const bootr = csv('results/m_bootstrap.csv');
const sens = csv(RB + '/results/sensitivity_H1_H2.csv');

const neg = s => s.replace(/^-/, '−');
const f = (x, k = 3) => neg((+x).toFixed(k));
const sg = (x, k = 4) => (+x > 0 ? '+' : '') + f(x, k);
const ci = (a, b, k = 4) => `[${sg(a, k)}, ${sg(b, k)}]`;
const int = x => Math.round(+x).toLocaleString('en-US');
const cap = s => s[0].toUpperCase() + s.slice(1);

const W = 9026;
const P = (t, o = {}) => new Paragraph({ children: runs(t), spacing: { after: 120, line: 264 }, alignment: AlignmentType.LEFT, ...o });
// *word* gives italics
function runs(t, base = {}) { return t.split(/(\*[^*]+\*)/).filter(Boolean).map(s => s.startsWith('*') && s.endsWith('*') && s.length > 2 ? new TextRun({ text: s.slice(1, -1), italics: true, ...base }) : new TextRun({ text: s, ...base })); }
const H1 = t => new Paragraph({ text: t, heading: HeadingLevel.HEADING_1 });
const H2 = t => new Paragraph({ text: t, heading: HeadingLevel.HEADING_2 });
const Cap = t => new Paragraph({ children: runs(t, { size: 19 }), spacing: { before: 120, after: 80 }, keepNext: true });
const Note = t => new Paragraph({ children: runs(t, { size: 17 }), spacing: { before: 60, after: 160 } });
const line = { style: BorderStyle.SINGLE, size: 6, color: '000000' }, none = { style: BorderStyle.NONE, size: 0, color: 'FFFFFF' };
function table(head, rows, widths, size = 17, long = false) {
  const total = widths.reduce((a, b) => a + b, 0);
  const cell = (t, i, isHead, isLast) => new TableCell({
    width: { size: widths[i], type: WidthType.DXA }, margins: { top: 30, bottom: 30, left: 60, right: 60 },
    shading: isHead ? { fill: 'EDEDED', type: ShadingType.CLEAR, color: 'auto' } : undefined,
    borders: { top: isHead ? line : none, bottom: isHead || isLast ? line : none, left: none, right: none },
    children: [new Paragraph({ alignment: i === 0 ? AlignmentType.LEFT : AlignmentType.CENTER, keepNext: !isLast && !long, children: [new TextRun({ text: String(t), size, bold: isHead })] })]
  });
  return new Table({ width: { size: total, type: WidthType.DXA }, columnWidths: widths,
    rows: [new TableRow({ tableHeader: true, cantSplit: true, children: head.map((t, i) => cell(t, i, true, false)) }),
      ...rows.map((r, k) => new TableRow({ cantSplit: true, children: r.map((t, i) => cell(t, i, false, k === rows.length - 1)) }))] });
}
function figure(file, w, h, caption) {
  const width = 600, height = Math.round(width * h / w);
  return [new Paragraph({ keepNext: true, spacing: { before: 120 }, children: [new ImageRun({ type: 'png', data: fs.readFileSync('figures/' + file), transformation: { width, height }, altText: { title: file.replace('.png', ''), description: caption, name: file } })] }),
    new Paragraph({ children: runs(caption, { size: 19 }), spacing: { after: 200 } })];
}

// ---------- tables from files ----------
const t1 = table(['Crop', 'Series', 'Countries', 'Panel rows', 'Validation rows', 'Validation shortfall rate', 'Test rows', 'Test shortfall rate', 'Major series'],
  sample.map(r => [cap(r.crop), int(r.series), int(r.countries), int(r.panel_rows), int(r.val_rows), f(r.val_shortfall), int(r.test_rows), f(r.test_shortfall), int(r.major_series)]),
  [1106, 860, 960, 1000, 1030, 1140, 920, 1030, 980]);
const NM = { b0: 'B0 climatology', b1: 'B1 persistence', logit_wxlag: 'Linear (weather and lag)', lgb_u: 'LightGBM (primary)', lgb_w: 'LightGBM, area weighted', mlp: 'MLP', kan: 'KAN', lgbc: 'LightGBM, compact', mlpc: 'MLP, compact', kanc: 'KAN, compact', plant_lgb: 'LightGBM, planting time', plant_kanc: 'KAN compact, planting time' };
const order = ['b0', 'b1', 'logit_wxlag', 'lgb_u', 'lgb_w', 'mlp', 'kan', 'lgbc', 'mlpc', 'kanc', 'plant_lgb', 'plant_kanc'];
const m = (s, n) => metrics.find(r => r.subset === s && r.model === n);
const t2 = table(['Model', 'Brier', 'BSS', 'PR AUC', 'ROC AUC', 'Brier', 'BSS', 'PR AUC', 'ROC AUC'],
  order.map(n => [NM[n], ...['all', 'major'].flatMap(s => { const r = m(s, n); return [f(r.Brier, 4), f(r.BSS), f(r.PR_AUC), f(r.ROC_AUC)]; })]),
  [2450, 822, 822, 822, 822, 822, 822, 822, 822]);
const t3 = table(['Model', 'RMSE', 'MAE', 'R squared', 'RMSE', 'MAE', 'R squared'],
  order.map(n => [n === 'b0' ? 'B0 trend only (anomaly 0)' : n === 'logit_wxlag' ? 'Ridge (weather and lag)' : NM[n], ...['all', 'major'].flatMap(s => { const r = m(s, n); return [f(r.RMSE, 4), f(r.MAE, 4), f(r.R2)]; })]),
  [2870, 1026, 1026, 1026, 1026, 1026, 1026]);
const br = (c, a, b) => { const r = bootr.find(x => x.comparison === c && x.A === a && x.B === b && x.metric === 'brier' && x.cluster === 'series'); return `${sg(r.diff)} ${ci(r.ci_low, r.ci_high)}`; };
const t4 = table(['Subset', 'Planting time minus persistence', 'Observed weather minus planting time', 'Planting time minus combined baselines', 'Observed weather minus combined baselines'],
  [['all', 'All series'], ['maize', 'Maize'], ['rice', 'Rice'], ['soybean', 'Soybean'], ['wheat', 'Wheat'], ['major', 'Major producers']].map(([k, n]) =>
    [n, br(k, 'p_plant_lgb', 'p_b1'), br(k, 'p_lgb_u', 'p_plant_lgb'), br(k, 'p_plant_lgb', 'p_combo'), br(k, 'p_lgb_u', 'p_combo')]),
  [1426, 1900, 1900, 1900, 1900], 16);
const SN = { 'main rebuilt': 'Main analysis (rebuild)', 'shortfall threshold 0.05': 'Shortfall threshold 0.05', 'shortfall threshold 0.15': 'Shortfall threshold 0.15', 'OLS trend': 'Ordinary least squares trend', 'T1 only (a) scored on official rows': 'Official data rows, scored only', 'T1 only (b) refitted on official rows': 'Official data rows, refitted', 'strict panel': 'Strict panel', 'wheat dominant season': 'Wheat, dominant season only', 'rice GGCMI ri1 calendar': 'Rice, alternative calendar' };
const t5 = table(['Analysis', 'H1 rows', 'H1 Brier difference [95% interval]', 'H2 rows', 'H2 RMSE difference [95% interval]'],
  Object.keys(SN).map(k => { const a = sens.find(r => r.analysis === k && r.hypothesis.startsWith('H1')), b = sens.find(r => r.analysis === k && r.hypothesis.startsWith('H2'));
    return [SN[k], int(a.n_rows), `${sg(a.diff)} ${ci(a.ci_low, a.ci_high)}`, b ? int(b.n_rows) : 'not run', b ? `${sg(b.diff)} ${ci(b.ci_low, b.ci_high)}` : 'not run']; }),
  [2726, 800, 2350, 800, 2350]);
const t6 = table(['Component', 'Main test period result (2016 to 2024)', 'What it supports'], [
  ['Compact KAN (16 inputs), shortfall', 'Brier 0.1611 against 0.1613 for persistence and 0.1403 for primary LightGBM', 'No advantage'],
  ['Hazard and shortfall association', 'Drought season risk ratio 1.68 (maize) and 1.43 (all crops); maize heat 0.93; wheat drought 1.20; wheat extreme rain 1.47', 'Only the drought association is clearly present'],
  ['Planting window shift (maize and wheat)', 'Mean hazard exposure index lower by 0.031; 53 series better, 13 worse among 108 moved', 'Lower exposure only; no yield benefit shown'],
  ['Crop ranking from GAEZ potential', 'Mean within country Kendall tau 0.287 (112 countries)', 'Modest positive agreement'],
  ['Fuzzy crop choice layer', 'Top ranked crop shortfall rate 0.173; weighted sum 0.169; risk only 0.168; potential only 0.240', 'Better than potential only, no better than simpler rules']
], [2400, 4326, 2300]);

// ---------- text ----------
const body = [];
const add = (...x) => body.push(...x);
add(new Paragraph({ heading: HeadingLevel.TITLE, children: [new TextRun('How Much Does Observed Weather Add? Predicting National Yield Shortfalls in Four Major Crops')] }));
add(P('S.K.M Shadekul Islam, Sarbajit Paul Bappy, Md. Moinul Islam, Fizar Ahmed, Fernaz Narin Nur, Abdus Sattar'),
    P('Department of Computer Science and Engineering, Daffodil International University, Daffodil Smart City, Birulia, Dhaka 1216, Bangladesh'),
    P('Equal first authors: S.K.M Shadekul Islam and Sarbajit Paul Bappy. Corresponding author: Sarbajit Paul Bappy, bappy15-6155@s.diu.edu.bd'),
    P('ORCID: S.K.M Shadekul Islam 0000-0001-8454-2058; Sarbajit Paul Bappy 0009-0006-7551-0461; Md. Moinul Islam 0009-0008-6588-4448; Fernaz Narin Nur 0000-0003-3273-0553; Abdus Sattar 0000-0001-8643-2127'),
    P('*Working draft, 5 December 2026. Not submitted.*'));

add(H1('Abstract'));
add(P('A model that uses the realised weather of a season relies on information that is not available at planting. We asked how much skill remains without it. We assembled a panel of 376 national maize, rice, soybean and wheat series from 146 countries (15,470 rows, 1981 to 2024), defined a shortfall as a yield more than 10% below a robust series trend, and trained models one year ahead. The test period, 2016 to 2024 (3,198 rows, shortfall rate 0.240), was scored once with frozen settings. A LightGBM model using realised growing season weather had a lower Brier score than a persistence baseline (0.1403 against 0.1613; difference 0.0210, 95% interval 0.0159 to 0.0262 lower), supporting the first hypothesis. The second hypothesis, lower yield anomaly error among major producers, was not supported (RMSE 0.1546 against 0.1631; interval from 0.0203 lower to 0.0015 higher). Across all series, persistence had the lowest anomaly RMSE of the models compared. When the same LightGBM model was averaged over weather from earlier seasons, giving a forecast usable at planting, its Brier score was 0.1491. In analyses chosen after the test results were seen, about 42% of the gain over persistence required observed weather, and rice showed no benefit from it. Compact neural and Kolmogorov Arnold networks did not outperform the primary model, and a fuzzy crop choice layer did no better than a weighted sum. Reported skill for national shortfalls should state clearly which weather was available at the time of prediction.'));
add(P('*Keywords:* crop yield shortfall; early warning; gradient boosting; probabilistic forecasting; FAOSTAT; reanalysis weather; calibration'));

add(H1('1. Introduction'));
add(P('Year to year weather is a large source of variation in crop yields. Climate variation has been estimated to explain roughly a third of global yield variability in major crops (Ray et al., 2015), droughts and extreme heat have been linked to measurable losses in national cereal production (Lesk et al., 2016), and growing season climate, including extremes, accounts for a substantial part of yield anomaly variance (Vogel et al., 2019).'));
add(P('Turning these relationships into useful warnings is harder, because the weather of the coming season is unknown when many decisions are made. Earlier global work found that the reliability of crop failure prediction depends strongly on lead time and on the quality of seasonal climate information (Iizumi et al., 2013), while recent preseason forecasts of maize and wheat show skill over limited but meaningful shares of harvested area (Anderson et al., 2024). Machine learning has been applied to regional yield forecasting (Paudel et al., 2021, 2022), to crop failure prediction from agroclimatic conditions over global croplands (Schillerberg and Tian, 2023) and to yield prediction with deep networks (Khaki and Wang, 2019).'));
add(P('A model fitted and evaluated with the realised weather of the target season answers a different question from a forecast issued at planting. The first describes how well weather explains a season once it has happened. The second describes what could have been said beforehand. We report both for the same models, series and test years, together with simple baselines that need no weather at all.'));
add(P('The study has two primary hypotheses. H1: a LightGBM model with weather inputs has a lower Brier score for shortfall than a persistence baseline across all series. H2: the same model family has a lower root mean squared error (RMSE) for the yield anomaly than persistence among major producers. Secondary components examine compact neural and Kolmogorov Arnold networks, prediction intervals, agroclimatic hazards, a planting date shift analysis and a simple crop ranking layer.'));

add(H1('2. Data and methods'));
add(H2('2.1 Yield data and panel'));
add(P('Annual yield, harvested area and production for maize, paddy rice, soybean and wheat were taken from the FAOSTAT Crops and livestock products bulk file dated 23 December 2025 and accessed in October 2026 (FAO, 2025). Starting from 30,873 country rows in 583 series, we kept 1981 to 2024; removed dissolved states; required positive yield and area with production present; removed rows flagged as imputed; removed rows where reported yield differed from production divided by area by both more than 5% and more than 0.05 t/ha; required a median harvested area of at least 1,000 ha and at most five internal gaps; and required at least 15 observed years before 2016 and at least one in 2016 to 2024. The final panel has 15,470 rows in 376 series (Table 1). In 3,106 of the 3,198 test rows, area and production were both flagged as official figures or figures from international organisations; the other 92 involved estimated values. Major producers were defined within each crop as the largest series that together covered 90% of harvested area in 2000 to 2014.'));
add(Cap('Table 1. Sample by crop. Shortfall means a yield more than 10% below trend.'), t1, Note('Validation covers target years 2006 to 2015 and testing covers 2016 to 2024. The row "All" counts crop and country series and distinct countries.'));

add(H2('2.2 Targets'));
add(P('For each series and target year a linear trend was fitted by Huber regression (Huber, 1964; epsilon 1.35) to earlier years only. The yield anomaly was observed yield divided by predicted trend yield, minus one. At least ten training observations were required, and anomalies were treated as undefined where the predicted trend fell below 10% of the training mean yield. A shortfall was a yield more than 0.10 (10%) below trend. Thresholds of 0.05 and 0.15 below trend, and an ordinary least squares trend, were used as sensitivity analyses.'));

add(H2('2.3 Weather, calendars and features'));
add(P('Daily maximum, minimum and mean air temperature, corrected precipitation and root zone soil wetness came from the NASA POWER archive of MERRA 2 reanalysis fields (Gelaro et al., 2017; NASA POWER, 2026). Grid cells were weighted by crop harvested area from SPAM 2020 (IFPRI, 2025) within national borders from Natural Earth. Planting dates and season lengths for maize, soybean and wheat followed the GGCMI Phase 3 crop calendar (GGCMI, 2021; Jägermeyr et al., 2021). Winter and spring wheat areas were separated with the GGCMI Phase 2 masks (GGCMI, 2020), which derive from MIRCA2000 (Portmann et al., 2010). Rice seasons and their shares came from RiceAtlas (Laborte et al., 2017).'));
add(P('There were 54 weather features. Fifteen described the whole season: mean maximum, minimum and mean temperature, precipitation, reference evapotranspiration (Hargreaves and Samani, 1985; Allen et al., 1998), soil wetness, growing degree days above 0 and 10 °C, frost days, dry days, days with at least 20 and 50 mm of rain, climatic water balance, longest dry spell and largest five day rainfall total. Each of three stages (the first 40%, the next 30% and the final 30% of the season) contributed 13 more: maximum temperature, precipitation, water balance, soil wetness, frost days, and extreme degree days and hot days above 30, 32, 34 and 35 °C. The primary heat threshold was 30 °C for maize and soybean, close to the breakpoints of 29 and 30 °C reported for United States county yields (Schlenker and Roberts, 2009); 34 °C for wheat, following Lobell et al. (2012); and 35 °C for rice. The rice value is a design choice: controlled environment work reported sterility after short exposures at anthesis from about 33.7 °C tissue temperature (Jagadish et al., 2007).'));
add(P('Within each training fold, weather features were converted to z scores by series and clipped to the range of five standard deviations on either side of zero. The full nonlinear models used these 54 values, ten context variables (training period climate means, irrigated share, latitude, mean yield level and relative trend slope), the previous year anomaly and a flag for its absence, 66 inputs in total. A compact set of 16 inputs held 13 weather summaries, irrigated share, the previous anomaly and its flag. The linear models used the 54 weather values with the lag and flag.'));

add(H2('2.4 Baselines and models'));
add(P('B0 predicted an anomaly of zero and a shortfall probability equal to the series frequency in the training years, shrunk toward the crop frequency with a weight of five observations. B1, the persistence baseline, predicted the anomaly as a crop specific coefficient times the previous year anomaly, and the shortfall probability by logistic regression on that anomaly, falling back to B0 when the previous year was missing.'));
add(P('All models were fitted separately by crop. We compared ridge regression and logistic regression (penalty 10 and inverse penalty 0.1) from scikit learn (Pedregosa et al., 2011); LightGBM (Ke et al., 2017), unweighted and weighted by harvested area, with full and compact inputs; multilayer perceptrons (MLP) and Kolmogorov Arnold networks (KAN; Liu et al., 2025) in PyTorch (Paszke et al., 2019), each with full and compact inputs. LightGBM used a learning rate of 0.03; the primary classifier had 7 leaves, at least 50 rows per leaf and 200 trees, and the primary regressor 15 leaves, at least 20 rows per leaf and 400 trees. LightGBM, MLP and KAN were each given 12 candidate configurations. Networks were trained with Adam, stopped early on the last three training years and averaged over three random seeds. Training anomalies for regression were limited to the 1st and 99th percentiles of each crop.'));

add(H2('2.5 Evaluation and hypotheses'));
add(P('Every prediction for year t used only data from years before t. Settings were chosen on target years 2006 to 2015. They were then frozen and applied to 2016 to 2024 once. Shortfall probabilities were scored with the Brier score (Brier, 1950), the Brier skill score against B0, the area under the precision recall curve (PR AUC; Saito and Rehmsmeier, 2015) and the area under the receiver operating characteristic curve (ROC AUC). Anomalies were scored with RMSE, mean absolute error (MAE) and R squared. Differences were assessed with a paired bootstrap that resampled whole crop and country series 2,000 times, with the Holm correction (Holm, 1979) across H1 and H2. Other comparisons are secondary and not corrected for multiplicity.'));
add(P('The design records available with this study were rewritten when the project was moved to a local computer. They state that the decisions preceded any test evaluation, but they are not an independently time stamped public preregistration, and we do not describe the study as preregistered. Before the test period was opened, those records also listed what would be reported. Items from that list that are not in the main text, including results for each crop, are given in Appendix A.'));

add(H2('2.6 Planting time forecasts'));
add(P('The primary model uses the realised weather of the target season and therefore cannot be issued at planting. For a planting time version we ran the same fitted model repeatedly, each time substituting the weather features of one earlier season of the same series while keeping the target year context and lag, and averaged the outputs (median 37 scenarios per prediction, range 16 to 43). Further analyses were chosen after the test results were known and are labelled post hoc: a logistic combination of the B0 and B1 probabilities with crop indicators, fitted on validation years only, and a split of the gain over persistence into parts that did and did not need observed weather, pooled, by crop and by year (Section 3.3, Table 4, Figures 2 and 3).'));

add(H2('2.7 Secondary components'));
add(P('Prediction intervals for the planting time LightGBM anomaly used split conformal calibration on the residuals of the preceding ten years, scaled by the spread between the 10th and 90th percentiles of the scenario predictions plus 0.02. Because years are not exchangeable, coverage is not guaranteed (Barber et al., 2023). Four hazards were flagged: at least three days above the heat threshold in the middle stage; a ratio of season precipitation to reference evapotranspiration below 0.5; at least one day with 50 mm of rain or more; and at least one frost day in the middle or final stage. Their association with shortfall was summarised by risk ratios.'));
add(P('The planting window analysis shifted the season by 30 or 15 days earlier or later, or not at all, with season length fixed. For maize and wheat it chose the shift with the lowest past weighted hazard exposure, with weights taken from hazard associations that were significant in validation, and measured realised exposure in later years. Crop ranking compared the within country order of crops by attainable yield in GAEZ v5 (FAO and IIASA, 2025) with their order by observed yield percentile, using Kendall tau. A zero order fuzzy system (Takagi and Sugeno, 1985) combined that potential with the planting time shortfall probability and, for maize and wheat, an exposure penalty; it was compared with a weighted sum, potential alone and risk alone. We also checked whether the estimated input responses of the compact KAN and of a compact LightGBM had the agronomically expected sign.'));

add(H2('2.8 Reproduction'));
add(P('The saved test predictions of the original run are treated as the results. All 40 summary values that we recomputed from them matched the saved tables. Models and components were then rebuilt on a second computer. Baselines, linear models and LightGBM probabilities matched; 4 of 36 LightGBM anomaly fits by crop and year differed for reasons we could not identify. All 20 pooled test metrics of the neural networks were within 0.00014 of the saved values, although individual MLP probabilities differed by up to 0.10. Code for the hazard, planting window, fuzzy and interval analyses was not available and was rewritten from the design records; the stored row values were matched. The interval quantile rule was identified after six definitions were compared. The KAN response calculation is a close reconstruction rather than the original code.'));

add(H1('3. Results'));
add(H2('3.1 Shortfall probability'));
add(P('The primary LightGBM model had the lowest Brier score across all series (Table 2, Figure 1). Its difference from persistence was 0.0210 in favour of LightGBM (95% interval 0.0159 to 0.0262; one sided bootstrap p < 0.001), so H1 was supported. In secondary comparisons PR AUC was higher by 0.096 (95% interval 0.060 to 0.133). Among major producers the area weighted LightGBM had a slightly lower Brier score than the primary model (0.1020 against 0.1043), but across all series it was less accurate and less well calibrated. A linear classifier with the same weather information improved less on persistence (Brier 0.1565).'));
add(Cap('Table 2. Shortfall probability, test period 2016 to 2024. First four metric columns: all series (3,198 rows). Last four: major producers (698 rows).'), t2, Note('BSS is the Brier skill score relative to B0. Lower Brier and higher BSS, PR AUC and ROC AUC are better. "Planting time" rows use weather from earlier seasons; all other weather models use the realised weather of the target season.'));
add(...figure('fig1_brier_by_model.png', 1540, 858, 'Figure 1. Brier score by model on the test period, for all series and for major producers. Lower is better. Grey: baselines without weather. Orange: planting time forecasts. Blue: models using observed season weather.'));

add(H2('3.2 Yield anomaly'));
add(P('Results for the size of the anomaly were weaker (Table 3). Among major producers the primary LightGBM had an RMSE of 0.1546 against 0.1631 for persistence. The difference of 0.0085 had a 95% interval from 0.0203 lower to 0.0015 higher and a one sided p of 0.053, so H2 was not supported. The result sits close to the decision boundary: in the rebuild p was 0.041, and repeating the bootstrap on the saved predictions with 20 seeds gave p from 0.043 to 0.056. We keep the original verdict. Resampling years instead of series gave an interval from 0.0212 lower to 0.0052 higher.'));
add(P('When errors were weighted by harvested area, the primary LightGBM had a numerically higher mean absolute error than persistence, 0.068 against 0.065 across all series and 0.065 against 0.060 among major producers. Neither difference was distinguishable from zero.'));
add(P('Across all series, persistence had the lowest RMSE of all models compared (0.2169; primary LightGBM 0.2190, difference not distinguishable from zero). The planting time LightGBM was numerically worse than persistence even among major producers (0.1682 against 0.1631). The area weighted LightGBM was the most accurate model for major producers (RMSE 0.1491; secondary comparison with persistence 0.0140 lower, 95% interval 0.0040 to 0.0259).'));
add(Cap('Table 3. Yield anomaly, test period 2016 to 2024. First three metric columns: all series. Last three: major producers.'), t3, Note('RMSE and MAE are in units of anomaly (fraction of trend yield).'));

add(H2('3.3 How much required observed weather (post hoc)'));
add(P('The planting time LightGBM had a Brier score of 0.1491, which was 0.0121 lower than persistence (95% interval 0.0080 to 0.0163 lower in the saved secondary comparison). Combining the two weather free baselines gave 0.1536. The total gain of 0.0210 for the observed weather model over persistence can therefore be read in three parts: about 0.0077 was reached by combining baselines, a further 0.0044 by the planting time model, and 0.0088, about 42%, only when the realised weather was supplied. The parts are rounded, depend on the order of comparison and are descriptive.'));
add(P('The pooled values hide differences between crops (Table 4, Figure 2). Observed weather added to the planting time forecast for maize, soybean and wheat, although for wheat the interval only just excluded zero. For rice it added nothing, and neither weather model was better than the combined baselines. For wheat the planting time model was not distinguishable from the combined baselines. By year, the observed weather model beat persistence in all nine test years, but in 2020 it was slightly less accurate than the planting time version (0.1373 against 0.1325; Figure 3).'));
add(Cap('Table 4. Brier score differences by subset, with 95% series bootstrap intervals. Negative values favour the first named forecast. Post hoc.'), t4, Note('"Combined baselines" is a logistic combination of B0 and B1 fitted on validation years. Intervals come from a new bootstrap run and can differ from the saved ones in the last digit. They are not corrected for multiple comparisons.'));
add(...figure('fig2_gain_by_crop.png', 1540, 638, 'Figure 2. Brier score differences by crop with 95% intervals: planting time forecast against persistence, and observed weather against planting time forecast. Post hoc.'));
add(...figure('fig3_brier_by_year.png', 1540, 660, 'Figure 3. Brier score by test year for persistence, the planting time forecast and the observed weather model.'));

add(H2('3.4 Calibration and prediction intervals'));
add(P('With ten equal width bins, expected calibration error was 0.020 for the observed weather LightGBM, 0.029 for the planting time version, 0.037 for persistence and 0.073 for the area weighted LightGBM (Figure 4). The mean predicted probability of the first three (0.228, 0.217 and 0.219) was below the observed shortfall rate of 0.240.'));
add(P('Planting time anomaly intervals at nominal 80% and 90% covered 81.6% and 90.9% of test outcomes, with median widths of 0.33 and 0.47 in anomaly units. Coverage by year ranged from 78.9% to 85.6% and from 88.1% to 93.9%. Among major producers the intervals covered more than nominal (88.1% and 95.7%). Unscaled intervals had similar coverage but were wider (median 0.42 and 0.64). These widths are large relative to the 10% shortfall threshold. Interval scores, which penalise both width and misses, are in Table A11.'));
add(...figure('fig4_reliability.png', 1540, 594, 'Figure 4. Reliability of shortfall probabilities on the test period, in ten equal width bins. Bins with fewer than 20 rows are not shown.'));

add(H2('3.5 Sensitivity analyses'));
add(P('The H1 difference kept its sign and its interval excluded zero in every sensitivity analysis (Table 5). For H2 the point estimate always favoured LightGBM, but the interval included zero in most variants. It excluded zero with an ordinary least squares trend and when models were refitted on official rows only. These variants do not change the verdict on the primary analysis. They indicate that any anomaly advantage among major producers is small and sensitive to analytic choices.'));
add(Cap('Table 5. Sensitivity of the primary comparisons (LightGBM minus persistence), from the rebuild.'), t5, Note('H1: Brier score, all series. H2: anomaly RMSE, major producers. Negative values favour LightGBM. The threshold analyses were run for shortfall only.'));

add(H2('3.6 Compact networks and KAN'));
add(P('Reducing the inputs improved the Brier score of the networks but not of LightGBM. Brier scores for compact LightGBM, MLP and KAN were 0.1489, 0.1540 and 0.1611, against 0.1403, 0.1579 and 0.1715 with full inputs. The compact KAN was less accurate than the primary LightGBM (difference 0.0208, 95% interval 0.0152 to 0.0265) and the compact MLP (0.0071, 0.0037 to 0.0103), improved on the full KAN (0.0104, 0.0049 to 0.0161) and was not distinguishable from persistence. Its planting time version was also not distinguishable from persistence (Brier 0.0010 lower, 95% interval from 0.0027 lower to 0.0008 higher).'));
add(P('Several saved secondary comparisons went against the model being tested. Across all series, for example, the compact KAN at planting time had higher anomaly errors than persistence. All saved comparisons are listed in Table A16.'));
add(P('Across all 48 inputs with an expected direction, response signs agreed with expectation in 75.0% of cases for the compact KAN and 72.9% for a compact LightGBM. After removing the four water balance inputs by stage and season, a choice made after seeing the results, agreement was 93.8% and 81.3% over 32 inputs. We do not treat the second comparison as evidence of better interpretability.'));

add(H2('3.7 Hazards, planting window and crop ranking'));
add(P('Associations between hazards and shortfall did not replicate consistently (Table 6). In validation, maize heat (risk ratio 1.74, 95% interval 1.09 to 3.73), wheat drought (1.44, 1.01 to 2.00) and wheat extreme rain (1.85, 1.06 to 2.48) had intervals above one. None of these three did in the test period. Drought was associated with shortfall in test maize (1.68, 1.19 to 2.34) and in all crops pooled (1.43, 1.13 to 1.80), but these intervals had included or nearly included one in validation.'));
add(P('The chosen planting shifts lowered the mean realised exposure index from the calendar value by 0.030 in validation (95% interval 0.020 to 0.040) and 0.031 in test (0.021 to 0.043). This shows that past hazard timing carried some information about later hazard timing. It does not show a yield or shortfall benefit, and the weights rest on associations that were not confirmed. Maize drought lay on the significance boundary in validation; adding it after the fact gave a test change of 0.035.'));
add(P('Agreement between GAEZ attainable yield rankings and observed crop rankings within countries was positive but modest, with mean Kendall tau of 0.191 in validation (116 countries) and 0.287 in test (112 countries). In test, choosing the crop ranked first by the fuzzy layer gave a shortfall rate of 0.173, against 0.240 for potential alone (difference 0.067, 95% interval 0.032 to 0.106) and 0.258 for a randomly chosen crop. It met the rule set for it against potential alone. It was no better than the weighted sum (0.169) or risk alone (0.168), so the gain comes from including risk, not from fuzzy logic. Its mean Kendall tau against observed crop rankings (0.208) was not distinguishable from that of potential alone (0.188), the weighted sum (0.213) or risk alone (0.196). These four values rank crops in each country and year before averaging over 116 countries, so they differ from the 0.287 above, which ranks crops on mean yields over the whole test period in 112 countries.'));
add(P('Hazard probabilities taken from the earlier seasons of each series had Brier skill from 0.278 (extreme rain) to 0.751 (frost) in the test period, measured against one constant frequency for each crop (Table A12). Much of that skill reflects which places are prone to a hazard, not an ability to tell one year from another at the same place.'));
add(Cap('Table 6. Secondary components.'), t6, Note('None of these components is part of the primary hypotheses.'));

add(H1('4. Discussion'));
add(P('Weather inputs improved the ranking and probability of national shortfalls over persistence, and the improvement was stable across test years and sensitivity analyses. The practical meaning is narrower than the headline suggests. A large part of the gain depends on weather that is only known after the season, part of the rest can be obtained from yield history alone, and no model clearly improved the predicted size of the anomaly across all series.'));
add(P('For planning at sowing time, the relevant comparison is the planting time forecast against simple baselines. It remained better than persistence overall and for maize, rice and soybean, but its margin over a combination of the two baselines was small, and absent for rice and uncertain for wheat. Rice also gained nothing from observed weather. Irrigation, multiple seasons and national aggregation are possible reasons, but we did not test them.'));
add(P('The weaker anomaly results are consistent with the nature of national data. Trend estimation error, changes in management and policy, pests, disease and conflict all affect national yields and are not represented. A shortfall probability may still be informative when a point estimate of the anomaly is not.'));
add(P('For shortfall probability, gradient boosting did best among the model families on these tabular inputs. We found no accuracy case for KAN here. Similarly, the planting window and fuzzy layers should be read as exploratory demonstrations rather than decision tools.'));
add(P('We suggest that studies of yield prediction report which weather was available at prediction time, include a persistence baseline and a combination of weather free baselines, and show results by crop as well as pooled.'));

add(H1('5. Limitations'));
add(P('First, the observed weather model uses the realised weather of the whole season and is a hindcast, not a forecast. Second, both the previous year anomaly and the trend rely on the previous year FAOSTAT yield, which may not be published by planting time; real time skill could be lower. Third, crop area weights, irrigation share and calendars are fixed in time. Fourth, national averages hide subnational losses, and FAOSTAT quality varies between countries. Fifth, the results concern one test period of nine years and series within a year are not independent; year resampling is reported only for selected comparisons. Sixth, the split of the gain, with its combined baseline and its crop and year breakdowns, and several sensitivity checks of components were chosen after the test results were seen. Seventh, design records were reconstructed and parts of the secondary analyses were rewritten without the original code. Finally, the data contain no farm level fertilizer, pesticide or irrigation application records, so nothing here supports recommendations about input amounts.'));

add(H1('6. Conclusions'));
add(P('A LightGBM model with realised season weather identified national yield shortfalls better than persistence in a test period scored once. It did not meet the prespecified standard for improving anomaly error among major producers. A planting time version kept part of the shortfall skill. How much observed weather added differed by crop, from a clear gain in maize and soybean to none in rice.'));

add(H1('Declarations'));
add(P('*Funding:* [to be completed by the authors]'));
add(P('*Competing interests:* [to be completed by the authors]'));
add(P('*Author contributions:* S.K.M Shadekul Islam: conceptualization, methodology, software, formal analysis, investigation, data curation, visualization, writing (original draft), writing (review and editing). Sarbajit Paul Bappy: conceptualization, methodology, software, formal analysis, investigation, data curation, writing (original draft), writing (review and editing). Md. Moinul Islam: software, validation, formal analysis, resources, visualization, writing (review and editing). Fizar Ahmed: writing (review and editing), supervision. Fernaz Narin Nur: conceptualization, validation, resources, writing (review and editing), project administration, supervision. Abdus Sattar: conceptualization, resources, writing (review and editing), supervision.'));
add(P('*Data availability:* All input data are public and are listed in the references. [Repository and identifier for derived data and predictions to be completed.]'));
add(P('*Code availability:* [Repository to be completed.]'));
add(P('*Use of AI tools:* An AI system (Claude, Anthropic) rebuilt analyses, checked results against saved outputs, searched for references and drafted text. [The authors must describe how they verified this work, take responsibility for it and adapt this statement to the rules of the chosen journal.]'));

add(H1('References'));
const refs = [
  'Allen, R.G., Pereira, L.S., Raes, D., Smith, M. (1998). Crop evapotranspiration: guidelines for computing crop water requirements. FAO Irrigation and Drainage Paper 56. FAO, Rome.',
  'Anderson, W., Shukla, S., Verdin, J., Hoell, A., Justice, C., Barker, B., et al. (2024). Preseason maize and wheat yield forecasts for early warning of crop failure. *Nature Communications* 15, 7262. https://doi.org/10.1038/s41467-024-51555-8',
  'Barber, R.F., Candès, E.J., Ramdas, A., Tibshirani, R.J. (2023). Conformal prediction beyond exchangeability. *Annals of Statistics* 51(2), 816 to 845. https://doi.org/10.1214/23-AOS2276',
  'Brier, G.W. (1950). Verification of forecasts expressed in terms of probability. *Monthly Weather Review* 78, 1 to 3.',
  'FAO (2025). FAOSTAT: Crops and livestock products. Bulk file dated 23 December 2025. Food and Agriculture Organization of the United Nations. Accessed October 2026.',
  'FAO and IIASA (2025). Global Agro-Ecological Zoning (GAEZ), version 5, layers RES05-YLX and RES05-SXX.',
  'Gelaro, R., McCarty, W., Suárez, M.J., Todling, R., Molod, A., Takacs, L., et al. (2017). The Modern-Era Retrospective Analysis for Research and Applications, Version 2 (MERRA-2). *Journal of Climate* 30(13), 5419 to 5454. https://doi.org/10.1175/JCLI-D-16-0758.1',
  'GGCMI (2020). GGCMI Phase 2 masks [dataset]. Zenodo. https://doi.org/10.5281/zenodo.3773827',
  'GGCMI (2021). GGCMI Phase 3 crop calendar, version 1.01 [dataset]. Zenodo. https://doi.org/10.5281/zenodo.5062513',
  'Hargreaves, G.H., Samani, Z.A. (1985). Reference crop evapotranspiration from temperature. *Applied Engineering in Agriculture* 1(2), 96 to 99. https://doi.org/10.13031/2013.26773',
  'Holm, S. (1979). A simple sequentially rejective multiple test procedure. *Scandinavian Journal of Statistics* 6, 65 to 70.',
  'Huber, P.J. (1964). Robust estimation of a location parameter. *Annals of Mathematical Statistics* 35, 73 to 101.',
  'IFPRI (2025). Global spatially-disaggregated crop production statistics data for 2020, version 2.0 (SPAM 2020; release 2 files used). Harvard Dataverse. https://doi.org/10.7910/DVN/SWPENT',
  'Iizumi, T., Sakuma, H., Yokozawa, M., Luo, J.J., Challinor, A.J., Brown, M.E., Sakurai, G., Yamagata, T. (2013). Prediction of seasonal climate-induced variations in global food production. *Nature Climate Change* 3, 904 to 908. https://doi.org/10.1038/nclimate1945',
  'Jagadish, S.V.K., Craufurd, P.Q., Wheeler, T.R. (2007). High temperature stress and spikelet fertility in rice (*Oryza sativa* L.). *Journal of Experimental Botany* 58(7), 1627 to 1635. https://doi.org/10.1093/jxb/erm003',
  'Jägermeyr, J., Müller, C., Ruane, A.C., Elliott, J., Balkovic, J., Castillo, O., et al. (2021). Climate impacts on global agriculture emerge earlier in new generation of climate and crop models. *Nature Food* 2, 873 to 885. https://doi.org/10.1038/s43016-021-00400-y',
  'Ke, G., Meng, Q., Finley, T., Wang, T., Chen, W., Ma, W., Ye, Q., Liu, T.Y. (2017). LightGBM: a highly efficient gradient boosting decision tree. *Advances in Neural Information Processing Systems* 30, 3146 to 3154.',
  'Khaki, S., Wang, L. (2019). Crop yield prediction using deep neural networks. *Frontiers in Plant Science* 10, 621. https://doi.org/10.3389/fpls.2019.00621',
  'Laborte, A.G., Gutierrez, M.A., Balanza, J.G., Saito, K., Zwart, S.J., Boschetti, M., et al. (2017). RiceAtlas, a spatial database of global rice calendars and production. *Scientific Data* 4, 170074. https://doi.org/10.1038/sdata.2017.74 (dataset: https://doi.org/10.7910/DVN/JE6R2R)',
  'Lesk, C., Rowhani, P., Ramankutty, N. (2016). Influence of extreme weather disasters on global crop production. *Nature* 529, 84 to 87. https://doi.org/10.1038/nature16467',
  'Liu, Z., Wang, Y., Vaidya, S., Ruehle, F., Halverson, J., Soljačić, M., Hou, T.Y., Tegmark, M. (2025). KAN: Kolmogorov-Arnold Networks. *International Conference on Learning Representations*. arXiv:2404.19756.',
  'Lobell, D.B., Sibley, A., Ortiz-Monasterio, J.I. (2012). Extreme heat effects on wheat senescence in India. *Nature Climate Change* 2(3), 186 to 189. https://doi.org/10.1038/nclimate1356',
  'NASA POWER (2026). Prediction Of Worldwide Energy Resources, daily data based on MERRA-2. NASA Langley Research Center POWER Project, funded through the NASA Earth Science Division. Accessed October 2026.',
  'Natural Earth (2026). Admin 0 countries, 1:10m. Accessed October 2026.',
  'Paszke, A., Gross, S., Massa, F., Lerer, A., Bradbury, J., Chanan, G., et al. (2019). PyTorch: an imperative style, high-performance deep learning library. *Advances in Neural Information Processing Systems* 32.',
  'Paudel, D., Boogaard, H., de Wit, A., Janssen, S., Osinga, S., Pylianidis, C., Athanasiadis, I.N. (2021). Machine learning for large-scale crop yield forecasting. *Agricultural Systems* 187, 103016. https://doi.org/10.1016/j.agsy.2020.103016',
  'Paudel, D., Boogaard, H., de Wit, A., van der Velde, M., Claverie, M., Nisini, L., et al. (2022). Machine learning for regional crop yield forecasting in Europe. *Field Crops Research* 276, 108377. https://doi.org/10.1016/j.fcr.2021.108377',
  'Pedregosa, F., Varoquaux, G., Gramfort, A., Michel, V., Thirion, B., Grisel, O., et al. (2011). Scikit-learn: machine learning in Python. *Journal of Machine Learning Research* 12, 2825 to 2830.',
  'Portmann, F.T., Siebert, S., Döll, P. (2010). MIRCA2000: global monthly irrigated and rainfed crop areas around the year 2000: a new high-resolution data set for agricultural and hydrological modeling. *Global Biogeochemical Cycles* 24, GB1011. https://doi.org/10.1029/2008GB003435',
  'Ray, D.K., Gerber, J.S., MacDonald, G.K., West, P.C. (2015). Climate variation explains a third of global crop yield variability. *Nature Communications* 6, 5989. https://doi.org/10.1038/ncomms6989',
  'Saito, T., Rehmsmeier, M. (2015). The precision-recall plot is more informative than the ROC plot when evaluating binary classifiers on imbalanced datasets. *PLoS ONE* 10(3), e0118432. https://doi.org/10.1371/journal.pone.0118432',
  'Schillerberg, T., Tian, D. (2023). Changes in crop failures and their predictions with agroclimatic conditions: analysis based on earth observations and machine learning over global croplands. *Agricultural and Forest Meteorology* 340, 109620. https://doi.org/10.1016/j.agrformet.2023.109620',
  'Schlenker, W., Roberts, M.J. (2009). Nonlinear temperature effects indicate severe damages to U.S. crop yields under climate change. *Proceedings of the National Academy of Sciences* 106(37), 15594 to 15598. https://doi.org/10.1073/pnas.0906865106',
  'Takagi, T., Sugeno, M. (1985). Fuzzy identification of systems and its applications to modeling and control. *IEEE Transactions on Systems, Man, and Cybernetics* SMC-15(1), 116 to 132.',
  'Vogel, E., Donat, M.G., Alexander, L.V., Meinshausen, M., Ray, D.K., Karoly, D., Meinshausen, N., Frieler, K. (2019). The effects of climate extremes on global agricultural yields. *Environmental Research Letters* 14, 054010. https://doi.org/10.1088/1748-9326/ab154b'
];
refs.forEach(r => add(new Paragraph({ children: runs(r, { size: 19 }), spacing: { after: 80 }, indent: { left: 440, hanging: 440 } })));

// ---------- appendix: items listed for reporting before the test set was opened ----------
const byc = csv('results/a_by_crop.csv');
const sec = csv(ORIG + '/outputs/tables/test_secondary_bootstrap.csv');
const ivs = csv('results/interval_summary.csv'), hps = csv('results/hazard_prob_skill.csv'), fzs = csv('results/fuzzy_summary.csv'), gbt = csv(RB + '/results/component_B_tau.csv');
const rrT = csv(ORIG + '/outputs/tables/test_hazard_rr.csv'), rrV = csv(ORIG + '/outputs/tables/step7_hazard_shortfall_rr_val.csv');
const CR = ['pooled', 'maize', 'rice', 'soybean', 'wheat'];
const cell = (scope, crop, model, col) => byc.find(r => r.scope === scope && r.crop === crop && r.model === model)[col];
const A = [];
const addA = (...x) => A.push(...x);
const anomName = n => n === 'b0' ? 'B0 trend only (anomaly 0)' : n === 'logit_wxlag' ? 'Ridge (weather and lag)' : NM[n];
function cropTable(num, title, col, k, anom, note) {
  const head = ['Model', 'All', 'Maize', 'Rice', 'Soybean', 'Wheat', 'All', 'Maize', 'Rice', 'Soybean', 'Wheat'];
  const rows = order.map(n => [anom ? anomName(n) : NM[n], ...['all', 'major'].flatMap(s => CR.map(c => f(cell(s, c, n, col), k)))]);
  addA(Cap(`Table A${num}. ${title} First five columns: all series. Last five: major producers.`), table(head, rows, [1836, 719, 719, 719, 719, 719, 719, 719, 719, 719, 719], 14), Note(note));
}
const nrow = s => CR.map(c => `${c === 'pooled' ? 'all crops' : c} ${int(cell(s, c, 'b0', 'n'))} (${cell(s, c, 'b0', 'events')})`).join(', ');
const rowsNote = `Rows (shortfalls). All series: ${nrow('all')}. Major producers: ${nrow('major')}.`;
cropTable(1, 'Brier score by crop.', 'Brier', 3, false, rowsNote);
cropTable(2, 'Brier skill score by crop, relative to B0 in the same subset.', 'BSS', 3, false, 'Higher is better. Negative values are worse than B0.');
cropTable(3, 'Area under the precision recall curve by crop.', 'PR_AUC', 3, false, 'Higher is better. The value expected without skill is the shortfall rate of the subset.');
cropTable(4, 'Area under the receiver operating characteristic curve by crop.', 'ROC_AUC', 3, false, 'Higher is better.');
cropTable(5, 'Anomaly RMSE by crop.', 'RMSE', 3, true, 'Lower is better.');
cropTable(6, 'Anomaly mean absolute error by crop.', 'MAE', 3, true, 'Lower is better.');
cropTable(7, 'Anomaly R squared by crop.', 'R2', 3, true, 'Higher is better. Negative values are worse than predicting the mean of the subset.');
cropTable(8, 'Harvested area weighted mean absolute error of the anomaly by crop.', 'wMAE', 3, true, 'Lower is better. Weights are the harvested area of each row, so a few large producers dominate.');
cropTable(9, 'Expected calibration error of shortfall probabilities by crop.', 'ECE', 3, false, 'Ten equal width bins. Lower is better. Values for small subsets are noisy.');

const sn = { lgb_u: 'LightGBM (primary)', plant_lgb: 'LightGBM, planting time', plant_kanc: 'KAN compact, planting time' };
const pv = [];
for (const s of ['ALL', 'MAJOR']) for (const mod of ['plant_lgb', 'plant_kanc']) for (const [met, lab] of [['Brier', 'Brier'], ['PR_AUC', 'PR AUC'], ['RMSE', 'RMSE']]) {
  const r = sec.find(x => x.subset === s && x.A === mod && x.B === 'b1' && x.metric === met);
  if (r) pv.push([s === 'ALL' ? 'All series' : 'Major producers', sn[mod], lab, sg(r.diff), ci(r.ci_low, r.ci_high)]);
}
addA(Cap('Table A10. Planting time forecasts minus persistence, pooled, with saved 95% series bootstrap intervals.'), table(['Subset', 'Forecast', 'Metric', 'Difference', '95% interval'], pv, [1700, 2600, 1000, 1500, 2226]), Note('Negative differences favour the planting time forecast for Brier and RMSE. Positive differences favour it for PR AUC. Results for each crop are in Tables A1, A3 and A5.'));

const GN = { all: 'All series', major: 'Major producers', maize: 'Maize', rice: 'Rice', soybean: 'Soybean', wheat: 'Wheat' };
const iv = [];
for (const g of Object.keys(GN)) for (const L of ['0.8', '0.9']) {
  const q = k => ivs.find(r => r.split === 'test' && r.rule === 'linear' && r.kind === k && +r.level === +L && r.group === g);
  const a = q('nrm'), b = q('abs');
  iv.push([GN[g], `${Math.round(100 * L)}%`, int(a.n), f(100 * a.coverage, 1), f(a.median_width), f(a.interval_score), f(100 * b.coverage, 1), f(b.median_width), f(b.interval_score)]);
}
addA(Cap('Table A11. Planting time anomaly intervals on the test period: coverage (%), median width and mean interval score.'), table(['Subset', 'Level', 'Rows', 'Scaled coverage', 'Scaled width', 'Scaled score', 'Unscaled coverage', 'Unscaled width', 'Unscaled score'], iv, [1626, 700, 700, 1000, 1000, 1000, 1000, 1000, 1000], 16), Note('The interval score is the width plus 2 divided by the miss rate allowed (0.2 or 0.1), multiplied by the distance of any observation outside the interval. Lower is better. From the rewritten interval code, whose scaled interval bounds matched the saved test intervals row by row. The unscaled test intervals and all interval scores have no saved counterpart.'));

const HZ = { drought_season: 'Drought season', extreme_rain: 'Extreme rain', frost_mid_late: 'Frost, middle or late stage', heat_flowering: 'Heat, middle stage' };
const sk = [];
for (const h of Object.keys(HZ)) for (const s of ['val', 'test']) { const r = hps.find(x => x.split === s && x.hazard === h); sk.push([HZ[h], s === 'val' ? 'Validation' : 'Test', int(r.n), f(r.base_rate), f(r.brier_series_history, 4), f(r.brier_crop_constant, 4), f(r.skill)]); }
addA(Cap('Table A12. Skill of planting time hazard probabilities.'), table(['Hazard', 'Period', 'Rows', 'Hazard frequency', 'Brier, series history', 'Brier, crop constant', 'Skill'], sk, [2326, 1100, 800, 1200, 1250, 1250, 1100], 16), Note('The probability is the share of earlier seasons of the same series with the hazard. The comparator is one frequency for each crop from all earlier years. Computed with the rewritten hazard code, whose validation probabilities matched the saved ones row by row. The test values have no saved counterpart.'));

const RC = { maize: 'Maize', rice: 'Rice', soybean: 'Soybean', wheat: 'Wheat', ALL: 'All crops' };
const rrow = [];
for (const c of Object.keys(RC)) for (const h of Object.keys(HZ)) {
  const v = rrV.find(r => r.crop === c && r.hazard === h), t = rrT.find(r => r.crop === c && r.hazard === h);
  const show = (r, lo, hi) => !r || r.risk_ratio === '' ? 'not estimated' : `${f(r.risk_ratio, 2)} [${f(r[lo], 2)}, ${f(r[hi], 2)}]${+r.n_hazard < 30 ? ' (few cases)' : ''}`;
  rrow.push([RC[c], HZ[h], v ? int(v.n_hazard) : '0', show(v, 'rr_ci_low', 'rr_ci_high'), t ? int(t.n_hazard) : '0', show(t, 'ci_low', 'ci_high')]);
}
addA(Cap('Table A13. Risk ratio of shortfall in seasons with a hazard against seasons without it, with 95% intervals.'), table(['Crop', 'Hazard', 'Validation cases', 'Validation risk ratio', 'Test cases', 'Test risk ratio'], rrow, [1100, 2426, 1000, 1800, 900, 1800], 16), Note('"Few cases" marks ratios based on fewer than 30 hazard seasons, which are not reliable. Values come from the original saved tables.'));

const MS = { 'RES05-YLX': 'Attainable yield', 'RES05-SXX': 'Suitability' }, PER = { HP8100: '1981 to 2000', HP0120: '2001 to 2020' };
addA(Cap('Table A14. Agreement between GAEZ crop rankings and observed rankings within countries (mean Kendall tau, 95% interval over countries).'), table(['GAEZ layer', 'GAEZ climate period', 'Observed years', 'Countries', 'Mean tau', '95% interval'],
  gbt.map(r => [MS[r.mapset], PER[r.gaez_period], r.observed, int(r.countries), f(r.mean_tau), `[${f(r.ci_low)}, ${f(r.ci_high)}]`]), [1900, 1700, 1500, 1000, 1000, 1926], 16), Note('The main analysis used attainable yield for 1981 to 2000. The others are secondary. From the rebuild.'));

const RU = { fuzzy: 'Fuzzy layer', wsum: 'Weighted sum', potential: 'Potential only', risk: 'Risk only', 'random crop': 'Random crop', 'fuzzy minus potential': 'Fuzzy minus potential only', 'fuzzy minus wsum': 'Fuzzy minus weighted sum', 'fuzzy minus risk': 'Fuzzy minus risk only' };
const dl = Object.keys(RU).map(k => [RU[k], ...['val', 'test'].flatMap(s => ['top1 shortfall rate', 'mean Kendall tau'].map(m => { const r = fzs.find(x => x.split === s && x.measure === m && x.score === k); return !r ? 'none' : k.includes('minus') ? `${sg(r.value, 3)} ${ci(r.ci_low, r.ci_high, 3)}` : f(r.value); }))]);
addA(Cap('Table A15. Crop choice rules: shortfall rate of the top ranked crop and mean Kendall tau, with paired differences and 95% intervals over countries.'), table(['Rule', 'Validation top crop shortfall', 'Validation tau', 'Test top crop shortfall', 'Test tau'], dl, [2226, 1700, 1700, 1700, 1700], 15), Note(`Lower shortfall and higher tau are better. ${fzs[0].countries} countries. A random choice has no ranking, so no tau. Tau here ranks crops in each country and year, unlike Table A14, which uses period means.`));

const MN = { b1: 'B1', lgb_u: 'LightGBM', lgb_w: 'LightGBM weighted', ridge_wxlag: 'Ridge', logit_wxlag: 'Linear classifier', kanc: 'KAN compact', kan: 'KAN', mlpc: 'MLP compact', lgbc: 'LightGBM compact', plant_lgb: 'LightGBM planting', plant_kanc: 'KAN compact planting' };
const MT = { RMSE: 'RMSE', MAE: 'MAE', wMAE: 'Area weighted MAE', Brier: 'Brier', PR_AUC: 'PR AUC' };
const all16 = sec.map(r => { if (!MN[r.A] || !MN[r.B] || !MT[r.metric]) throw new Error('unnamed ' + r.A + ' ' + r.B + ' ' + r.metric);
  return [r.subset === 'ALL' ? 'All' : 'Major', `${MN[r.A]} minus ${MN[r.B]}`, MT[r.metric], sg(r.diff), ci(r.ci_low, r.ci_high), r.sig_5pct !== 'True' ? 'Not distinguishable' : r.A_better === 'True' ? 'First better' : 'Second better']; });
addA(Cap('Table A16. All saved secondary comparisons on the test period, with 95% series bootstrap intervals.'), table(['Subset', 'Comparison', 'Metric', 'Difference', '95% interval', 'Reading'], all16, [700, 2726, 1400, 900, 1800, 1500], 14, true), Note('Taken directly from the original saved table. No multiplicity correction. B1 is persistence.'));

add(new Paragraph({ children: [new d.PageBreak()] }));
add(H1('Appendix A. Results listed for reporting before the test set was opened'));
add(P('The tables below complete that list. Tables A1 to A9 were recomputed from the saved test predictions, and 160 pooled values among them were checked against the original saved tables. According to the design records, results by crop were part of the list, so showing the metrics of each frozen model by crop is not a choice made after seeing the results, but no multiplicity correction is applied and small differences within one crop should not be read as findings. Some columns for major producers are very thin: rice has only ' + cell('major', 'rice', 'b0', 'events') + ' shortfalls and soybean only ' + cell('major', 'soybean', 'b0', 'n') + ' rows, so those columns cannot support a comparison between models.'));
add(...A);

const hs = (size, before, after, extra = {}) => ({ run: { font: 'Times New Roman', size, bold: true, color: '000000' }, paragraph: { spacing: { before, after }, keepNext: true, ...extra } });
const doc = new Document({
  styles: { default: { document: { run: { font: 'Times New Roman', size: 22 } }, title: hs(32, 0, 200), heading1: hs(26, 240, 120, { outlineLevel: 0 }), heading2: hs(23, 160, 80, { outlineLevel: 1 }) } },
  sections: [{ properties: { page: { size: { width: 11906, height: 16838 }, margin: { top: 1440, bottom: 1440, left: 1440, right: 1440 } } },
    footers: { default: new Footer({ children: [new Paragraph({ alignment: AlignmentType.CENTER, children: [new TextRun({ children: [PageNumber.CURRENT], size: 18 })] })] }) },
    children: body }]
});
fs.mkdirSync('manuscript', { recursive: true });
Packer.toBuffer(doc).then(b => { fs.writeFileSync('manuscript/AgroWindow manuscript draft.docx', b); console.log('written', b.length); });
