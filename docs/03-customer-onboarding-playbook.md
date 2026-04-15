# Speed to Lead -- Customer Onboarding Playbook

## Overview

This document walks through every step needed to set up Speed to Lead for a new customer. A typical onboarding takes 20-30 minutes using the admin dashboard.

---

## Pre-Onboarding Checklist

Gather this information from the customer before starting:

| Item | Required? | Notes |
|------|-----------|-------|
| Business name | Yes | Display name used in emails |
| Timezone | Yes | For timestamp display (e.g., US/Eastern, US/Pacific, UTC) |
| Form tool or website URL | Yes | Where leads will come from |
| Form field names | Yes | Exact field names their form sends (inspect webhook payload) |
| Email provider preference | Yes | Resend (default), SendGrid, or their own SMTP |
| Email provider credentials | Yes | API key or SMTP host/port/username/password |
| Sender email address | Yes | Must be from a verified domain |
| Sender display name | Yes | e.g., "Acme Sales Team" |
| Team members | Yes | Name + email for each person who should receive leads |
| Team member roles | Recommended | closer, sdr, manager -- for routing |
| Routing preference | Recommended | Round-robin (equal distribution) or threshold (by score) |
| Score threshold preferences | Optional | Custom hot/warm/cold cutoffs (defaults: 75/45/20) |
| BANT weight preferences | Optional | Custom dimension weights (defaults work for most B2B) |
| CRM webhook URL | Optional | If they want leads pushed to HubSpot, Salesforce, etc. |
| Custom email tone/content | Optional | Brand voice, specific CTAs, resources to link |

---

## Step-by-Step Setup

### Step 1: Create the Business

Run the seed script with the customer's details, or create via the database directly.

```bash
# Generate an API key
uv run python scripts/generate_api_key.py stl_live_

# Output:
# Generated API key: stl_live_aBcDeFgH...
# Prefix:            stl_live_aBcD
# SHA-256 hash:      a1b2c3d4e5f6...
```

Create the business record in the database (or adapt `seed_demo.py`):

```python
Business(
    name="Customer Name",
    slug="customer-slug",       # URL-safe, lowercase, unique
    api_key=generated_key,
    api_key_prefix=key[:12],
    api_key_hash=sha256_hash,
    email_provider="resend",    # or "sendgrid" or "smtp"
    email_config={},            # filled in Step 4
    timezone="US/Eastern",
)
```

Run the migration and seed:
```bash
uv run alembic upgrade head
uv run python scripts/seed_demo.py   # or custom seed script
```

**Save the API key** -- give it to the customer and store it securely. It cannot be retrieved after creation (only the prefix and hash are stored).

### Step 2: Configure Field Mapping

Every form tool sends data with different field names. You need to map them.

**How to discover field names:**

1. Set up the webhook URL on the customer's form: `https://your-api-url/api/v1/leads/webhook`
2. Add the `X-API-Key` header to the webhook configuration
3. Submit a test form entry
4. Check the `raw_payload` in the lead record to see exact field names

**Common mappings by form tool:**

| Form Tool | email | first_name | last_name | phone | company | job_title | message |
|-----------|-------|------------|-----------|-------|---------|-----------|---------|
| WordPress CF7 | your-email | your-name | -- | your-phone | your-company | -- | your-message |
| Gravity Forms | input_3 | input_1 | input_2 | input_5 | input_4 | input_6 | input_7 |
| Typeform | email | first_name | last_name | phone | company | -- | message |
| JotForm | q3_email | q1_firstName | q2_lastName | q5_phone | q4_company | q6_jobTitle | q7_message |
| Tally | email | firstName | lastName | phone | company | jobTitle | message |
| HubSpot Forms | email | firstname | lastname | phone | company | jobtitle | message |
| Custom HTML | (developer-defined) | | | | | | |

**Update the field mapping** via Settings tab or API:

```json
{
  "email": ["your-email", "email", "Email"],
  "first_name": ["your-name", "firstName", "first_name"],
  "last_name": ["lastName", "last_name", "surname"],
  "phone": ["your-phone", "phone", "tel"],
  "company": ["your-company", "company", "company_name"],
  "job_title": ["title", "job_title", "jobTitle"],
  "message": ["your-message", "message", "inquiry", "comments"]
}
```

The system checks aliases left-to-right and uses the first match. Put the customer's specific field name first.

### Step 3: Add Team Members

Via the Team Members tab or API:

For each team member, provide:
- **Name**: Full name (displayed in notifications)
- **Email**: Where they receive lead notifications
- **Role**: `closer`, `sdr`, or `manager`
- **Score range** (for threshold routing):
  - Closer: min=75, max=100
  - SDR: min=45, max=74
  - Junior: min=0, max=44

**Typical configurations:**

| Team Size | Setup |
|-----------|-------|
| 1 person | One member with range 0-100, round-robin (default) |
| 2 people | One closer (75-100) + one SDR (0-74), threshold routing |
| 3+ people | Closers for hot, SDRs for warm, junior for cold, threshold routing |
| Equal team | All members with 0-100 range, round-robin routing |

### Step 4: Configure Email Provider

Via the Email Config tab:

**Resend (recommended for simplicity):**
1. Customer creates account at resend.com
2. Verifies their sending domain (DNS records)
3. Generates an API key
4. Enter the API key in Email Config
5. Set from_email to an address on their verified domain

**SendGrid:**
1. Customer creates SendGrid account
2. Completes sender identity verification
3. Generates an API key with Mail Send permissions
4. Enter the API key in Email Config
5. Set from_email to verified sender address

**SMTP (for customers with their own mail server):**
1. Get SMTP host, port, username, password from customer
2. Enter all fields in Email Config
3. Typical: host=smtp.gmail.com, port=587, use_tls=true
4. For Gmail: customer must create an App Password (not their regular password)

**Test the configuration:** Use the "Send Test Email" button in Email Config. If it fails, check:
- API key is correct and has send permissions
- Domain is verified with the provider
- From email matches the verified domain
- SMTP credentials are correct and the port is not blocked

### Step 5: Customize Scoring (Optional)

Most customers can use the defaults. Customize when:

**Industry-specific adjustments:**

| Industry | Suggested Weight Changes |
|----------|------------------------|
| Enterprise SaaS | Authority: 0.30 (decision-makers matter most) |
| E-commerce/DTC | Need: 0.35, Authority: 0.15 (individuals buy directly) |
| Professional Services | Budget: 0.30 (project budgets vary widely) |
| Startups/SMB | Timeline: 0.30 (fast movers = best leads) |

**Threshold adjustments:**

| Scenario | Hot | Warm | Cold |
|----------|-----|------|------|
| Default | 75 | 45 | 20 |
| High volume (too many hot) | 85 | 55 | 30 |
| Low volume (too few hot) | 65 | 35 | 15 |
| Very selective | 90 | 70 | 40 |

### Step 6: Customize Email Templates (Optional)

The default templates work for most B2B businesses. Customize when:
- Customer has specific brand voice requirements
- Customer wants specific CTAs (book a demo link, case study, etc.)
- Customer's product/service needs specific positioning
- Customer wants to mention specific resources or next steps

**Key customization points:**

| Template | What to Customize |
|----------|------------------|
| Auto-Response (Hot) | CTA (scheduling link), specific capabilities to highlight |
| Auto-Response (Warm) | Resource to offer (whitepaper, case study, blog post) |
| Auto-Response (Cold) | Resource link, general value proposition |
| Team Notification | Recommended actions specific to their sales process |

**Available template variables:**
```
{{ lead.first_name }}    {{ lead.last_name }}     {{ lead.email }}
{{ lead.company }}       {{ lead.job_title }}      {{ lead.message }}
{{ lead.phone }}
{{ score.composite_score }}    {{ score.qualification_result }}
{{ score.budget_score }}       {{ score.authority_score }}
{{ score.need_score }}         {{ score.timeline_score }}
{{ score.ai_reasoning }}
{{ business.name }}
{{ team_member.name }}         {{ team_member.email }}
```

### Step 7: Configure Form Webhook

Set up the customer's form tool to send data to Speed to Lead:

**Webhook URL:** `https://your-api-domain/api/v1/leads/webhook`

**Required headers:**
```
Content-Type: application/json
X-API-Key: stl_live_<customer_key>
```

**Form tool-specific instructions:**

| Form Tool | How to Add Webhook |
|-----------|-------------------|
| WordPress CF7 | Install "CF7 to Webhook" plugin, paste URL + headers |
| Gravity Forms | Settings > Confirmations > Webhook, add URL + headers |
| Typeform | Connect > Webhooks > Add webhook URL |
| JotForm | Settings > Integrations > Webhooks |
| Tally | Integrations > Webhooks > Add endpoint |
| HubSpot Forms | Workflows > Trigger on form submit > Send webhook |
| Zapier | Trigger: form submit, Action: Webhook POST |
| Custom Code | `fetch(url, { method: 'POST', headers: {...}, body: JSON.stringify(formData) })` |

### Step 8: Test End-to-End

1. Go to the **Test Form** tab in the dashboard
2. Fill in all fields with realistic data
3. Submit the form
4. Wait 10-15 seconds
5. Go to the **Leads** tab
6. Find the test lead and verify:
   - Score makes sense for the data you submitted
   - Qualification tier is correct
   - Team member assignment is correct
   - Check the assigned team member's inbox for the notification email
   - Check the test lead's email for the auto-response

**Test multiple scenarios:**

| Test Case | What to Submit | Expected Result |
|-----------|---------------|----------------|
| Hot lead | VP title, budget mention, urgent timeline, detailed message | Score >= 75, Hot tier |
| Warm lead | Manager title, general interest, moderate message | Score 45-74, Warm tier |
| Cold lead | No title, no company, short "tell me more" message | Score 20-44, Cold tier |
| Spam | No message, no details, gibberish | Score < 20, Disqualified |

### Step 9: Configure CRM Webhook (Optional)

If the customer wants leads pushed to their CRM:

1. Go to **Settings** tab
2. Enter the CRM webhook URL
3. Test with a sample lead

**CRM-specific webhook URLs:**

| CRM | Webhook Setup |
|-----|--------------|
| HubSpot | Create workflow with webhook trigger, use HubSpot API URL |
| Salesforce | Use Web-to-Lead URL or custom Apex endpoint |
| Pipedrive | Use Pipedrive API endpoint for person/deal creation |
| Zapier | Use Zapier webhook URL as intermediary |
| Make (Integromat) | Use Make webhook URL as intermediary |

The webhook payload includes full lead data, all scores, qualification tier, and AI reasoning.

### Step 10: Go Live

1. Verify all test scenarios pass
2. Switch the form tool's webhook from test to production
3. Monitor the Leads tab for the first few real leads
4. Confirm team members are receiving notifications
5. Confirm leads are receiving auto-responses
6. Check that auto-responses are not landing in spam

---

## Things to Watch For

### Common Issues

| Issue | Cause | Fix |
|-------|-------|-----|
| Leads coming in with no name/company | Form fields not mapped correctly | Check raw_payload, update field_mapping |
| All leads scoring very low | Form doesn't collect enough info | Add more fields or lower thresholds |
| All leads scoring very high | Thresholds too low for their volume | Raise hot threshold to 80-85 |
| Emails going to spam | Domain not verified or bad reputation | Verify domain DNS, check email content |
| No team notifications | Team member email incorrect or inactive | Check team member config in dashboard |
| "Rate limit exceeded" errors | Too many webhook calls per minute | Normal for high-traffic sites -- limit is 100/min |
| 404 on webhook | Wrong URL or API key | Double-check URL path and X-API-Key header |
| 401 on webhook | Invalid API key | Verify the key matches what was generated |

### Red Flags in Scoring

| Pattern | What It Means | Action |
|---------|--------------|--------|
| Consistent 15 authority score | Nobody is providing job titles | Make job title field required on form |
| Zero timeline scores | Messages don't mention timelines | This is normal -- AI adjustment compensates |
| Very high completeness but low composite | Form fields present but message is empty | Make message field required or lower weights |
| AI adjustment always 0 | OpenAI API key not set or failing | Check OPENAI_API_KEY in environment |

### Ongoing Maintenance

| Task | Frequency | How |
|------|-----------|-----|
| Review scoring accuracy | Weekly (first month) | Compare AI scores against sales team judgment |
| Adjust thresholds | Monthly | If too many/few leads in each tier |
| Update templates | As needed | When business messaging or CTAs change |
| Rotate API key | Quarterly | Generate new key, update form webhook |
| Check email deliverability | Monthly | Verify emails not going to spam |
| Export leads for analysis | Monthly | CSV export from Leads tab or API |
| Review audit logs | As needed | For troubleshooting or compliance |

---

## Multiple Customer Scenarios

### Scenario: Customer Has Multiple Brands

Create a separate business for each brand. Each gets its own:
- API key
- Scoring config
- Email templates
- Team members
- Field mapping

Leads are completely isolated between businesses.

### Scenario: Customer Uses Multiple Form Tools

All forms point to the same webhook URL with the same API key. Update the field_mapping to include aliases for all form tools:

```json
{
  "email": ["email", "your-email", "input_3", "q3_email"],
  "first_name": ["firstName", "your-name", "input_1", "q1_firstName"]
}
```

### Scenario: Customer Wants Different Responses by Product

Create separate templates for each product/service line. Use the message content to determine which template applies (requires template logic customization).

Alternatively: Set up separate businesses per product line, each with a different webhook URL/API key on the corresponding product page.

### Scenario: Customer Has a Large Sales Team (10+)

- Use threshold-based routing to split by experience level
- Set up 2-3 score ranges (hot to closers, warm to SDRs, cold to junior)
- Within each range, the system uses round-robin for fair distribution
- Monitor assignment counts in Team Members tab

### Scenario: Customer Wants to Forward Emails, Not Use Forms

The webhook accepts any JSON payload. Set up email forwarding to parse inbound emails into JSON and POST to the webhook. Common approaches:
- Zapier: Email trigger -> JSON formatter -> Webhook POST
- Make: Email trigger -> HTTP module
- Custom: Email parser service that extracts fields and POSTs

### Scenario: Non-English Customer

The AI scoring and email generation work in any language supported by GPT-4. Customize the prompt templates to specify the language:

```
System: You are a professional sales assistant for {{ business.name }}.
Write the email in Spanish. Keep it professional and under 200 words.
```

---

## Quick Reference Card

```
API Webhook URL:    https://your-domain/api/v1/leads/webhook
Dashboard URL:      https://your-domain:8501
API Docs:           https://your-domain/docs

Required Header:    X-API-Key: stl_live_<key>
Content-Type:       application/json

Default Thresholds: Hot >= 75, Warm >= 45, Cold >= 20
Default Weights:    Budget=0.20, Authority=0.25, Need=0.30, Timeline=0.25
Rate Limit:         100 requests per minute per API key

Test Command:
curl -X POST https://your-domain/api/v1/leads/webhook \
  -H "Content-Type: application/json" \
  -H "X-API-Key: stl_live_<key>" \
  -d '{"email":"test@example.com","firstName":"Test","lastName":"User","company":"Test Co","title":"Manager","message":"I need help with X"}'
```
