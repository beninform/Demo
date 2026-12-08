# Deploying to PythonAnywhere

The app is a single Flask module (`flask_app.py` at the repository root) with one
dependency (`Flask`). Nothing is built, so a plain `git pull` + **Reload** is the
whole deploy step.

## 1. Get the code onto PythonAnywhere

```bash
cd ~
git clone <your-repo-url> Demo        # or upload/pull into ~/Demo
cd Demo
python3.10 -m venv .venv              # use the same version you pick in step 2
source .venv/bin/activate
pip install -r requirements.txt
```

## 2. Create the web app

**Web** tab -> **Add a new web app** -> **Manual configuration** -> pick the
Python version matching the virtualenv above, then:

| Setting        | Value                        |
| -------------- | ---------------------------- |
| Source code    | `/home/<user>/Demo`          |
| Working dir    | `/home/<user>/Demo`          |
| Virtualenv     | `/home/<user>/Demo/.venv`    |

## 3. WSGI file

Click the WSGI configuration file link (it lives in
`/var/www/<user>_pythonanywhere_com_wsgi.py`), delete everything and replace it
with:

```python
import sys

path = '/home/<user>/Demo'
if path not in sys.path:
    sys.path.insert(0, path)

from flask_app import app as application  # noqa: E402
```

`flask_app.application` already aliases `app`, so `from flask_app import
application as application` works too.

## 4. Static files

PythonAnywhere serves static files much faster than Flask, and `web/img` holds
the 100+ Bongard PNGs. In the **Static files** table on the Web tab add:

| URL           | Directory                                        |
| ------------- | ------------------------------------------------ |
| `/img/`       | `/home/<user>/Demo/web/img`                      |
| `/logos/`     | `/home/<user>/Demo/web/logos`                    |
| `/rules/`     | `/home/<user>/Demo/web/rules`                    |
| `/styles.css` | `/home/<user>/Demo/web/styles.css` (single file) |

Everything else — `index.html`, the nine small JS files, and the `/save` and
`/contents` endpoints — is handled by Flask. No path in `web/index.html` or the
JS files needs editing: all asset references are already relative.

Skipping this step still works, just slower (`flask_app.py` has a catch-all
static route for local development), so it is safe to add the mappings later —
but see the performance section below before running real participants.

## Performance: 100 concurrent participants

The experiment is very light on the server. A participant loads the page and its
assets once, works entirely in the browser, and makes a single `POST /save` at
the end. Nothing polls your server, and the jsPsych Pipe extension talks to
`pipe.jspsych.org` from the browser rather than through your web app.

Requests reaching the Flask worker, per participant:

| Setup                                 | Dynamic requests | Bytes through Python                       |
| ------------------------------------- | ---------------- | ------------------------------------------ |
| Static mappings enabled (recommended) | 2                | ~2 KB (`GET /`) + the ~20 KB CSV on `/save` |
| Static mappings missing               | ~80              | ~1.2 MB (9 JS, CSS, logos, 33-66 PNGs)     |

That is the difference between "fine on a free account" and "risky". With the
mappings in place, 100 participants starting simultaneously is ~200 short
requests; without them it is ~8,000 file responses served by Python, out of the
free plan's 100 CPU-seconds per day.

Limits to watch on a free (Beginner) account:

- **1 web worker per web app** — treat that as roughly one request at a time, so
  request duration matters more than request count. Ours are a few milliseconds.
- **100 CPU-seconds per day**, shared with your consoles. The Web tab shows
  today's usage; a 100-participant wave costs well under a second with the
  static mappings, and tens of seconds without them.
- **"Low" bandwidth** — each participant pulls ~1-1.5 MB of Bongard images (33
  per block, 66 for `pid=pib`), so a 100-participant wave is ~100-150 MB.
  jsPsych itself is loaded from unpkg, so that traffic is not yours.
- **Session data is tiny** — a 33-problem CSV is a few KB, so saves never
  dominate CPU or bandwidth.
- **Filename collisions** — names come from `uid`, so distinct Prolific IDs never
  collide; two tabs using the default `PROLIFIC_ID` in the same second would.

If you do approach a limit, in order of effort: verify the static mappings are
active, shrink the PNGs, then upgrade (Hacker: 3 workers, 5,000 CPU-seconds).

If the Pipe project starts rate-limiting under load, set `stream: false` in the
`jsPsychExtensionPipe` params in `web/experiment.js`; Flask's `/save` still keeps
the complete CSV.

## 5. Reload and check

Hit **Reload**, then open `https://<user>.pythonanywhere.com/?bsz=2` and run a
short session. Verify:

- `https://<user>.pythonanywhere.com/contents` returns the JSON tree of `web/`.
- A CSV appears in `/home/<user>/Demo/data` (Files tab or SFTP) **and** in the
  jsPsych Pipe project dashboard — `web/data-save.js` posts to `/save` on every
  host, while `@jspsych/extension-pipe` streams to Pipe independently.

The `data/` folder is not exposed over HTTP: no static mapping covers it and the
Flask catch-all only serves files out of `web/`.

## Optional environment variable

Set `DEMO_DATA_DIR` in the WSGI file (or the web app's environment) to store
data outside the checkout, e.g. `os.environ['DEMO_DATA_DIR'] = '/home/<user>/exp-data'`.
Keep the free-tier 512 MB disk quota in mind.

## Local development

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows; Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
flask --app flask_app run       # http://127.0.0.1:5000
```

The old Express server still works from `legacy-node/` via `npm start` if you
need to compare behaviour.

`flask run` is the Werkzeug development server: single process, reloader, no
graceful restarts. Never expose it to participants — PythonAnywhere's uWSGI is
what serves the real site. If you ever host elsewhere, run
`gunicorn -w 4 flask_app:application` (Linux) or
`waitress-serve --call flask_app:app` (Windows) instead.
