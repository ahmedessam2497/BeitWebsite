# Website leads: how nothing gets lost

Applies to every form on both sites: NōMA Partner, NōMA waitlist, NōMA long-stay and
corporate enquiries (these still open WhatsApp too), Beit Partner, Beit Events and
Beit booking requests.

1. **Browser copy.** `sendLead()` gives the lead an ID and keeps a copy in the visitor's browser
   until our server confirms it is saved. If the visitor's connection drops, the copy is re-sent
   on their next page view.
2. **Saved on our server first.** `POST /api/lead` stores the lead in Upstash Redis (Vercel
   Storage), shared by both sites, *before* anything is sent to Google.
3. **Then the Google Sheet + email.** The server sends it to the Apps Script ("NoMA Website
   Leads"), which adds the row and emails the team. Only when the sheet replies "saved" is the
   lead marked as in the sheet.
4. **Automatic retry.** A lead that didn't reach the sheet stays "pending" and is re-sent:
   after every new lead, every 15 minutes (GitHub Action `lead-sync.yml`) and daily (Vercel cron).
5. **No duplicates.** The Apps Script skips a Lead ID that is already in the sheet, and sends
   the email for each ID only once.
6. **Backup list.** `https://noma-stays.com/api/lead?action=list&key=LEADS_ADMIN_KEY` (or the same path on beiteg.com)
   shows every lead ever received, with an "In sheet" column, a CSV download and a
   "Re-send unsent leads now" button. Works even if the sheet is broken or rows are deleted.

## Vercel settings (both projects: noma-website and the Beit project)
- Storage → Upstash for Redis, one database connected to BOTH projects
  (adds `KV_REST_API_URL` and `KV_REST_API_TOKEN`).
- `LEADS_ADMIN_KEY`: password for the backup list (same value in both projects).
- Optional `LEADS_SCRIPT_URL`: Apps Script web app URL (default is in `api/lead.js`).
