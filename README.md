# Open ECG Check

Test any ECG model on your own recordings before you trust it.

AI models that read ECGs are usually built and tested on recordings from a few countries. A hospital that is offered one
has no simple way to ask: does it work here, on our machines and our patients? Open ECG Check is a small tool that helps
answer that. It runs on an ordinary laptop, works offline, and writes a plain report.

**Status: first version (0.1).** It has been tested on made-up ECGs and toy models only. It has not yet been used in a
hospital.

## What it checks

1. **Signals with no heartbeat.** It feeds the model a flat line, electrical noise, mains hum and slow drift. A safe
   model refuses these. An unsafe one names a disease.
2. **Damaged recordings.** It takes readable recordings, adds noise, hum or drift, swaps the arm cables or removes the
   chest leads, then counts how often the findings change.
3. **Accuracy on your recordings.** It compares the model with the readings of your own clinicians: cases found, cases
   missed and false alarms, with 95% intervals, and by sex where there are enough people. It also tests whether a local
   cut-off would help.

If fewer than 20 people have a finding, or fewer than 20 do not, it says "too few to judge" instead of giving a number.

## Try it in five minutes

You need Python 3.9 or newer. From a copy of this folder:

```
pip install .
python examples/make_demo_data.py demo-data
open-ecg-check --model examples/toy_models.py:careless --data demo-data
```

Open `ecg-check-report.html`. The toy model looks for an uneven heartbeat and calls it atrial fibrillation. It reads the
made-up ECGs well, but it also finds atrial fibrillation in a flat line. Run the command again with `careful` in place
of `careless` to see a model that first checks for a heartbeat.

Leave out `--data` to run only the first two checks.

## Connect your model

Write one Python function and name it in the command as `file.py:function`:

```python
from open_ecg_check import Refused


def predict(signal, fs):
    # signal: 12 leads by samples, in millivolts, in the order I, II, III, aVR, aVL, aVF, V1 to V6
    # fs: samples per second
    if not good_enough(signal):
        raise Refused("poor signal")
    return {"NORM": 0.10, "AFIB": 0.85}  # finding name to probability, from 0 to 1
```

The kit runs this file as ordinary Python code, so only use model files you trust. If your model uses another name than
`NORM` for a normal ECG, pass it with `--normal`. The default cut-off is 0.5; change it with `--cutoff`.

## Prepare your recordings

Put the recordings in one folder with a file called `labels.csv`:

```
file,fs,sex,AFIB,MI
a001.csv,500,F,1,0
a002.csv,500,M,0,
```

* `file` is a `.npy` or `.csv` file with 12 leads in millivolts, in the order above.
* `fs` is samples per second.
* `sex` is optional.
* Every other column is a finding, named as your model names it: `1` present, `0` absent, blank if the reader did not
  say.

Use recordings that a qualified person has read without seeing the model's answer. Use one recording per person, because
several from the same person make the intervals look better than they are. Keep names and hospital numbers out of the file
names and out of `labels.csv`, and get the approvals your hospital requires.

## Privacy

The kit sends nothing over the network. It only reads your recordings. The report holds totals, with no recording, file
name or patient detail. The model you connect is separate code: check for yourself that it does not send data anywhere.

## Limits

* This is a research tool. It is not a medical device, and it does not approve or certify a model.
* The result is only as good as the readings you compare with.
* A model that passes the first two checks can still be wrong about patients.
* The made-up noise is a simple stand-in for real bad recordings.

## Run the tests

```
pip install -e ".[dev]"
pytest
```

## Licence

Apache 2.0. See [LICENSE](LICENSE).
