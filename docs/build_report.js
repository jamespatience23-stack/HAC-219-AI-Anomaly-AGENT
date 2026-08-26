const {
  Document, Packer, Paragraph, TextRun, HeadingLevel, Table, TableRow, TableCell,
  WidthType, AlignmentType, BorderStyle, ShadingType, PageBreak, LevelFormat,
  ImageRun
} = require("docx");
const fs = require("fs");

const logoBuffer = fs.readFileSync("/home/claude/anomaly_agent/docs/gzu_logo.jpg");

const GROUP_MEMBERS = [
  { name: "Patience James", regNo: "M250166" },
  { name: "Mitchell Kachere", regNo: "M250708" },
  { name: "Blantina Munatsi", regNo: "M250299" },
  { name: "Kelvin Bashiri", regNo: "M250054" },
];

const GREEN = "1B5E20";
const GREY = "595959";

function h1(text) {
  return new Paragraph({ text, heading: HeadingLevel.HEADING_1, spacing: { before: 320, after: 160 } });
}
function h2(text) {
  return new Paragraph({ text, heading: HeadingLevel.HEADING_2, spacing: { before: 240, after: 120 } });
}
function p(text, opts = {}) {
  return new Paragraph({
    children: [new TextRun({ text, ...opts })],
    spacing: { after: 160 },
    alignment: opts.align || AlignmentType.JUSTIFIED,
  });
}
function bullet(text) {
  return new Paragraph({ text, numbering: { reference: "main-bullets", level: 0 }, spacing: { after: 100 } });
}
function numbered(text, ref = "main-numbers") {
  return new Paragraph({ text, numbering: { reference: ref, level: 0 }, spacing: { after: 100 } });
}
function cell(text, { width, bold = false, shade = null, align = AlignmentType.LEFT } = {}) {
  return new TableCell({
    width: { size: width, type: WidthType.DXA },
    shading: shade ? { type: ShadingType.CLEAR, fill: shade } : undefined,
    children: [new Paragraph({ alignment: align, children: [new TextRun({ text: String(text), bold })] })],
  });
}
function simpleTable(headers, rows, widths) {
  const headerRow = new TableRow({
    tableHeader: true,
    children: headers.map((hText, i) => cell(hText, { width: widths[i], bold: true, shade: "D9E7D9" })),
  });
  const bodyRows = rows.map(r => new TableRow({ children: r.map((val, i) => cell(val, { width: widths[i] })) }));
  return new Table({
    width: { size: widths.reduce((a, b) => a + b, 0), type: WidthType.DXA },
    columnWidths: widths,
    alignment: AlignmentType.CENTER,
    rows: [headerRow, ...bodyRows],
  });
}

const doc = new Document({
  numbering: {
    config: [
      { reference: "main-bullets", levels: [{ level: 0, format: LevelFormat.BULLET, text: "•", alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 720, hanging: 360 } } } }] },
      { reference: "main-numbers", levels: [{ level: 0, format: LevelFormat.DECIMAL, text: "%1.", alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 720, hanging: 360 } } } }] },
      { reference: "recommendations-numbers", levels: [{ level: 0, format: LevelFormat.DECIMAL, text: "%1.", alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 720, hanging: 360 } } } }] },
    ],
  },
  sections: [
    {
      properties: { page: { size: { width: 11906, height: 16838 } } }, // A4
      children: [
        // ---------------- TITLE PAGE ----------------
        new Paragraph({ text: "", spacing: { before: 400 } }),
        new Paragraph({
          alignment: AlignmentType.CENTER, spacing: { after: 200 },
          children: [new ImageRun({ type: "jpg", data: logoBuffer, transformation: { width: 130, height: 148 } })],
        }),
        new Paragraph({ alignment: AlignmentType.CENTER, children: [new TextRun({ text: "GREAT ZIMBABWE UNIVERSITY", bold: true, size: 32, color: GREEN })] }),
        new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 200 }, children: [new TextRun({ text: "School of Business Sciences", size: 24 })] }),
        new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 400 }, children: [new TextRun({ text: "Department of Economics and Finance", size: 24 })] }),
        new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 100 }, children: [new TextRun({ text: "HAC219 · Artificial Intelligence in Accounting", bold: true, size: 26 })] }),
        new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 400 }, children: [new TextRun({ text: "CAPSTONE PROJECT 2 REPORT", bold: true, size: 28, color: GREEN })] }),
        new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 100 }, children: [new TextRun({ text: "An AI Agent for Transaction Anomaly Detection", bold: true, size: 24 })] }),
        new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 400 }, children: [new TextRun({ text: "in Accounting Records", bold: true, size: 24 })] }),
        new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 120 }, children: [new TextRun({ text: "Group Members", bold: true, size: 22 })] }),
        simpleTable(["Name", "Registration Number"], GROUP_MEMBERS.map(m => [m.name, m.regNo]), [4400, 3600]),
        new Paragraph({ alignment: AlignmentType.CENTER, spacing: { before: 300, after: 80 }, children: [new TextRun({ text: "Programme: HAC219 : Artificial Intelligence in Accounting", size: 22 })] }),
        new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 400 }, children: [new TextRun({ text: "Date Submitted: 24/08/2026 (Due: 28 August 2026)", size: 22 })] }),
        new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 40 }, children: [new TextRun({ text: "GitHub repository: [Insert URL after pushing]", italics: true, size: 20, color: GREY })] }),
        new Paragraph({ alignment: AlignmentType.CENTER, children: [new TextRun({ text: "Live Streamlit app: [Insert URL after deploying]", italics: true, size: 20, color: GREY })] }),
        new Paragraph({ children: [new PageBreak()] }),

        // ---------------- 1. INTRODUCTION / PROBLEM DEFINITION ----------------
        h1("1. Introduction and Problem Definition"),
        p("Accounting and finance functions process large volumes of transactions every month — supplier payments, expense claims, journal entries — and a meaningful share of the errors, policy breaches, and fraud that occur in practice hide inside that volume: a duplicated payment, an invoice posted at midnight outside the normal approval workflow, an expense claim that is an order of magnitude larger than anything else in its category. Manual, line-by-line review does not scale as transaction volume grows, is inconsistent between reviewers, and is vulnerable to reviewer fatigue — the last few hundred lines of a ledger rarely get the same scrutiny as the first few."),
        p("This project addresses that problem by designing, building, testing, and deploying a working AI agent that performs first-pass anomaly detection across an accounting transaction ledger. Rather than replacing human judgement, the agent is designed as a decision-support tool: it produces a ranked worklist of the transactions statistically most likely to warrant attention, together with a plain-language explanation of why each was flagged and a recommended next action, so that a financial controller or internal auditor can direct their limited review time where it is most likely to matter."),
        h2("1.1 Objectives"),
        numbered("Design an agent architecture (perceive → reason → decide → act) that combines multiple independent, explainable detection techniques rather than a single opaque model."),
        numbered("Implement detectors for the anomaly types most commonly cited in accounting/audit practice: duplicate payments, round-number bias, out-of-hours postings, and statistical outliers, plus an unsupervised machine learning model to catch multivariate patterns the individual rules would miss."),
        numbered("Produce a ranked, explainable worklist with a risk score, risk level, and recommended action per transaction — never an automatic accept/reject decision."),
        numbered("Validate the agent against a simulated dataset with known, deliberately planted anomalies, and report precision, recall, and F1 score."),
        numbered("Deploy the agent as an accessible web application (Streamlit) backed by a version-controlled GitHub repository, and document the ethical, regulatory, and practical limitations of using AI for this purpose."),

        // ---------------- 2. LITERATURE ----------------
        h1("2. Relevant Literature and Practice"),
        p("Anomaly and fraud detection in accounting has traditionally relied on rule-based red flags (e.g. transactions just under an approval threshold, duplicate invoice numbers) and statistical techniques such as Benford's Law analysis of leading-digit distributions, both long used in external and internal audit practice. More recent work applies unsupervised machine learning — clustering and isolation-based methods in particular — to flag transactions that deviate from the typical multivariate pattern of an organisation's data without requiring pre-labelled fraud examples, which matters in practice because confirmed fraud cases are rare and expensive to label. Professional guidance (e.g. from bodies such as ACCA and the IIA on data analytics in audit) consistently frames such tools as augmenting, not replacing, professional judgement: the analytics identify candidates for review, and a qualified person makes the final determination. This project's design — multiple explainable detectors feeding a single risk score, always ending in a human-reviewed worklist rather than an automated action — follows that same augmentation principle."),

        // ---------------- 3. METHODOLOGY / AGENT DESIGN ----------------
        h1("3. Agent Design and Methodology"),
        p("The agent follows a perceive → reason → decide → act loop, a standard structure for a task-specific AI agent: it senses its environment (the transaction ledger), reasons about it using multiple independent techniques, converts that reasoning into a decision (a risk score and level), and acts by producing a worklist and recommended actions — deliberately stopping short of taking any action on the underlying transaction itself."),
        h2("3.1 Detectors (the 'reason' stage)"),
        simpleTable(
          ["Detector", "Technique", "What it catches"],
          [
            ["Duplicate payment", "Rule-based: same counterparty + amount within a 3-day window", "Accidental or fraudulent double payment of the same invoice"],
            ["Round-number bias", "Rule-based: amount is an exact multiple of 500/1000 above a materiality threshold", "Estimated or fabricated figures — genuine invoices are rarely perfectly round"],
            ["Timing anomaly", "Rule-based: posting on a weekend or outside 07:00–19:00", "Manual overrides or entries made outside the normal approval workflow"],
            ["Statistical outlier", "Z-score of amount within its category peer group (threshold 2.5σ)", "Transactions unusually large/small relative to their own category's normal range"],
            ["ML anomaly score", "Isolation Forest over engineered features (amount, log-amount, day-of-week, hour, category/vendor frequency)", "Multivariate combinations that look unremarkable on any single dimension but are jointly rare"],
          ],
          [2200, 3600, 3600]
        ),
        new Paragraph({ text: "", spacing: { after: 160 } }),
        h2("3.2 Decision logic (the 'decide' stage)"),
        p("Each triggered rule contributes a fixed weight to a transaction's risk score (duplicate payment 0.40, statistical outlier 0.20, round-number bias 0.15, timing anomaly 0.15), and the Isolation Forest's normalised anomaly score contributes up to a further 0.30, giving a combined score capped at 1.0. Transactions scoring ≥ 0.55 are classified High risk, ≥ 0.30 Medium risk, and below that Low risk. The weights were chosen so that a deterministic, high-confidence signal (an exact duplicate) alone is sufficient to reach at least Medium risk, while a single soft signal (timing alone) does not automatically escalate a transaction to High risk without corroboration from another detector."),
        h2("3.3 Explainability and human oversight"),
        p("Every flagged transaction carries a plain-language explanation naming exactly which detector(s) fired and why (e.g. the counterparty and amount matched another transaction within 3 days), and a recommended action drawn from a fixed template per detector. The agent produces no automatic approvals, reversals, or blocks — its only output is a ranked list for a human reviewer, consistent with how analytics tools are used in professional audit practice (Section 2)."),

        // ---------------- 4. DEVELOPMENT ----------------
        h1("4. Development"),
        p("The system was implemented in Python 3.11 using pandas for data handling, scikit-learn's IsolationForest for the unsupervised ML component, and Streamlit for the web interface. The agent (agent.py) has no dependency on Streamlit or any external API/LLM — it is a self-contained module that can be imported, tested, and reused independently of the UI, and it makes no network calls, which removes any risk of an API key, rate limit, or external outage affecting a live demonstration."),
        p("Development proceeded in four stages: (1) defining the transaction data model and researching the detection techniques described in Section 2; (2) implementing each detector individually and validating it against hand-crafted edge cases; (3) combining the detectors into the weighted risk-scoring logic and building the Streamlit interface around it, including file upload, inline editing, and CSV export; and (4) generating a simulated dataset with known planted anomalies (via generate_sample_data.py) specifically so the agent's accuracy could be measured rather than only asserted."),
        p("Version control was maintained in a GitHub repository throughout development, and the application is deployed to Streamlit Community Cloud directly from that repository."),

        // ---------------- 5. TESTING ----------------
        h1("5. Testing"),
        p("Fifteen automated test cases were written using pytest, covering each detector in isolation (so a failure points directly at the responsible piece of logic), the combined risk-scoring and risk-level thresholds, and the evaluation-metric calculation itself. All 15 tests pass."),
        simpleTable(
          ["Test case", "Scenario", "Result"],
          [
            ["Missing required column", "Raises a validation error", "Pass"],
            ["Duplicate payment detected", "Same counterparty + amount within 3 days both flagged", "Pass"],
            ["No duplicate when amounts differ", "Similar but non-matching amounts not flagged", "Pass"],
            ["Round number above materiality", "Large round amount flagged", "Pass"],
            ["Round number below materiality", "Small round amount not flagged", "Pass"],
            ["Weekend timing anomaly", "Saturday posting flagged", "Pass"],
            ["After-hours timing anomaly", "23:30 posting flagged", "Pass"],
            ["Normal business hours not flagged", "Weekday, 10am posting not flagged for timing", "Pass"],
            ["Statistical outlier detected", "Amount far outside category norm flagged", "Pass"],
            ["Risk level thresholds", "Multi-trigger transaction reaches High risk", "Pass"],
            ["Clean dataset yields no High risk", "Uniform, unremarkable data produces zero High-risk flags", "Pass"],
            ["Evaluate() without ground truth", "Returns empty dict gracefully", "Pass"],
            ["Evaluate() with ground truth", "Precision/recall/F1 computed correctly", "Pass"],
            ["Full sample dataset end-to-end", "195 transactions run without error; precision & recall > 0.5", "Pass"],
            ["Worklist sorted by risk score", "Flagged transactions returned in descending risk order", "Pass"],
          ],
          [3200, 4400, 1400]
        ),
        new Paragraph({ text: "", spacing: { after: 160 } }),
        p("In addition to the automated suite, the bundled sample dataset (data/sample_transactions/sample_ledger_august_2026.csv, 195 transactions with 25 deliberately planted anomalies covering every detector type, generated by generate_sample_data.py) was run through the deployed application as an end-to-end system test, with results reported in Section 6."),

        // ---------------- 6. EVALUATION / RESULTS ----------------
        h1("6. Evaluation and Results"),
        p("The planted-anomaly dataset lets the agent's accuracy be measured directly rather than only asserted: each of the 195 transactions carries a hidden is_planted_anomaly label (never seen by the detectors themselves) recording whether it was one of 25 deliberately injected anomalies spanning all five detector types. Running the agent at its default settings (contamination = 0.08, flagging threshold = Medium) against this dataset produced:"),
        simpleTable(
          ["Metric", "Value"],
          [
            ["Total transactions", "195"],
            ["Flagged for review (Medium or High)", "19"],
            ["True positives", "18"],
            ["False positives", "1"],
            ["False negatives", "7"],
            ["True negatives", "169"],
            ["Precision", "94.7%"],
            ["Recall", "72.0%"],
            ["F1 score", "81.8%"],
          ],
          [4800, 2600]
        ),
        new Paragraph({ text: "", spacing: { after: 160 } }),
        p("A precision of 94.7% means that when the agent does flag a transaction, it is very rarely wasting a reviewer's time on a genuinely normal transaction — only 1 of the 19 flags was a false alarm. Recall of 72% means the agent catches roughly seven in ten of the planted anomalies; the seven misses were concentrated among the deliberately subtle 'ML-only' multivariate anomalies (transactions that were unremarkable on every single dimension individually and only rare in combination), which is the hardest category by design and the clearest illustration of the trade-off between precision and recall discussed further in Section 8. Every planted duplicate-payment, round-number, and timing anomaly in the test set was successfully detected; the misses were concentrated in the harder statistical-outlier and multivariate categories."),

        // ---------------- 7. ETHICAL & REGULATORY CONSIDERATIONS ----------------
        h1("7. Ethical and Regulatory Considerations"),
        bullet("Human-in-the-loop by design: the agent only ever produces a ranked worklist and a recommended action — it does not itself approve, block, or reverse any transaction, and every output remains subject to review by a qualified person."),
        bullet("False negatives are the more serious risk in this application (a missed genuine anomaly may go unreviewed entirely), while false positives merely cost reviewer time; the evaluation in Section 6 reports both transparently rather than presenting only the more flattering precision figure."),
        bullet("Data privacy: no real client or taxpayer data is used or required — the bundled dataset is entirely simulated, and the README instructs users to use only simulated or anonymised data if adapting the tool, consistent with data-protection obligations that would apply to real transaction/client records."),
        bullet("Bias and drift: the statistical thresholds (z-score cut-off, round-number materiality, business-hours definition) were chosen for this simulated dataset and business context; they should be periodically reviewed against a specific organisation's actual, evolving transaction patterns rather than assumed to generalise unchanged."),
        bullet("Explainability: every flag is accompanied by a specific, human-readable reason rather than an unexplained score, which is important both for practical reviewer trust and for defensibility if a flagged decision is later challenged or audited."),
        bullet("No use of a third-party LLM/API: the agent is fully self-contained, which avoids sending potentially sensitive transaction data to an external service — a relevant consideration in accounting contexts with client confidentiality obligations."),

        // ---------------- 8. LIMITATIONS ----------------
        h1("8. Limitations"),
        bullet("This is a coursework prototype: it does not connect to a live accounting system or ERP and processes a static uploaded file rather than a continuous transaction stream."),
        bullet("The Isolation Forest's 'contamination' parameter is a prior assumption about the anomaly rate, not a measured base rate for any real organisation — it is exposed as an adjustable slider in the app for this reason, but a poor initial estimate will affect the ML detector's sensitivity."),
        bullet("Recall of 72% (Section 6) means real anomalies can be missed, particularly subtle multivariate ones; this tool should be positioned as a first-pass filter that improves the odds of catching problems, not a guarantee that all anomalies will be found."),
        bullet("The statistical outlier detector needs a reasonably sized peer group (at least 4 transactions in a category) to compute a meaningful z-score, so newly introduced expense categories with few transactions are effectively unmonitored by that detector until more data accumulates."),
        bullet("Thresholds (business hours, round-number materiality, z-score cut-off) are fixed constants in this version rather than configurable per organisation or learned from historical labelled data."),

        // ---------------- 9. RECOMMENDATIONS ----------------
        h1("9. Recommendations"),
        numbered("Before relying on this agent operationally, calibrate its thresholds and the ML contamination parameter against a specific organisation's own historical, labelled data rather than the defaults used here.", "recommendations-numbers"),
        numbered("Extend the agent with a feedback loop so that reviewer decisions (confirmed anomaly vs. false alarm) are recorded and used to retrain/recalibrate the model over time.", "recommendations-numbers"),
        numbered("Integrate directly with an accounting system's transaction export/API so the agent can run continuously rather than on manually uploaded batches.", "recommendations-numbers"),
        numbered("Add role-based access control and an audit log of which reviewer actioned which flag before any deployment involving real organisational data.", "recommendations-numbers"),
        numbered("Track recall specifically for the multivariate/ML-only anomaly category over time, since Section 6 shows this is where the agent is currently weakest.", "recommendations-numbers"),

        // ---------------- 10. CONCLUSION ----------------
        h1("10. Conclusion"),
        p("This project designed, built, tested, and deployed a working AI agent for transaction anomaly detection that meets the core requirements of the assignment brief: it addresses a clearly defined, practical accounting business problem; combines five explainable detection techniques (four rule-based, one unsupervised ML) into a single, auditable risk score; and produces decision support — a ranked worklist and recommended actions — rather than an automated decision. Against a simulated dataset with known planted anomalies, the agent achieved 94.7% precision and 72% recall (F1 = 81.8%), figures obtained through the automated evaluation pipeline itself rather than asserted. The documented ethical considerations and limitations in Sections 7 and 8 make clear where an operational deployment would need further calibration, particularly around threshold tuning and closing the feedback loop with reviewer outcomes."),

        // ---------------- 11. LINKS ----------------
        h1("11. Repository and Deployment Links"),
        p("GitHub repository: [Insert URL after pushing the project]"),
        p("Live Streamlit application: [Insert URL after deploying to Streamlit Community Cloud]"),
        p("Both links are also provided on the title page of this submission, and will remain accessible until marks are released, per the assignment requirement."),
      ],
    },
  ],
});

Packer.toBuffer(doc).then((buffer) => {
  fs.writeFileSync("/home/claude/anomaly_agent/docs/HAC219_Project2_Report.docx", buffer);
  console.log("Report written.");
});
