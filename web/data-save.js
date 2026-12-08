function finalizeSession(status = 'NORMAL') {
    let prefix = uid + '_' + tid + '_' + pid;
    // let dataPipeExperimentId = 'AaShxzFjskGS';
    let dataPipeExperimentId = 'mPkwNDdZ3gcb';

    // Filter and retrieve results as CSV data
    let results = jsPsych.data
        .get()
        .filter({ collect: true })
        .ignore(['stimulus', 'trial_type', 'plugin_version', 'collect'])
        .csv();

    // Generate a current timestamp for the filename
    let timestamp = new Date().toISOString().replace(/T/, '-').replace(/\..+/, '').replace(/:/g, '-');

    // Always save to this server (Flask POST /save), on localhost and in
    // production alike. The jsPsych Pipe extension configured in experiment.js
    // streams the same session to pipe.jspsych.org, so both copies are kept.
    let destination = '/save';

    // Send the results to our saving end point
    fetch(destination, {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
            Accept: '*/*',
        },
        body: JSON.stringify({
            experimentID: dataPipeExperimentId,
            filename: prefix + '_' + status + '-' + timestamp + '.csv',
            data: results,
        }),
    })
        .then(response => {
            if (!response.ok) {
                throw new Error('Save request failed with status ' + response.status);
            }
        })
        .catch(error => {
            // The Pipe upload is the backup copy, so a failed save here must not
            // leave the participant stuck on the saving screen.
            console.error('Could not save the data to the server:', error);
        })
        .then(() => {
            if (status === 'NORMAL') {
                jsPsych.finishTrial();
            }
        })

    if (status === 'ABORT_TIMEOUT') {
        jsPsych.abortExperiment(trialText.abortTimeoutText);
    } else if (status === 'ABORT_SKIP') {
        jsPsych.abortExperiment(trialText.abortSkipText);
    }
}
