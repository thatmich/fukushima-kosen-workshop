"""Create a single editable presentation slide and printable instructor run sheet."""
from pathlib import Path
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
ROOT=Path(__file__).resolve().parents[1]
def main():
    ppt=Presentation();ppt.slide_width=Inches(13.333);ppt.slide_height=Inches(7.5)
    slide=ppt.slides.add_slide(ppt.slide_layouts[6]);slide.background.fill.solid();slide.background.fill.fore_color.rgb=RGBColor.from_string('101C2E')
    def text(x,y,w,h,value,size=24,color='FFFFFF'):
        box=slide.shapes.add_textbox(Inches(x),Inches(y),Inches(w),Inches(h))
        for i,line in enumerate(value.split('\n')):
            p=box.text_frame.paragraphs[0] if i==0 else box.text_frame.add_paragraph();p.text=line;p.font.name='Aptos';p.font.size=Pt(size);p.font.color.rgb=RGBColor.from_string(color)
        return box
    text(.55,.3,12,1,'Our fire detector  |  Team: [name]',34)
    text(.55,1.3,4,1,'Final team score',23,'9DADC6')
    text(.55,1.9,4,1.1,'[  ] / 100',46,'FFBB66')
    text(4.8,1.3,7.8,.6,'One failure we could not fix',23,'9DADC6')
    text(4.8,2,7.7,2.1,'[Paste an image or add its ID]\n[What did our detector predict?]\n[Why was it wrong?]',24)
    text(.55,4.35,12,.6,'With one more hour, we would…',25,'9DADC6')
    text(.55,5.1,12,1.2,'[One specific next experiment, and why]',28)
    text(.55,6.7,12,.4,'2 minutes • Each teammate explains one part • Be specific about the failure',16,'9DADC6')
    ppt.save(ROOT/'docs/presentation-template.pptx')
    html='''<!doctype html><html lang="en"><meta charset="utf-8"><title>Fire detector workshop — instructor run sheet</title><style>@page{size:A4;margin:13mm}body{font:11px/1.38 Arial;color:#172033}h1{font-size:23px;margin:0}h2{font-size:13px;margin:13px 0 4px}table{border-collapse:collapse;width:100%;margin-top:14px}td,th{text-align:left;vertical-align:top;border-bottom:1px solid #ccc;padding:8px 5px}td:first-child{width:65px;font-weight:bold}p{margin:7px 0}.tag{color:#aa4c00}</style>
<h1>Fire detector challenge</h1><p class="tag">90 minutes · Teams of 1–3 · One notebook per student · Final ranking: hidden scores</p>
<h2>Before students arrive</h2><p>Rehearse fresh CPU Colab (&lt;30 s target) against your public workshop URL. Project /?view=board. Prepare the website link/QR and slide copies. Students register on the site; no roster needed. Keep /admin, the password, labels, and hidden ZIP private.</p>
<table width="100%"><colgroup><col width="12%"><col width="50%"><col width="38%"></colgroup><tr><th width="12%">Time</th><th width="50%">Instructor</th><th width="38%">Students</th></tr>
<tr><td>0–10</td><td>Click Start in /admin at minute 0. Demonstrate submission, a false alarm, and one threshold change. Explain score and team median.</td><td>Register → download notebook → upload to Colab → Run all → paste personal details → submit.</td></tr>
<tr><td>10–35</td><td>Circulate. Ask “Which mistake costs you most?” Keep both leaderboard views available.</td><td>Experiment, inspect mistakes, compare ideas. Everyone runs their own copy.</td></tr>
<tr><td>~35</td><td>If nobody found the alternative, say “Did you read the whole notebook?”</td><td>Continue the same challenge.</td></tr>
<tr><td>35–60</td><td>At 55, remind students to save a working detector. Announce the code freeze and minute-65 submission deadline.</td><td>Choose the detector to take to new images.</td></tr>
<tr><td>60–65</td><td>“Stop changing code.” Click Reveal in /admin. State exact deadline. Help with hidden downloads and network retries.</td><td>Run <code>use_hidden_set()</code>, then <code>submit(NAME, TEAM)</code>. Prepare the slide.</td></tr>
<tr><td>65–90</td><td>After deadline, click Finalize. Show hidden rankings. Allow 2 minutes for slides. ≤7 teams: all, ~2 min each. ≥8: top 3 + 2–3 wildcards, ~2 min each. Discuss.</td><td>Final score · one unsolved failure · one more-hour experiment.</td></tr></table>
<h2>What to land</h2><p>Rules encode assumptions. Curated examples change similarity decisions. Combining evidence can reduce expensive false alarms. Ask why rankings shuffled and whether visible-answer memorization transferred. Bridge to multimodal sensing; DINOv3 itself is an image-only encoder.</p>
<h2>Fairness & recovery</h2><p>The team score is the median of its registered members (1–3); a registered member who has not submitted counts as zero. Solo and pair teams are allowed. The minute-60 code freeze is supervised. New submissions at/after the server deadline are rejected. A lost receipt can be retried with <code>send_pending()</code>. If the server fails, pause for everyone and announce a revised schedule. Boards refresh every 5 seconds; records survive server restarts.</p>
<h2>Presentation wildcards</h2><p>Choose an interesting false alarm, a team that improved together, or an unusual detector idea. Ask each teammate to explain one part. Keep the remaining time for the data/overfitting discussion.</p></html>'''
    (ROOT/'docs/run-of-show.html').write_text(html)
if __name__=='__main__':main()
