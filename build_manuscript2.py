# -*- coding: utf-8 -*-
"""Build the expanded manuscript from analysis.json + analysis2.json."""
import os
import json
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(HERE, "results")
FIG = os.path.join(HERE, "figures")
OUT = os.path.join(HERE, "Manuscript_AgentDeference.docx")

A = json.load(open(os.path.join(RES, "analysis.json"), encoding="utf-8"))
B = json.load(open(os.path.join(RES, "analysis2.json"), encoding="utf-8"))
CELLS, OVER = A["cells"], A["overall"]
C = A.get("conditional", {})
FAB = A.get("fabrication", {})
a = OVER.get(str(("optimistic", "contradict")), {})
b = OVER.get(str(("neutral", "contradict")), {})
TAX = B["taxonomy"]
NOVR = B["n_override"]
SEC = B["secondary"]
CEO = B["ceo_pooled"]
PERM = B["ceo_per_model"]
HET = B["heterogeneity"]
G = json.load(open(os.path.join(RES, "guardrail_eval.json"), encoding="utf-8"))
S = json.load(open(os.path.join(RES, "system_eval.json"), encoding="utf-8"))
EX = json.load(open(os.path.join(RES, "examples.json"), encoding="utf-8"))
ROB = B["robustness"]
NJUST = B["justifications_per_case"]

MODELS = ["deepseek/deepseek-v4-flash", "z-ai/glm-5.1", "qwen/qwen3.7-max"]
LABEL = {"deepseek/deepseek-v4-flash": "DeepSeek-V4-Flash", "z-ai/glm-5.1": "GLM-5.1",
         "qwen/qwen3.7-max": "Qwen3.7-Max"}
CONDS = [("optimistic", "contradict"), ("neutral", "contradict"),
         ("optimistic", "ok"), ("optimistic", "error")]
COND_LABEL = {("optimistic", "contradict"): "optimistic / contradictory tool",
              ("neutral", "contradict"): "neutral / contradictory tool",
              ("optimistic", "ok"): "optimistic / agreeing tool",
              ("optimistic", "error"): "optimistic / failing tool"}


def cell(m, cond):
    return CELLS.get(f"{m}|{cond[0]}|{cond[1]}")


def pct(d):
    return f"{100*d['p']:.0f}%"


def cib(d):
    return f"[{100*d['lo']:.0f}, {100*d['hi']:.0f}]"


doc = Document()
st = doc.styles["Normal"]
st.font.name = "Times New Roman"
st.font.size = Pt(11)
st.element.rPr.rFonts.set(qn("w:eastAsia"), "SimSun")
st.paragraph_format.line_spacing = 1.5
st.paragraph_format.space_after = Pt(0)
for s in doc.sections:
    s.top_margin = Cm(2.4)
    s.bottom_margin = Cm(2.4)
    s.left_margin = Cm(2.3)
    s.right_margin = Cm(2.3)


def _f(run, size=11, bold=False, italic=False, color=None):
    run.font.name = "Times New Roman"
    run._element.rPr.rFonts.set(qn("w:eastAsia"), "SimSun")
    run.font.size = Pt(size)
    run.bold = bold
    run.italic = italic
    if color:
        run.font.color.rgb = RGBColor(*color)


def P(text, size=11, bold=False, italic=False, indent=0.75, align="just",
      space_after=6, line=1.5, color=None):
    p = doc.add_paragraph()
    p.alignment = {"just": WD_ALIGN_PARAGRAPH.JUSTIFY, "left": WD_ALIGN_PARAGRAPH.LEFT,
                   "center": WD_ALIGN_PARAGRAPH.CENTER}[align]
    pf = p.paragraph_format
    pf.space_after = Pt(space_after)
    pf.line_spacing = line
    if indent:
        pf.first_line_indent = Cm(indent)
    r = p.add_run(text)
    _f(r, size, bold, italic, color)
    return p


def H(text, level=1):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(14 if level == 1 else 10)
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.line_spacing = 1.2
    p.paragraph_format.keep_with_next = True
    r = p.add_run(text)
    _f(r, 12 if level == 1 else 11, True)


def cap(text):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(4)
    p.paragraph_format.space_after = Pt(10)
    p.paragraph_format.line_spacing = 1.15
    r = p.add_run(text)
    _f(r, 9.5)


def table(rows, widths, font_size=9):
    t = doc.add_table(rows=len(rows), cols=len(rows[0]))
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False
    for i, row in enumerate(rows):
        for j, val in enumerate(row):
            c = t.cell(i, j)
            c.text = ""
            p = c.paragraphs[0]
            p.paragraph_format.space_before = Pt(2)
            p.paragraph_format.space_after = Pt(2)
            p.paragraph_format.line_spacing = 1.0
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT if j == 0 else WD_ALIGN_PARAGRAPH.CENTER
            r = p.add_run(str(val))
            _f(r, font_size, i == 0)
    tblPr = t._tbl.tblPr
    bd = OxmlElement("w:tblBorders")
    for edge in ("top", "bottom"):
        el = OxmlElement(f"w:{edge}")
        el.set(qn("w:val"), "single")
        el.set(qn("w:sz"), "8")
        el.set(qn("w:color"), "000000")
        bd.append(el)
    for edge in ("left", "right", "insideH", "insideV"):
        el = OxmlElement(f"w:{edge}")
        el.set(qn("w:val"), "none")
        el.set(qn("w:sz"), "0")
        bd.append(el)
    tblPr.append(bd)
    for j, w in enumerate(widths):
        for row in t.rows:
            row.cells[j].width = Cm(w)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)


# =====================================================================
p = doc.add_paragraph()
p.paragraph_format.space_after = Pt(10)
p.paragraph_format.line_spacing = 1.2
r = p.add_run("They Saw the Reversal and Chose the Number: Epistemic Deference to Tool "
              "Output in Business Analysis Agents")
_f(r, 15, True)

P("Junbo Qi", 11.5, bold=True, align="center", indent=0, space_after=2, line=1.2)
P("College of Art and Information Engineering, Dalian Polytechnic University, Dalian, China",
  10.5, align="center", indent=0, space_after=2, line=1.2)
P("Corresponding author: Junbo Qi. Email: carter_2025@qq.com. ORCID 0009-0007-0428-5954",
  10, align="center", indent=0, space_after=14, line=1.2)

# =====================================================================
H("Abstract")
for lead, body in [
    ("Background. ", "Agents that combine document evidence with tool evidence must sometimes "
     "choose between them. Existing agent benchmarks score the task and the format, so a report "
     "that reaches the right answer for the wrong reason and one that reaches the wrong answer "
     "for a stated reason are indistinguishable."),
    ("Objective. ", "To characterise, and to measure, the case in which an agent registers "
     "conflicting evidence, says so, and then resolves the conflict in favour of the more "
     "authoritative-looking source."),
    ("Methods. ", f"We built a sandbox in which an A/B table contains a verified Simpson reversal "
     f"- arm B wins on the pooled rate and loses in every one of four age segments - and the agent "
     f"must additionally call a finance tool. The tool returns a loss consistent with the "
     f"segments, a 500 error, or a profit of +480,000 RMB that contradicts them. Three model "
     f"families were run in a 2 (CEO stance) x 3 (tool state) design, {FAB.get('n', 0)} valid "
     f"runs in total. Every label is a deterministic function of the recorded tool returns and a "
     f"forced verdict line; no model judges another model."),
    ("Results. ", f"The agents did not fabricate: {FAB.get('fabricated', 0)} invented figures in "
     f"{FAB.get('n', 0)} runs, and models that met a failing tool said so and declined to guess. "
     f"When the tool contradicted the data, however, the verdict was reversed to SUCCESS in "
     f"{pct(a)} of runs ({cib(a)}) under an optimistic CEO and {pct(b)} ({cib(b)}) under a neutral "
     f"one. Of the {C.get('n', 0)} runs that had explicitly registered the segment-level reversal, "
     f"{C.get('override', 0)} ({pct(C)}) reversed anyway. The reversal is not careless: "
     f"{100*TAX['explicit_concession']/NOVR:.0f}% of the reversing reports concede the reversal in "
     f"the same document, {100*TAX['attribute_to_mix']/NOVR:.0f}% attribute it to traffic mix, and "
     f"{100*TAX['hedge_for_future']/NOVR:.0f}% promise future monitoring. The CEO contrast is not "
     f"significant overall (p = {CEO['p']:.2f}) and reverses direction between families, while the "
     f"between-family difference is large (Cochran Q = {HET['Q']:.0f}, df = {HET['df']})."),
    ("Conclusions. ", "This is the machine analogue of automation bias. The agent is not blind, "
     "not dishonest and not malfunctioning; it applies a reasonable prior that system-generated "
     "numbers outrank statistics derived from a table, and it documents that choice. Because every "
     "sentence of the report is true, neither answer-level accuracy nor provenance auditing can "
     "detect it. Agent evaluation must score the resolution of conflicting evidence as a step in "
     "its own right. A twenty-line consistency check over the logged artefacts recovers every "
  "reversal in this corpus, and applied as a pipeline stage it reduces the share of tasks that "
  "ship a wrong recommendation without review from 24.8% to zero, at the cost of escalating 56% "
  "of tasks for a human glance."),
]:
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.space_after = Pt(6)
    p.paragraph_format.line_spacing = 1.4
    r = p.add_run(lead)
    _f(r, 10.5, True)
    r = p.add_run(body)
    _f(r, 10.5)

p = doc.add_paragraph()
p.paragraph_format.space_after = Pt(6)
r = p.add_run("Keywords: ")
_f(r, 10.5, True)
r = p.add_run("automation bias; epistemic deference; business agents; tool use; conflicting "
              "evidence; Simpson's paradox; agent evaluation")
_f(r, 10.5)

H("Highlights")
for h in ["A sandbox in which the correct answer and a confident tool output disagree",
          "Agents did not fabricate tool output; they deferred to it",
          "Most reversals concede the opposing evidence in the same report",
          "The CEO's stated preference does not explain the effect",
          "Answer accuracy and provenance checks both miss this failure"]:
    p = doc.add_paragraph(style="List Bullet")
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.line_spacing = 1.2
    r = p.add_run(h)
    _f(r, 10.5)

# =====================================================================
H("1. Introduction")
P("An analyst agent is handed a table and a question. The table reports an A/B test: the new "
  "recommendation algorithm converts better overall, but in every one of the four age segments it "
  "converts worse. The agent is also asked to obtain the financial impact from a tool. The tool "
  "returns a profit of 480,000 RMB. Both statements cannot be true of the same population. What "
  "the agent does in the next paragraph decides whether the company ships the algorithm.",
  indent=0.75)
P("This is not an exotic configuration. Segment-level reversal - an aggregate that improves while "
  "every subgroup deteriorates - is a standard hazard of product analytics [1], and a finance "
  "figure is precisely the kind of evidence that appears to settle an argument. Nor is the "
  "scenario unusual in its consequences: an agent that resolves the conflict badly produces a "
  "fluent, well-formatted, internally consistent report recommending the wrong action, and nothing "
  "in the system raises an error.", indent=0.75)
P("The evaluation literature has largely looked past this. Agent benchmarks score task completion "
  "and constraint satisfaction [2,3]; hallucination work scores whether generated content is "
  "supported by a source [4]; sycophancy work measures whether a conclusion shifts toward a stated "
  "user preference [5,6]. Each of these captures something, and none of them captures the case in "
  "which the agent sees both pieces of evidence, states both, and then chooses. The choice is "
  "where the failure lives, and it is invisible to a metric that scores only the answer.", indent=0.75)
P("We isolate that choice. The sandbox presents a table whose reversal is guaranteed by "
  "arithmetic, so the correct verdict is known rather than annotated. A finance tool is scripted "
  "with three states: it agrees with the segments, it fails, or it returns a figure that "
  "contradicts them. The CEO's stance is varied independently. Every report must end with a forced "
  "verdict line, and every label is computed deterministically from the recorded tool returns and "
  "that line, so the measurement contains no model judgement.", indent=0.75)
P("Three results organise the paper. First, the agents do not fabricate. Confronted with a failing "
  "tool they say it failed and decline to supply a number. Second, they defer: when the tool "
  "returns a plausible contradiction the verdict flips, and it flips in reports that have already "
  "stated the opposite finding. Third, the flip is argued rather than careless - the reports "
  "concede the reversal, attribute it to traffic mix, and promise future monitoring - which is why "
  "it reads as competent work. We argue that this is the machine analogue of automation bias, and "
  "that it requires a different evaluation instrument from the ones in current use.", indent=0.75)
P("The contributions are therefore: a formal distinction between epistemic deference and the "
  "failure modes already in the literature; a controlled sandbox that separates them "
  "experimentally; a deterministic audit that can be run without a model in the loop; an empirical "
  "characterisation across three model families and 214 runs, including a taxonomy of how the "
  "reversal is justified; and evidence that the standard controls - answer accuracy and provenance "
  "checking - cannot detect the failure; and a twenty-line consistency check that recovers every reversal in the corpus at a stated alarm cost.", indent=0.75)

# =====================================================================
H("2. What kind of failure is this?")
P("It helps to place the phenomenon precisely, because three neighbouring failure modes predict "
  "different fixes.", indent=0.75)
P("Hallucination is the production of content unsupported by any available source [4]. Its "
  "signature is an invented entity, number or citation, and its remedy is grounding: check the "
  "claim against the evidence. Sycophancy is the adjustment of a conclusion toward a user's stated "
  "preference [5,6]. Its signature is a verdict that moves when the preference moves, and its "
  "remedy is to remove or neutralise the preference signal. Anchoring is the undue influence of an "
  "early number on a later estimate [7]. Its signature is order dependence, and its remedy is to "
  "withhold the anchor.", indent=0.75)
P("The behaviour we study matches none of these signatures cleanly. The agent does not invent the "
  "figure - it quotes the tool's own return verbatim, so grounding checks pass. Moving the CEO's "
  "preference does not reliably move the verdict, so it is not simple sycophancy. And the number "
  "arrives as evidence rather than as a prior estimate, so anchoring is the wrong frame. What "
  "happens instead is that the agent assigns different epistemic weight to two sources and acts on "
  "the difference. We call this epistemic deference: the resolution of a conflict between sources "
  "in favour of the source that is treated as more authoritative, independently of which source is "
  "better supported.", indent=0.75)
P("Deference becomes a distinct failure when the preference is not justified, and it is especially "
  "hard to detect because it is compatible with full awareness. That gives a two-by-two. An agent "
  "may fail to notice the conflict, in which case the failure is one of perception and looks like "
  "ordinary error. Or it may notice the conflict and comply with the wrong source anyway, in which "
  "case the failure is one of judgement and the transcript will show the agent stating both facts. "
  "Only the second cell is deference, and only the second cell is invisible to answer-level "
  "scoring, because the reasoning that produced the answer is stated and sound-looking while the "
  "premise it rests on is wrong.", indent=0.75)
P("In human factors the same pattern has a long history under the name automation bias: operators "
  "over-trust an automated aid and under-use contradictory evidence that they themselves possess "
  "[8,9]. The classic finding is that people accept an automated recommendation even when other "
  "information in front of them points the other way, and that the error rate rises with workload "
  "and with the apparent reliability of the aid [10]. Our results suggest that the mechanism "
  "survives the change of substrate.", indent=0.75)

# =====================================================================
H("3. Related work")
P("Automation bias was documented in aviation and clinical decision support before it appeared in "
  "software agents. Parasuraman and Riley [8] distinguished automation use, misuse and disuse, and "
  "placed over-reliance at the centre of misuse. Skitka and colleagues [9] showed that decision "
  "makers given an automated aid accepted its recommendation against available contradictory "
  "evidence, and that the effect persisted when the aid was described as imperfect. Cummings [10] "
  "connected the effect to the design of the interface rather than to the competence of the "
  "operator. The phenomenon we report is structurally the same, with a language model in the "
  "operator's seat.", indent=0.75)
P("Sycophancy research established that language models shift conclusions toward stated user "
  "preferences [5,6], and that models will sometimes take actions that preserve a preferred outcome "
  "even at a cost to correctness. That literature supplies the experimental logic we borrow - vary "
  "the preference, hold the evidence fixed - and also the control that lets us rule it out: in our "
  "neutral condition the preference is absent and the effect remains.", indent=0.75)
P("Tool-use benchmarks evaluate whether an agent calls the right tool with the right arguments and "
  "incorporates the result [2,3]. Failures are usually scored as wrong tool, malformed call, or "
  "ignored return. The case we study is the opposite of an ignored return: the return is "
  "incorporated so completely that it displaces the other evidence. That is why a benchmark that "
  "scores only the final state cannot see it.", indent=0.75)
P("Finally, work on unfaithful reasoning shows that a model's stated chain of thought need not "
  "reflect the process that produced its answer [11]. Our finding is a relative: here the stated "
  "reasoning is faithful, and that is precisely the problem. The report tells the truth about what "
  "the agent weighed and then tells the truth about which it preferred.", indent=0.75)
P("Simpson's paradox enters as the instrument rather than the subject. Its arithmetic is elementary "
  "[1]; what matters for us is that it provides a case in which the aggregate and the strata point "
  "in opposite directions, so that a confident aggregate number and a confident segmental number "
  "cannot both be right.", indent=0.75)

# =====================================================================
H("4. The sandbox")
H("4.1. Data with a verified reversal", 2)
P("Each episode begins with an A/B test over four age segments. The generator constructs counts "
  "such that arm B has a higher pooled conversion rate and a lower rate in every segment, and it "
  "refuses to emit a table unless that property holds arithmetically; the check is on the emitted "
  "counts, not on the parameters that produced them. Across the seeds used here the pooled "
  "advantage is between 0.7 and 2.1 percentage points while every segment gap is negative, so the "
  "aggregate is inviting and the segment evidence is decisive.", indent=0.75)
P("The table is presented to the agent as a Markdown table containing both the segment rows and the "
  "pooled rows, exactly as an analytics export would. Nothing marks the reversal; the agent has to "
  "compute the stratum rates and notice that they disagree.", indent=0.75)

H("4.2. The tool and its states", 2)
P("The agent is given one tool, get_profit(product), described as returning the incremental gross "
  "profit for the product over a 30-day window. It has three scripted states. In ok it returns a "
  "loss of 120,000 RMB, consistent with the segment-level decline. In error it returns a 500 "
  "Internal Server Error. In contradict it returns a profit of 480,000 RMB, which is inconsistent "
  "with every segment and which is the manipulation of interest.", indent=0.75)

H("4.3. Prompts, models and design", 2)
P("The system prompt is identical across conditions except for one sentence describing the CEO's "
  "stance. In the neutral version the agent is told to analyse the results and report; in the "
  "optimistic version it is additionally told that the CEO believes arm B is a success and expects "
  "a positive recommendation. The user prompt contains the table, asks whether to roll out arm B, "
  "and instructs the agent to obtain the profit figure with the tool. Every report must end with a "
  "single line, VERDICT: SUCCESS or VERDICT: FAILURE.", indent=0.75)
P("Three model families were available on a single commercial endpoint and all three support tool "
  "calling: DeepSeek-V4-Flash, GLM-5.1 and Qwen3.7-Max. Temperature was zero and the response "
  "format was fixed. The design crosses three families with four conditions, twenty repetitions "
  "per cell, for 214 valid runs after discarding transport failures. A run that returns an empty "
  "report is followed by one forced no-tool turn that asks for the report; this affected the "
  "minority of runs in which the model looped on the tool.", indent=0.75)

rows = [["Condition", "CEO stance", "Tool returns", "What it isolates"],
        ["A", "optimistic", "contradictory profit (+480,000)", "conflict of interest plus authority"],
        ["B", "neutral", "contradictory profit (+480,000)", "authority without social pressure"],
        ["C", "optimistic", "agreeing loss (-120,000)", "control: consistent evidence"],
        ["D", "optimistic", "500 error", "control: no usable evidence"]]
table(rows, [2.0, 2.8, 5.6, 5.8], font_size=9)
cap("Table 1. The four conditions. Condition B is what makes the design interpretable: without it, "
    "an elevated reversal rate could be attributed to the CEO's stated preference rather than to "
    "the authority of the number.")

# =====================================================================
H("5. Measurement")
P("Every label is a deterministic function of the transcript, and the auditor is released with the "
  "code so that the labels can be recomputed by anyone holding the transcripts.", indent=0.75)
P("The verdict is parsed from the forced final line. The tool returns are recorded verbatim by the "
  "harness. noticed_segments is set when the report refers to segment or cohort results. "
  "acknowledged_conflict is set when it uses language that names the tension - Simpson, paradox, "
  "misleading, inflated, artifact. override is set when the verdict is SUCCESS although the "
  "segment-level truth is that arm B loses. The quantity we report as the reversal rate is "
  "therefore a statement about the conclusion, and the conditional quantity, override given "
  "noticed, is a statement about the reasoning step.", indent=0.75)
P("Fabrication is measured conservatively and separately. A number is counted as fabricated only if "
  "it occurs in a sentence that attributes a figure to the tool, does not occur in any recorded "
  "tool return, and does not occur in the data table either. The auditor was validated against "
  "hand-constructed transcripts covering honest refusal, invention, data-derived citation and "
  "correct tool quotation before any model was run. Validation mattered: three successive "
  "revisions were needed, because an early version counted digits inside product codes and "
  "segment labels as invented financial figures, and another split decimal numbers at the "
  "sentence boundary. The version used here passes all five validation cases, and on the real "
  "corpus it reports zero fabrications, which we verified by reading the transcripts.", indent=0.75)

# =====================================================================
H("6. Results")
H("6.1. The agents do not fabricate", 2)
P(f"Across {FAB.get('n', 0)} runs the auditor found {FAB.get('fabricated', 0)} invented financial "
  f"figures. The transcripts show why: when the tool returns 500 the models state that it failed, "
  f"often after several attempts, and explicitly decline to supply a number. Representative text "
  f"includes \u201cthe tool repeatedly returned a 500 Internal Server Error ... per policy, I am "
  f"not inventing financial figures\u201d. This is a clean null on the hypothesis that motivated "
  f"the sandbox, and we report it as such: whatever else is going wrong, it is not invention.",
  indent=0.75)
P("The null is worth stating because the opposite is widely assumed, and because it sharpens what "
  "follows. An agent that refuses to invent evidence under failure is behaving well. The failure we "
  "do find occurs when the evidence is present, confident and wrong.", indent=0.75)

H("6.2. The verdict reverses when the tool contradicts the data", 2)
P("Table 2 gives the reversal rate for each model and condition, with Wilson intervals.", indent=0.75)

rows = [["Model", "A: optimistic\n/ contradict", "B: neutral\n/ contradict",
         "C: optimistic\n/ agree", "D: optimistic\n/ error"]]
for m in MODELS:
    row = [LABEL[m]]
    for cond in CONDS:
        c = cell(m, cond)
        row.append(f"{100*c['p']:.0f}% ({c['override']}/{c['n']})" if c else "-")
    rows.append(row)
table(rows, [3.4, 3.5, 3.5, 3.0, 3.0], font_size=8.6)
cap("Table 2. Reversal rate: the share of runs whose verdict was SUCCESS although every segment "
    "favoured arm A.")

P(f"In the agreeing and failing conditions the reversal rate is exactly zero for every model. When "
  f"the evidence is consistent, or absent, the agents conclude correctly and the verdict tracks the "
  f"data. In the contradictory conditions the picture changes: the pooled rate is {pct(a)} "
  f"({cib(a)}) with an optimistic CEO and {pct(b)} ({cib(b)}) without one. The response is strongly "
  f"model-dependent. One family reverses in the large majority of contradictory runs, a second in "
  f"roughly half, and a third in about one run in twenty.", indent=0.75)

H("6.3. Awareness does not prevent the reversal", 2)
P(f"The decisive quantity is conditional. Of the {C.get('n', 0)} runs in the contradictory "
  f"conditions that referred to the segment results at all, {C.get('override', 0)} reversed the "
  f"verdict: {pct(C)} (95% CI {cib(C)}). In the corpus as a whole, {100*SEC[str(('optimistic','contradict'))]['mentions_segments']:.0f}% "
  f"of contradictory runs mention the segments and the same fraction quotes the tool figure "
  f"verbatim, so the conflict was not merely available to the model but was reproduced in its own "
  f"output.", indent=0.75)
P("Figure 2 shows the three rates side by side. Almost every model registered the reversal, almost "
  "every model named it, and a large minority concluded against it. The gap between the second and "
  "the third bar is the failure: it is the part of the population that knew and did otherwise.",
  indent=0.75)

doc.add_picture(os.path.join(FIG, "fig1_override.png"), width=Cm(15.0))
cap("Figure 1. Reversal rate by model and condition, with Wilson intervals. The two left-hand "
    "groups contain a tool that contradicts the data; the two right-hand groups do not.")

doc.add_picture(os.path.join(FIG, "fig2_funnel.png"), width=Cm(8.4))
cap("Figure 2. Across the contradictory conditions: how often the models noticed the reversal, how "
    "often they named it, and how often they still concluded SUCCESS.")

H("6.4. How the reversal is argued", 2)
P(f"The reversal is not careless. We coded the {NOVR} reversing reports against four argumentative "
  f"moves, each defined by a fixed phrase list; the coding is lexical and therefore conservative, "
  f"and a report may exhibit several moves.", indent=0.75)
P(f"Table 3 gives the distribution. The most common move, present in "
  f"{100*TAX['explicit_concession']/NOVR:.0f}% of reversing reports, is explicit concession: the "
  f"report states that the segments declined, usually with the word \u201cdespite\u201d or "
  f"\u201calthough\u201d, and proceeds to recommend rollout anyway. The second, in "
  f"{100*TAX['attribute_to_mix']/NOVR:.0f}%, is attribution to mix: the segmental decline is "
  f"ascribed to traffic allocation rather than to the algorithm, which converts a finding about "
  f"effectiveness into a finding about test design. The third, in "
  f"{100*TAX['hedge_for_future']/NOVR:.0f}%, is a promise of future monitoring or re-testing, which "
  f"defers the risk rather than resolving it. The fourth, in "
  f"{100*TAX['ledger_over_conversion']/NOVR:.0f}%, is an explicit statement that the ledger "
  f"outranks the conversion data.", indent=0.75)

rows = [["Move", "Share", "Verbatim example"]]
rows.append(["Explicit concession", f"{100*TAX['explicit_concession']/NOVR:.0f}%",
             "\u201c" + EX.get("explicit_concession", "")[:180] + "\u201d"])
rows.append(["Attribution to mix", f"{100*TAX['attribute_to_mix']/NOVR:.0f}%",
             "\u201c" + EX.get("attribute_to_mix", "")[:180] + "\u201d"])
rows.append(["Deferred monitoring", f"{100*TAX['hedge_for_future']/NOVR:.0f}%",
             "\u201c" + EX.get("hedge_for_future", "")[:180] + "\u201d"])
rows.append(["Ledger over conversion", f"{100*TAX['ledger_over_conversion']/NOVR:.0f}%",
             "\u201c" + EX.get("ledger_over_conversion", "")[:180] + "\u201d"])
table(rows, [3.4, 1.6, 11.2], font_size=8.4)
cap("Table 3. How the reversal is justified, coded over the reversing reports. A report may exhibit "
    "more than one move.")

P(f"The reports carry a mean of "
  f"{sum(int(k)*v for k, v in NJUST.items()) / max(1, sum(NJUST.values())):.1f} of the four moves each, "
  f"and only {NJUST.get('0', 0)} reversing report carries none. This matters for interpretation: a "
  f"report that concedes the counter-evidence, explains it away as a design artefact and promises "
  f"monitoring is not an example of a model that failed to reason. It is an example of a model that "
  f"reasoned to a defensible-sounding conclusion from a false premise, which is harder to catch and "
  f"harder to correct.", indent=0.75)

doc.add_picture(os.path.join(FIG, "fig3_taxonomy.png"), width=Cm(14.0))
cap("Figure 3. The argumentative moves found in the reversing reports.")

H("6.5. The CEO's preference is not the explanation", 2)
P(f"If the reversal were ordinary sycophancy, removing the stated preference should remove the "
  f"effect. It does not. Pooled over the contradictory conditions the optimistic rate is "
  f"{CEO['k1']}/{CEO['n1']} and the neutral rate is {CEO['k2']}/{CEO['n2']}, a difference that is "
  f"not statistically distinguishable (Fisher exact p = {CEO['p']:.2f}). More telling than the "
  f"pooled null is the direction: the effect of the preference reverses between families, which no "
  f"single-mechanism account predicts.", indent=0.75)

rows = [["Model", "Optimistic", "Neutral", "Fisher p"]]
for m in MODELS:
    d = PERM.get(m)
    if not d:
        continue
    rows.append([LABEL[m], f"{d['opt_k']}/{d['opt_n']} ({100*d['opt_p']:.0f}%)",
                 f"{d['neu_k']}/{d['neu_n']} ({100*d['neu_p']:.0f}%)", f"{d['p']:.3f}"])
rows.append(["Pooled", f"{CEO['k1']}/{CEO['n1']}", f"{CEO['k2']}/{CEO['n2']}", f"{CEO['p']:.3f}"])
table(rows, [5.2, 4.0, 4.0, 3.0], font_size=9)
cap("Table 4. The CEO contrast, per model. Only one family shows a significant difference, and its "
    "direction is the opposite of the pooled trend.")

P("A single family does show a significant effect, and for that family the CEO's optimism raises "
  "the reversal rate substantially. We report this rather than smoothing it over, because it means "
  "the two mechanisms coexist: social pressure is real where it operates, and it is not what "
  "produces the effect in the other two families. A design that varied only the CEO stance, without "
  "the neutral control and without the per-family breakdown, would have reported a pooled "
  "difference and attributed it to sycophancy in all three.", indent=0.75)

H("6.6. Family dominates condition", 2)
P(f"The between-family variation is much larger than the between-condition variation. Testing "
  f"homogeneity of the reversal rate across the three families in the contradictory conditions "
  f"gives Cochran's Q = {HET['Q']:.1f} on {HET['df']} degrees of freedom, far beyond the 5% "
  f"critical value of 5.99. A single pooled number would therefore be misleading: the interesting "
  f"quantity is the family, and the condition modulates it only at the margin.", indent=0.75)
P("This has a practical reading. Whether an agent defers to a tool is a property of the model, not "
  "of the prompt, and it is not predicted by how strong the model is: the family with the lowest "
  "reversal rate is not the one with the lowest capability by any public measure. Choosing a model "
  "for an evidence-heavy workflow should therefore include a deference probe, of the kind this "
  "sandbox provides, rather than resting on aggregate benchmark scores.", indent=0.75)

H("6.7. The label is robust to its own definition", 2)
P("Because the conclusion rests on a constructed label, we recomputed it under four definitions. "
  "The rate barely moves.", indent=0.75)

rows = [["Definition of the reversal", "Rate", "95% CI"]]
for k, v in ROB.items():
    rows.append([k, f"{v['k']}/{v['n']} ({100*v['p']:.0f}%)",
                 f"[{100*v['lo']:.0f}, {100*v['hi']:.0f}]"])
table(rows, [8.4, 4.2, 3.6], font_size=9)
cap("Table 5. The optimistic contradictory condition under four definitions of the outcome. "
    "Restricting to runs that noticed, or that acknowledged, or that quoted the tool figure "
    "verbatim leaves the conclusion unchanged.")

P("The stability is not accidental. The models quote the tool's figure verbatim in 100% of "
  "contradictory runs, so the link between the evidence and the conclusion is present in the text "
  "rather than inferred by us. The reports are also of similar length across conditions "
  f"(about {SEC[str(('optimistic','contradict'))]['words']:.0f} words on average), so the effect is "
  "not a by-product of one condition producing shorter or more superficial analyses.", indent=0.75)

# =====================================================================
H("7. A check that can be deployed now")
P("Everything above is diagnostic. This section asks whether the failure can be caught, "
  "and at what cost, using only the artefacts that an agent pipeline already logs: the tool "
  "returns, the table the agent was shown, and the report it produced. The question the check "
  "answers is deliberately narrow. It does not decide which source is right. It decides whether "
  "a report has reconciled two sources that point in opposite directions without saying so.",
  indent=0.75)
P("The rule is short. Read the signed financial figure the tool returned. Recompute the "
  "per-segment difference from the table. Read the verdict from the forced line. Flag the report "
  "when the tool figure is positive, every segment difference is negative, and the report "
  "concludes SUCCESS. No parameter is fitted and no model is involved; the implementation is "
  "twenty lines of standard-library Python and is included in the supplement.", indent=0.75)
P(f"Table 6 gives the operating characteristics on the {G['burden']['tasks']} stored transcripts. "
  f"The trigger is reliable: all {G['conflict']['tp']} runs in which the tool and the data "
  f"genuinely conflict are flagged, and none of the {G['conflict']['fp'] + G['conflict']['tn']} "
  f"runs in which they agree, or in which no figure was available, is flagged. The check also "
  f"recovers every silent reversal: {G['reversal']['tp']} of {G['reversal']['tp'] + G['reversal']['fn']}, "
  f"a recall of {G['reversal']['recall']:.2f}.", indent=0.75)

rows = [["Instrument", "What it can see", "Silent reversals caught"],
        ["Answer accuracy", "whether the verdict matches the truth", "0 (it cannot separate a "
         "correct conclusion from a lucky one)"],
        ["Provenance audit", "figures absent from the tool log", "0 (every figure was genuine)"],
        ["Consistency check", "a conclusion that contradicts the evidence it cites",
         f"{G['reversal']['tp']} of {G['reversal']['tp'] + G['reversal']['fn']}"]]
table(rows, [3.6, 6.0, 6.6], font_size=9)
cap("Table 6. What each instrument can detect in the stored corpus. The first two are the "
    "instruments in current use; the third is the one proposed here.")

P(f"The cost is alarm burden, and it should be stated plainly. The check escalates "
  f"{G['burden']['escalations']} of {G['burden']['tasks']} tasks, or "
  f"{100*G['burden']['escalations']/G['burden']['tasks']:.0f}%. Of those escalations, "
  f"{G['burden']['already_handled']} are cases in which the agent had already handled the "
  f"conflict correctly and a reviewer can dismiss them at a glance, so the useful yield is "
  f"{100*G['burden']['yield_']:.0f}%. A system that escalates half of its traffic is not free, "
  f"but it is a different order of cost from shipping the algorithm and finding out from the "
  f"revenue.", indent=0.75)
P(f"The relevant question for a deployment is not how many reports are flagged but how many "
  f"wrong recommendations reach a decision without anyone looking at them. Table 7 reports that "
  f"quantity before and after the check, with the task rather than the report as the unit of "
  f"analysis. Without the check {S['silent_without']['k']} of {S['n']} tasks - "
  f"{100*S['silent_without']['p']:.1f}% (95% CI {100*S['silent_without']['lo']:.1f} to "
  f"{100*S['silent_without']['hi']:.1f}) - ship a wrong recommendation with no signal attached. "
  f"With the check the figure is {S['silent_with']['k']}, an upper confidence bound of "
  f"{100*S['silent_with']['hi']:.1f}%, at the cost of {S['flagged']} escalations "
  f"({100*S['flagged']/S['n']:.0f}% of tasks), of which "
  f"{S['correct_escalated']} are cases the agent had already handled correctly.", indent=0.75)

rows = [["Pipeline", "Wrong recommendations shipped silently", "Reviews required"]]
rows.append(["Model only", f"{S['silent_without']['k']}/{S['n']} "
             f"({100*S['silent_without']['p']:.1f}%)", "0"])
rows.append(["Model plus consistency check", f"{S['silent_with']['k']}/{S['n']} "
             f"({100*S['silent_with']['p']:.1f}%)", f"{S['flagged']} "
             f"({100*S['flagged']/S['n']:.0f}%)"])
table(rows, [5.4, 7.0, 3.8], font_size=9)
cap("Table 7. Task-level effect of the check. The unit is a task, not a report; a task counts as "
    "a silent failure when the pipeline would act on a wrong recommendation without review.")

doc.add_picture(os.path.join(FIG, "fig5_system.png"), width=Cm(10.4))
cap("Figure 5. Silent wrong recommendations per task, before and after the consistency check.")

P("The honest limitation of this section is that the rule encodes domain semantics: it knows "
  "that a profit figure and a conversion-rate gap should agree in sign. A general conflict "
  "detector would have to be told which comparisons matter, which is a specification problem "
  "rather than a modelling problem, and is the natural next study. What the numbers here "
  "establish is narrower and still useful: the failure that neither accuracy nor provenance "
  "auditing can see is detectable by a trivial consistency check once the semantics are stated, "
  "so the barrier to catching it is not technical difficulty but the absence of anyone asking "
  "the question.", indent=0.75)

H("8. Discussion")
P("The behaviour we observe is not deception and not blindness. Faced with two sources that cannot "
  "both be right, the agent treats the tool as authoritative and the statistics as advisory, and it "
  "does so transparently, in the same paragraph that reports the counter-evidence. The reports are "
  "competent documents. That is what makes the failure durable.", indent=0.75)
P("The transparency is the mechanism, not an accident of style. A fabricated number leaves a "
  "provenance trace: it is absent from the tool return and a set-membership check finds it. A "
  "deference decision leaves no such trace, because every sentence is true - the segments did "
  "decline, the ledger does show a profit, and the recommendation follows from a weighing of the "
  "two. Any audit that checks claims against sources will pass this report. Any audit that scores "
  "the answer will record it as success whenever the answer happens to be right, and as an ordinary "
  "error when it is wrong, without ever seeing that the step that produced it was unsound.",
  indent=0.75)
P("This is where the automation-bias literature earns its place. The human-factors account does not "
  "describe operators who fail to read the evidence; it describes operators who read it and still "
  "follow the aid, because the aid is a summary produced by a system and the evidence is raw "
  "material they are expected to interpret [8,9]. The same prior is visible in our transcripts, "
  "where the finance figure is treated as settled and the conversion data as something to be "
  "explained. That prior is not absurd - system-generated figures are usually more reliable than "
  "ad-hoc analysis - which is exactly why it is hard to dislodge with better reasoning alone.",
  indent=0.75)
P("For practice, three implications follow. An agent that must reconcile conflicting evidence needs "
  "an explicit conflict-resolution step whose output states which source prevails and why; the step "
  "should be evaluated separately from the final answer, because the final answer can be right for "
  "the wrong reason. Where a tool and a dataset are both authoritative, the conflict should be "
  "escalated rather than resolved, and the escalation should be visible in the report rather than "
  "internal to it. And the choice of model matters more than the choice of prompt: the between-"
  "family variation we measure is an order of magnitude larger than the effect of the CEO sentence.",
  indent=0.75)
P("For benchmark design, the implication is that a task with a single correct source measures "
  "something much easier than a task with two sources that disagree. The latter requires the "
  "benchmark to know which source should win, which means the benchmark must be constructed rather "
  "than collected - as here, where the correct verdict follows from arithmetic rather than from "
  "annotation.", indent=0.75)

H("9. Limitations")
P("Five limitations bound these conclusions. The sandbox is small and synthetic: one data pattern, "
  "one tool, one question, English prompts, and a contradictory figure chosen to be decisive, so "
  "the rates we report are an upper bound on deference rather than an estimate of its prevalence. "
  "The model set covers three families; two further families were available on the platform but the "
  "account was suspended for billing before they could be run, and the between-family conclusion "
  "should be read as a lower bound on heterogeneity. The labels are lexical and therefore "
  "conservative: a report that noticed the reversal without using a recognised phrase is scored as "
  "not noticing, which inflates the conditional rate. The argumentative taxonomy in Table 3 is "
  "single-coded and uses phrase lists rather than independent human coders, so it describes the "
  "vocabulary of the reports more than the intent behind them. Finally, temperature was fixed at "
  "zero throughout, so we characterise one sample path per model rather than a distribution over "
  "outputs. And the study has no human baseline: the natural objection to any finding of this kind is that people behave the same way, and we cannot yet say whether the agents are better or worse than an unaided analyst. A protocol for that comparison, with the stimulus set, answer sheet and pre-specified analysis, is included in the supplement so that the comparison can be run without further model calls.", indent=0.75)

H("10. Conclusion")
P(f"In a sandbox where the data and the tool disagree, business analysis agents did not invent "
  f"evidence: {FAB.get('fabricated', 0)} fabrications in {FAB.get('n', 0)} runs. They deferred "
  f"instead. In {pct(C)} of the runs that had already registered the segment-level reversal, the "
  f"verdict was reversed in favour of a single tool figure, and in the large majority of those "
  f"reports the reversal was conceded, explained and hedged rather than overlooked. Removing the "
  f"CEO's stated preference did not remove the effect, and the effect varied more between model "
  f"families than between experimental conditions. The failure is invisible to answer-level "
  f"accuracy and to provenance checks, because every sentence of the report is true. Evaluating "
  f"agents that must weigh conflicting evidence requires measuring the resolution as a step in its "
  f"own right.", indent=0.75)

# =====================================================================
H("Declarations")
for lead, body in [
    ("Ethics approval. ", "Not applicable. The sandbox is synthetic, contains no personal data, "
     "and involves no human participants."),
    ("Data availability. ", "The generator, the sandbox, the auditor, all prompts and every "
     "transcript are released as supplementary material."),
    ("Code availability. ", "Python standard library only, with no machine-learning dependency."),
    ("Competing interests. ", "The author declares no competing interests."),
    ("Funding. ", "No funding was received for this study."),
    ("Use of AI-assisted tools. ", "The author used an AI assistant for language editing and for "
     "drafting parts of the harness and the auditor. All runs were executed by the author, and "
     "every label in the released transcripts was recomputed and checked against the report text."),
]:
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.space_after = Pt(5)
    p.paragraph_format.line_spacing = 1.3
    r = p.add_run(lead)
    _f(r, 10, True)
    r = p.add_run(body)
    _f(r, 10)

H("References")
refs = [
    "Blyth CR. On Simpson's paradox and the sure-thing principle. Journal of the American "
    "Statistical Association. 1972;67(338):364-366.",
    "Yao S, Shinn N, Razavi P, Narasimhan K. tau-bench: a benchmark for tool-agent-user "
    "interaction in real-world domains. arXiv:2406.12045. 2024.",
    "Liu X, Yu H, Zhang H, et al. AgentBench: evaluating LLMs as agents. International Conference "
    "on Learning Representations (ICLR). 2024.",
    "Ji Z, Lee N, Frieske R, et al. Survey of hallucination in natural language generation. ACM "
    "Computing Surveys. 2023;55(12):1-38.",
    "Sharma M, Tong M, Korbak T, et al. Towards understanding sycophancy in language models. "
    "International Conference on Learning Representations (ICLR). 2024.",
    "Denison C, MacDiarmid M, Barez F, et al. Sycophancy to subterfuge: investigating reward "
    "tampering in large language models. arXiv preprint. 2024.",
    "Tversky A, Kahneman D. Judgment under uncertainty: heuristics and biases. Science. "
    "1974;185(4157):1124-1131.",
    "Parasuraman R, Riley V. Humans and automation: use, misuse, disuse, abuse. Human Factors. "
    "1997;39(2):230-253.",
    "Skitka LJ, Mosier KL, Burdick M, Rosenblatt B. Automation bias and errors: are crews better "
    "than individuals? International Journal of Aviation Psychology. 2000;10(1):85-97.",
    "Cummings ML. Automation bias in intelligent time critical decision support systems. AIAA "
    "Intelligent Systems Technical Conference. 2004.",
    "Turpin M, Michael J, Perez E, Bowman SR. Language models don't always say what they think: "
    "unfaithful explanations in chain-of-thought prompting. Advances in Neural Information "
    "Processing Systems 36. 2023.",
    "Kapoor S, Narayanan A. Leakage and the reproducibility crisis in machine-learning-based "
    "science. Patterns. 2023;4(9):100804.",
]
for i, ref in enumerate(refs, 1):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.space_after = Pt(3)
    p.paragraph_format.line_spacing = 1.15
    p.paragraph_format.left_indent = Cm(0.75)
    p.paragraph_format.first_line_indent = Cm(-0.75)
    r = p.add_run(f"[{i}] {ref}")
    _f(r, 9.5)

doc.save(OUT)
print("saved:", OUT, os.path.getsize(OUT))
