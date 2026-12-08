# legacy-node

**Deprecated.** This Express server is kept only for reference and as a rollback
option. The deployment target is now the Flask app in `../flask_app.py`
(see `../deploy/PYTHONANYWHERE.md`).

It still runs, and serves exactly the same thing:

```bash
npm install
npm start          # nodemon, watches legacy-node/server.js
```

Notes:

- `server.js` was moved down one level, so its three `path.join(...)` calls now
  use `path.join(__dirname, '..', 'web')`.
- The port is the first free port from 3000 (`find-free-port`); the Flask app
  instead binds whatever the WSGI host hands it.
- `POST /save` still writes to `./data/` **relative to the working directory**,
  which is why it must be started from the repository root. The Flask app uses
  an absolute path and creates the folder if needed.
