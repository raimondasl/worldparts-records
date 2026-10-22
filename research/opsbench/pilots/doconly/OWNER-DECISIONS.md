# Two decisions for the documented-only reading

**Date:** 2026-10-15. **For:** the owner. **Detail:** `design-v3.md` §7 (decisions), §4.6 (costs), §2.5 (the pump speed). Nothing has been run.

**Background.** The labeller looks for a second explanation of a task's data: one that fits as well as the official answer but is graded differently. If one exists, the task is unfair. "Documented-only" means that only explanations agreeing with the task's own documents count. Some quantities are not pinned down by the documents, and these two decisions say how we treat them.

D1 is the main example. Its simulation ran the pump on 48 Hz power although the documents say 50 Hz. We make two claims about D1:
- **Claim 1:** the simulation broke its own documents. This holds under every option below.
- **Claim 2:** a wrong answer fits D1's data as well as the right one.

CPU costs are given as expected / worst case. The plan allows 6 CPU-hours.

## Decision A: quantities the documents leave open

**What it is.** The documents leave several quantities open: pipe roughness, the losses in fittings, the shape of the pump curve away from its one tested point, and sensor drift. No published source gives a range for any of them. So we use boxes of our own, and several of these boxes were copied or derived from the simulator's hidden settings.

**Why it matters.** A box that is too narrow can only hide second explanations; it can never invent one. So every second explanation we report is safe. But a claim that "no second explanation exists" is only as good as the boxes.

| Option | What the paper says | Cost |
|---|---|---|
| **(a) Keep our boxes and say so (recommended)** | Every second explanation is allowed by the documents. Each "none exists" claim is marked as limited by our boxes. Two draws are re-checked with the widest sensible boxes, and D1 with design values read as exact. D1: claim 1 holds; claim 2 depends on Decision B | as planned: 5.3 / 7.8 |
| (b) Read design values as exact | The true plant falls outside the documented worlds on every draw, and D1's known second explanation no longer qualifies | every draw rerun (stages A–C took 8.7 in all) |
| (c) Widest sensible boxes as the main reading | More second explanations, even on fault-free draws. A reviewer can say we used implausible plants | every "none exists" claim rerun |

**Recommendation: (a).** It invents nothing and states honestly what we can and cannot claim.

## Decision B: how fast a mains-powered pump may turn

**What it is.** D1's motor is plugged straight into the grid, so its speed depends on two things.
- **The grid frequency** (nominally 50 Hz). Two public sources describe it:
  - the supply-quality standard EN 50160: within ±0.5 Hz for 99.5 % of a year;
  - the European grid code: operators keep it within ±0.05 Hz. Held more than 0.1 Hz off for over 5 minutes is the "alert" state; more than 0.2 Hz off is the "emergency" state.
- **The motor's "slip".** A motor turns slightly slower than the grid's rhythm, by an amount printed on its nameplate. The motor standard allows ±20 % on that amount. The documents do not say the printed value is guaranteed.

**Why it matters.** D1's known second explanation needs the pump about 0.45 % faster than nominal. That is allowed within ±0.5 Hz. Within ±0.05 Hz, no one knows yet; one D1 run (1.2 / 1.5 CPU-hours) settles it.

| Option | D1, claim 2 | Other draws | Cost |
|---|---|---|---|
| **(a)(i) Strict reading for second explanations, loose reading for "none exists" claims (recommended)**. Strict means ±0.05 Hz and the printed slip; loose means ±0.5 Hz and ±20 % slip | open until the D1 run; the nearest known candidate is 0.08 Hz short | six earlier pilot draws (M1) and two near-ties keep their second explanations only under the loose standard, unless rerun | 5.3 / 7.8; with reruns 9.2 / 13.3. AV-min gains a third verdict, "depends on the standard", and must fit each mains-powered task twice |
| (a)(ii) As (a)(i), but second explanations may use the ±20 % slip | open; the nearest candidate is 0.003 Hz short | five M1 draws and one near-tie lose, unless rerun | 5.3 / 7.8; with reruns 8.8 / 12.8; AV-min as above |
| (b) EN 50160 throughout | holds now. But it needs the grid held for two days in the alert state (with the slip tolerance) or the emergency state (printed slip), which a reviewer can attack | nothing lost | 5.3 / 7.8 |
| (c) Grid code throughout | as (a) | a draw whose second explanation exists only under EN 50160 is reported as having none | as (a); no third AV-min verdict |

**Recommendation: (a)(i).**
- Every headline then holds under both standards and both slip readings. This rests on two simplifications we state: one constant frequency offset per record, and the ±0.5 Hz band applied also to the 36-hour station records.
- It treats the slip the same way we already treat motor efficiency.
- The price is that D1's claim 2 is less likely to survive, and some earlier results are reported "EN 50160 only".

**On the reruns** (3.9 / 5.5 CPU-hours), my suggestion: do not buy them now. Report those draws as "EN 50160 only", and decide after the D1 run. If D1's claim 2 fails at the strict reading, the paper's framing changes anyway.

## Defaults worth a glance (no decision needed)

- **Default 24:** the documented reading replaces "wide" in the rule that decides D1's claim 2.
- **Default 17:** the ±0.5 Hz band applies even to the 36-hour station records.
- **Default 28:** on pumps with drives and on multi-pump stations, "none exists" claims carried over from earlier runs assume the printed slip. Checking them costs 0.45 / 1.0 CPU-hours (optional).

## The owner's answer (2026-10-15)

"#94 merged, go with your recommendations." So:
- **Decision A: (a).** Our boxes stay. Every "none exists" claim they could bind is reported as censored. The widest-box runs on k10022 clean and k13064, and D1 with design values read as exact, are in the run set.
- **Decision B: (a)(i).**
  - Second answers count within the grid code's ±0.05 Hz, with the slip at print.
  - Claims that none exists must hold within EN 50160's ±0.5 Hz, with the slip anywhere in IEC 60034-1's ±20 % (±30 % below 1 kW).
- **The reruns (3.9 / 5.5 CPU-hours) are not bought now.** The six M1 draws, k13006's tie and k10022 clean's tie are reported "EN 50160 only", and the question is revisited after the D1 run.
- **Defaults 1–29 stand as written** (design §7), including Default 24 (the documented setting replaces wide in the claim rule).
- **The optional items of design §4.5 are not in the run set:** D1's full search at the EN 50160 band, the slip refits and the grid-code-band reruns.

The predictions are in `../LABELLER-DOCONLY-PREDICTIONS-2026-10-15.md`, frozen before any run of the new code.
