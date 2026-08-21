# Feedback Engine

Documents every feedback category and rule in
`app/ai/assessment/feedback_rules.py` and `assessment_engine.py`'s
state-based messages.

## Categories (Phase 10)

| Category | When used |
|---|---|
| `HAND_POSITION` | Fallback for a deviation whose finger can't be mapped to a specific category. |
| `HAND_ORIENTATION` | Reserved for future orientation-specific feedback - not currently emitted (see `docs/sign_accuracy_assessment.md` §9 on why orientation scoring stays conservative today). |
| `THUMB_POSITION` | Thumb joint-angle or thumb-to-palm-distance deviations. |
| `INDEX_FINGER` / `MIDDLE_FINGER` / `RING_FINGER` / `LITTLE_FINGER` | Joint-angle deviations for that specific finger. |
| `FINGER_SPACING` | Fingertip-distance or overall finger-spread deviations. |
| `GESTURE_STABILITY` | Used by the `UNSTABLE` state message (not a deviation-based category). |
| `CAMERA_POSITION` | Used by `PARTIAL_HAND`/`NO_PERSON`/`MULTIPLE_PEOPLE` state messages. |
| `CONFIDENCE` | Used by the `LOW_CONFIDENCE` state message. |
| `GENERAL` | Fallback for a deviation type not covered by a more specific rule. |

## Deviation -> message rules (`deviation_to_feedback`)

| Deviation feature pattern | Direction | Message pattern |
|---|---|---|
| `*_mcp_angle` / `*_dip_angle` | below_range (too curled) | "Try straightening the {finger} a bit more." |
| `*_mcp_angle` / `*_dip_angle` | above_range (too straight) | "Try curling the {finger} in a bit more." |
| `thumb_to_palm_distance` | above_range | "Bring your thumb a little closer to your palm." |
| `thumb_to_palm_distance` | below_range | "Move your thumb slightly away from your palm." |
| `dist_*` / `finger_spread` | below_range | "Spread your {fingers} a little further apart." |
| `dist_*` / `finger_spread` | above_range | "Keep your {fingers} a little closer together." |
| anything else | either | "Adjust your {finger} slightly to better match the expected shape." |

Every message names a specific finger/joint and a specific direction
of correction - never a bare "wrong gesture" (Phase 10's explicit
anti-pattern).

## Priority (Phase 11)

`build_feedback()`: deviations are already severity-sorted; at most
one message per category survives (the highest-severity one for that
category), and the result is capped at 1 `primary` + up to 2
`secondary`. A learner never sees more than 3 corrective items at once.

## State-based messages (`assessment_engine._feedback_for_state`)

The message shown depends on the STATE, not raw deviations directly -
this is what keeps `NO_HAND` from also showing a finger-position
correction (Phase 12):

| State | Message behavior |
|---|---|
| `NO_PERSON` | Fixed message: "No person detected..." |
| `MULTIPLE_PEOPLE` | Fixed message: "Multiple people detected..." |
| `NO_HAND` | Fixed message: "No hand detected..." |
| `PARTIAL_HAND` | Fixed message: "Your hand is partially out of frame..." |
| `UNSTABLE` | Fixed message: "Hold the gesture steady..." - never geometry feedback (input wasn't trusted enough yet). |
| `LOW_CONFIDENCE` | Fixed message reflecting uncertainty, NOT a precise correction (Phase 24). |
| `WRONG_GESTURE` | Leads with "The detected sign looks closer to '{predicted}' than '{expected}'" (Phase 23), THEN up to 2 geometry-based corrections for the expected sign, only if evidence supports them. |
| `CORRECT` | Fixed positive message, no secondary items (Phase 21: don't invent corrections when none exist). |
| `CORRECT_BUT_IMPROVABLE` | The top real deviation-based correction as primary, up to 2 more as secondary (Phase 22). |
