# Experiment data

`POST /save` writes participant CSVs into this folder, named:

```
<uid>_<tid>_<pid>_<STATUS>-<YYYY-MM-DD-HH-MM-SS>.csv
```

The files are **not** tracked by git (see `.gitignore`); only this README is.

On PythonAnywhere the folder lives at `/home/<username>/Demo/data` and can be
downloaded through the **Files** tab or over SFTP. Point the `DEMO_DATA_DIR`
environment variable elsewhere to store data outside the repository.

A copy of every session is also streamed to the jsPsych Pipe project
configured in `web/data-save.js` / `web/experiment.js`, so a failed `/save`
does not lose the data.
