# Speed to Lead -- User Training Guide

## What is Speed to Lead?

Speed to Lead is an automated system that handles your inbound leads the moment they come in. When someone fills out a contact form on your website, the system:

1. **Captures** their information instantly
2. **Scores** them on how likely they are to buy (0-100)
3. **Categorizes** them as Hot, Warm, Cold, or Disqualified
4. **Sends** them a personalized email response within seconds
5. **Notifies** the right person on your sales team with a full briefing

Research shows that responding within 5 minutes increases your chances of making contact by 10x. Speed to Lead does it in under 10 seconds.

---

## The Dashboard

When you log in to the dashboard, you will see seven tabs across the top:

| Tab | What It Does |
|-----|-------------|
| **Leads** | View all your incoming leads, their scores, and status |
| **Scoring Config** | Adjust how leads are scored (advanced) |
| **Prompt Templates** | Customize the AI-generated email content |
| **Team Members** | Manage who receives lead notifications |
| **Email Config** | Set up your email sending service |
| **Settings** | Business name, timezone, form field mapping |
| **Test Form** | Submit a test lead to see the system in action |

---

## Understanding Lead Scores

Every lead receives a **Composite Score** from 0 to 100. This score is made up of four dimensions, each measuring a different buying signal.

### The Four BANT Dimensions

**B -- Budget (How much can they spend?)**

The system looks for signals that the person has money to spend:
- Did they mention budget, pricing, or cost in their message?
- Did they provide a company name? (company = more budget than individual)
- Do they have a senior job title? (senior people control budgets)

*Example:* "We have budget approved for this quarter" scores much higher than "Just browsing your website."

**A -- Authority (Can they make the decision?)**

The system checks the person's job title to estimate their decision-making power:

| Title Level | Score | Examples |
|-------------|-------|---------|
| C-Suite/Founder | 90 | CEO, CTO, CFO, Founder, Owner, President |
| VP/Director | 70 | VP of Sales, Director of Marketing, Head of IT |
| Manager | 50 | Marketing Manager, Team Lead, Senior Engineer |
| Individual | 30 | Coordinator, Specialist, Analyst |
| No title given | 15 | Unknown -- could be anyone |

*Example:* A VP of Operations (score 70) is more likely to sign a contract than a Marketing Coordinator (score 30).

**N -- Need (How specific is their problem?)**

The system analyzes their message for buying signals:
- Did they write a message at all? (+20 points)
- Is the message detailed? Longer = more specific need
- Did they mention a specific problem they are trying to solve?
- Did they mention their current solution? (switching = strong signal)
- Did they provide a phone number? (willing to talk = serious)

*Example:* "We need to replace our current CRM before Q3 because it lacks customization" scores much higher than "Tell me more."

**T -- Timeline (How soon do they want to buy?)**

The system looks for urgency signals:

| Signal | Points | What It Means |
|--------|--------|--------------|
| "ASAP" / "immediately" / "urgent" | 30 | Ready to buy now |
| "This quarter" / "next month" | 25 | Active buying timeline |
| "This year" | 15 | Planning stage |
| "Exploring" / "researching" | 10 | Early stage |
| Requested a demo | 20 | Active evaluation |
| Requested pricing | 15 | Comparing options |
| Provided phone number | 10 | Willing to engage |

*Example:* "We need this implemented before Q3" is much stronger than "We might look at this next year."

### Completeness Bonus (0-10 points)

Extra points for providing complete information:

| Field | Points |
|-------|--------|
| First name | +1 |
| Last name | +1 |
| Phone number | +2 |
| Company name | +2 |
| Job title | +2 |
| Message | +2 |

A lead who fills out every field gets 10 bonus points. Someone who only provides an email gets 0 bonus points.

### AI Adjustment (-20 to +20 points)

After the rule-based scoring, an AI model reviews the lead and makes a final adjustment:
- It reads the full message looking for signals the rules might miss
- It can add up to 20 points or subtract up to 20 points
- It provides a written explanation of its reasoning

*Example AI reasoning:* "Strong buying signals: explicit budget approval, specific timeline (Q3), named current solution (Salesforce), clear pain point (customizability). Decision-maker title (VP). Adjusting +12."

### The Final Score

```
Final Score = Budget + Authority + Need + Timeline (weighted average)
            + Completeness Bonus
            + AI Adjustment
            = 0 to 100
```

---

## Qualification Tiers

Based on the final score, each lead is categorized:

| Tier | Score Range | What It Means | What Happens |
|------|------------|---------------|-------------|
| **HOT** | 75-100 | High intent, ready to buy | Priority response + senior team member notified |
| **WARM** | 45-74 | Interested, needs nurturing | Helpful response + SDR notified |
| **COLD** | 20-44 | Low interest, early stage | Brief acknowledgment + junior rep notified |
| **DISQUALIFIED** | 0-19 | Not a real lead | Logged only, no email sent |

### What Each Tier Email Looks Like

**Hot leads** receive an enthusiastic, personalized email referencing their specific needs, with a clear call-to-action to schedule a call.

**Warm leads** receive a helpful, informative email offering resources and asking a thoughtful question about their needs.

**Cold leads** receive a brief, friendly acknowledgment thanking them for reaching out, with a link to a useful resource.

**Disqualified leads** (spam, students, competitors) receive no email.

---

## Reading the Lead Detail View

When you click on a lead in the Leads tab, you see:

### Contact Information
- Name, email, phone, company, job title
- The original message they submitted
- When the lead came in

### Score Breakdown
A horizontal bar chart showing each BANT dimension:
- Each bar represents one dimension (0-100)
- Longer bars = stronger signal in that area
- The composite score is shown at the top

### AI Analysis
The AI's written explanation of why it adjusted the score. Read this to understand what the AI detected that the rules could not.

### Assignment
Which team member was assigned this lead and when.

### Email History
What emails were sent (auto-response and/or team notification) and whether they were delivered successfully.

---

## How Leads Get Routed

The system can route leads to your team in two ways:

### Round-Robin (Default)
Leads are distributed evenly. If you have three team members (Alice, Bob, Carol), leads go: Alice, Bob, Carol, Alice, Bob, Carol...

This ensures everyone gets an equal share.

### Threshold-Based
Leads go to specific people based on score:

| Score Range | Goes To | Why |
|------------|---------|-----|
| 75-100 (Hot) | Senior closer | These leads are ready to buy -- you want your best person on them |
| 45-74 (Warm) | SDR | These need qualifying -- a skilled SDR can nurture them |
| 20-44 (Cold) | Junior rep | Low priority, but still worth a follow-up |
| 0-19 | Nobody | Not worth anyone's time |

---

## Tips for Getting the Most Value

### 1. Check Hot Leads Immediately
Even though the system sends an auto-response, Hot leads expect a human follow-up quickly. Aim to call or email within 15 minutes.

### 2. Read the AI Reasoning
The AI reasoning field often catches things you would miss at a glance. It might flag a competitor inquiry, detect a student doing research, or notice a very specific pain point.

### 3. Watch Your Scoring Trends
If too many leads are scoring as "Cold" or "Disqualified," your thresholds might be too high, or your form might not be collecting enough information. Consider:
- Adding more fields to your form (company, title, message)
- Lowering your qualification thresholds
- Adjusting BANT weights for your industry

### 4. Customize Email Templates
The default templates work well, but customizing them for your business makes responses feel more authentic. Include your company's value propositions, relevant case studies, or specific next steps.

### 5. Use the Test Form
Before going live, submit several test leads through the Test Form tab with different levels of detail. Verify the scores make sense for your business.

---

## Common Questions

**Q: A lead got a low score but they are actually a great prospect. Why?**

Usually because they did not provide enough information. If someone submits only an email and no message, the system has very little to work with. Consider making more form fields required, or adjust your scoring weights.

**Q: Can I change how the scoring works?**

Yes. The Scoring Config tab lets you adjust the weight of each BANT dimension and the qualification thresholds. For example, if you sell to small businesses where budget is less important, lower the Budget weight and increase Need.

**Q: What happens if the email fails to send?**

The system retries up to 3 times with increasing delays. If all attempts fail, the failure is logged in the email history and the audit log. The lead is still scored and routed -- only the email is affected.

**Q: Can I see what email was sent to a lead?**

Yes. In the lead detail view, the email history section shows the type, timestamp, and delivery status of each email. The full email content is stored in the system logs.

**Q: How do I know the AI is scoring correctly?**

Read the AI reasoning for several leads and compare with your own judgment. If you consistently disagree with the AI, adjust the prompt templates in the Prompt Templates tab to better reflect your business's criteria.
