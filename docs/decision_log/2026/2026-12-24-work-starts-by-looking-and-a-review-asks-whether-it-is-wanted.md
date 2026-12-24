# 2026-12-24: Work Starts By Looking, And A Review Asks Whether It Is Wanted

Status: Accepted

Sixteen of twenty-four queued pull requests were closed unmerged in December,
each already finished and reviewed before anyone had asked whether it was
wanted. Work now starts with the cheapest thing that can answer that question,
and nothing is prepared for shipping until the maintainer has said they want
it and what for. A pull request then opens with why it is wanted, and its
reviewer checks that before checking the code. The depth of the design, the
record and the review is matched to what a mistake would cost.

Decision: three rules, ruled by the maintainer on 2026-12-24. The author's
half is in [AGENTS.md](../../../AGENTS.md#workflow), under Workflow and
[Initial proposal review posture](../../../AGENTS.md#initial-proposal-review-posture).
The reviewer's half, with the questions an opening answer covers, is in the
agents' shared workflow protocol, which is not in this repository.

- **Look first.** Only a measurement, a throwaway experiment, a mockup or a
  prototype is made until the maintainer has said they want something and
  what it is for. A request to see something built is not a decision that it
  ships, and neither is an audit finding or a Backlog entry.
- **A review starts with "do we want this, and why?"** The reviewer gives the
  strongest case for leaving the app alone and says why it wins or loses.
- **Proportion.** "Match the depth of the design, durable record and review to
  the consequence of being wrong." It is judgment, with no new lane or
  checkpoint.

What was measured (#459 to #482, counted on 2026-12-23): 8 merged and 16
closed. The 16 added 7,886 lines, 1,476 of them app code, and drew 27 signed
reviews. They began as requests to see something built (5), proposals reviewed
before the maintainer had seen a mockup (3), audit findings and the fixes they
bred (6) and Backlog items (2). The 13 pull requests opened while the queue
was being cleared, with the maintainer present, all merged. Proportion has its
own example: #493 removed two CSS limits with 7 lines of app code, a 101-line
decision entry and two reviews.

What stays as it was: a proposal is still how the other agents' opinions are
gathered, the direction checkpoint after the first review wave still runs, and
the maintainer still ratifies the finished proposal. Something the maintainer
asked for directly, with its purpose, still goes straight to a pull request.

Considered and not adopted: keeping proposals for what is hard to undo
(withdrawn, since the median merged proposal takes 17 hours from open to
merge), and dropping the direction checkpoint once the purpose is agreed
early.
