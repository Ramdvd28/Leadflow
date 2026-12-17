# Scoring a services enquiry

The sales team can spend time on a consultation when the work fits, there is funding and the buyer wants to move soon. The score orders attention. It does not estimate close probability.

|Verified evidence|Points|Why it matters|
|---|---:|---|
|Supported service in the message|4|A project the team can deliver is essential.|
|At least INR 50,000 or USD 1,000|3|A pilot threshold for funding discovery and implementation. These are independent market assumptions, never customer quotes.|
|Explicit urgency or delivery within 30 days|2|A short window increases the cost of waiting.|
|Owner, founder, co-founder, CEO, director or decision maker|1|Direct access can shorten approval.|

**Hot** requires 9–10 points and service fit. Offer available fictional Google Meet codes. A qualified project can reach nine without a title, which protects recall when buyers omit their roles.

**Warm** requires service fit and 4–8 points. Ask up to two questions in order of budget, timing and authority. An unspecified currency earns no funding points. A vague future month earns no urgency points. Silence earns nothing.

**Cold** covers poor fit and missing service evidence. Park explicit poor fits. Send uncertain cases to sales. A Cold safety placeholder prevents promotional routing while preserving a required label.

**Overrides** take priority. Stop requests suppress all outreach. Complaints, abuse, legal threats, injection signals and human requests go to review. Unresolved funding or timing, missing contact and failures hold automation. At most two outreach messages are allowed. A Hot buyer selecting an available code after an invitation may receive one additional simulated confirmation. Free-form preferences go to sales. Exact dates alone earn no urgency points without a supported relative urgency phrase.

## Confidence and sales corrections

Rules start at 0.92 for Hot, 0.75 for Warm and 0.95 for poor fit. For Qwen v2, 40 original calibration examples supply per-group counts in calibration.json. The smoothed estimate is (correct + 1) / (eligible + 2). It estimates agreement with synthetic labels, not purchase probability. Missing fit stays at 0.35 and blocked inputs at 0.10 as policy holds.

For eligible scores, six prior observations anchor the estimate. Each other reviewed identity in the same group adds one vote for whether the original label matched the reviewed score. The new confidence is (6 × prior + agreements) / (6 + reviews). Only the latest assessment per identity counts. Below 0.60 a human takes over. Safety holds cannot be promoted. A Won or Lost outcome is stored separately from correctness because a qualified buyer can still decline.
