# vuln-lab

**⚠️ Intentionally vulnerable application for security research and scanner development. Do not deploy to a public server.**

A deliberately insecure blog application built to serve as a realistic target for the [`web-vuln-scanner`](https://github.com/yasmiins/web-vuln-scanner) project.

---

## Vulnerabilities

Each vulnerability arises naturally from the app's features — they aren't bolted on.

| Vulnerability | Location | Description |
|---|---|---|
| SQL Injection | `GET /search?q=` | User input concatenated directly into raw SQL query |
| XSS (Stored) | `GET /post/<id>` | Post content rendered as raw HTML without sanitization |
| IDOR | `GET /user/<id>` | No ownership check — any visitor can access any user's email and profile |
| Auth Flaws | `/login`, `/register` | Plaintext password storage, no rate limiting, weak session secret, no CSRF protection, debug mode enabled |

---

## Quickstart

### With Docker (recommended)

```bash
docker compose up --build
```

App will be available at `http://localhost:5000`.

### Without Docker

```bash
pip install -r requirements.txt
python app.py
```

---

## Seeded Accounts

| Username | Password | Role |
|---|---|---|
| admin | admin123 | admin |
| alice | password | user |
| bob | letmein | user |

---

## Example Exploits

### SQL Injection
```
/search?q=' OR '1'='1
/search?q=' UNION SELECT id, username, password, email FROM users--
```

### Stored XSS
Create a post with this content:
```html
<script>alert('XSS')</script>
```

### IDOR
Visit `/user/1`, `/user/2`, `/user/3` while logged in as any user — or not logged in at all — to access other users' emails.

### Auth Brute Force
No rate limiting on `/login`. Credentials are stored in plaintext and can be extracted via SQLi.

---

## Related

- **Scanner:** [`web-vuln-scanner`](https://github.com/yasmiins/web-vuln-scanner) — automated detection tool built to find these vulnerabilities