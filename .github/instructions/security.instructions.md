---
applyTo: "**"
---
# Security and privacy rules

- Never write real tokens, passwords, private keys, cookies or session data into any
  file.
- Use placeholders such as `your-access-key-id` or `your-token-here`.
- Never commit personal data: real names, emails, phone numbers, addresses, ID numbers
  or customer data. Use `example.com` addresses for samples.
- Never commit absolute machine paths (`C:\Users\...`, `/home/...`); use paths relative
  to the repository root.
- Do not commit datasets, model weights or generated outputs; `data/` and `outputs/`
  are for local artifacts only.
- If a secret is exposed: rotate it immediately, then clean history.
