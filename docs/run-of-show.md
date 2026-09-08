# Fire detector challenge — 90-minute run-of-show

**Before the room opens:** Rehearse from a fresh CPU Colab runtime against the public workshop URL; aim for <30 seconds for Run all. Project the website at `/?view=board` and display the website link/QR. Students register there, download a configured notebook, and upload it to Colab. Seat teams of three; each person uses their own notebook and personal code. Keep `/admin` and its password off the projector. Prepare the editable presentation template for each team.

| Time | Instructor action | Students |
|---|---|---|
| 0–10 | Click Start visible scoring in `/admin`. Demonstrate one submission, one false alarm, and changing one threshold. Explain the heavy false-alarm cost and median team score. Confirm everyone gets a score. | Register; download notebook; upload to Colab; Run all; paste personal details; submit. |
| 10–35 | Circulate. Ask “Which mistake costs you most?” Switch the projected website between Individuals and Teams. Do not reveal the alternative section. | Experiment, compare failures, and help teammates understand changes. Each member submits their own work. |
| ~35 | If nobody has found the alternative section, give one public hint: “Did you read the whole notebook?” Otherwise give no unsolicited hint. | Keep improving the same detector. |
| 35–60 | Announce the minute-60 code freeze and minute-65 submission deadline. At 55, have every student save and submit their current detector. | Save a working version. Choose the detector to take to the new images. |
| 60–65 | Say “Stop changing your detector.” Click Reveal in `/admin`. State the server's exact deadline. Show the two hidden-set lines. Help with download/resubmit failures; use `send_pending()` for network retries. | Run `use_hidden_set()` then `submit(NAME, TEAM)` with the existing detector. Prepare the slide while others finish. |
| 65–90 | Click Finalize after the deadline. Project the hidden-based board. Discuss the ranking shuffle. Allow 2 minutes to fill the slide. ≤7 teams: every team gets ~2 minutes. ≥8 teams: top 3 plus 2–3 wildcards (interesting false alarm, strong collaboration, unusual idea), ~2 minutes each. Use remaining time for discussion. | Present final score, one failure, and what another hour would buy. |

**Three points to land:** Color rules encode human assumptions. Example selection changes what a model treats as similar. Combining evidence can reduce costly false alarms. These are images, not time sequences: a real recycling-line fire system needs a different operational evaluation.

**Discussion prompts:** What happened to a detector that memorized visible answers? Why did orange cones matter more than missed candles? Which example changed your results? How would a text description or another sensor help? Do not claim the shipped DINOv3 encoder is multimodal; use this as the bridge to the lecture's multimodal examples.

**Fairness and recovery:** Missing team members/submissions count as zero in three slots. Balance groups before starting; students self-register without a prepared roster. The minute-60 code freeze is an honor rule; predictions alone cannot prove frozen code. If the server fails, pause for everyone and announce a revised schedule. Do not score screenshots or change individual deadlines silently. With 40 students, two pairs and twelve trios leave one empty slot per pair; announce that scoring consequence or arrange full trios in advance. Records and deadlines survive restarts; New workshop archives the current session and starts fresh registration.
