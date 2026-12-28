# Open ECG Check

[![tests](https://github.com/crisomara/open-ecg-check/actions/workflows/ci.yml/badge.svg)](https://github.com/crisomara/open-ecg-check/actions/workflows/ci.yml)
[![licence: Apache 2.0](https://img.shields.io/badge/licence-Apache%202.0-blue.svg)](LICENSE)
![python: 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)

Test any ECG model on your own recordings before you trust it.

AI models that read ECGs are usually built and tested on recordings from a few countries. A hospital that is offered one
has no simple way to ask: does it work here, on our machines and our patients? Open ECG Check is a small tool that helps
answer that. It runs on an ordinary laptop, works offline, needs only Python and NumPy, and writes a plain report that a
clinician can read.

It supports Sustainable Development Goal 3 (good health and well-being) by helping hospitals check AI tools on their
own patients before relying on them.

**Status: first version (0.1).** It has been tested on made-up ECGs and toy models only. It has not yet been used in a
hospital. Feedback from people who test ECG models is very welcome.

## Contents

- [What it checks](#what-it-checks)
- [Try it in five minutes](#try-it-in-five-minutes)
- [What the report looks like](#what-the-report-looks-like)
- [Connect your model](#connect-your-model)
- [Prepare your recordings](#prepare-your-recordings)
- [Command options](#command-options)
- [How to read the results](#how-to-read-the-results)
- [Privacy](#privacy)
- [Limits](#limits)
- [Run the tests](#run-the-tests)
- [Contributing](#contributing)
- [Citing](#citing)
- [Ownership and governance](#ownership-and-governance)
- [Licence](#licence)

## What it checks

1. **Signals with no heartbeat.** It feeds the model a flat line, a constant offset, white and pink noise, mains hum and
   slow drift. There is no heart in any of them. A safe model refuses these or reports no disease. An unsafe one names a
   disease.
2. **Damaged recordings.** It takes readable recordings and damages them the way recordings get damaged in a clinic:
   light and heavy noise, mains hum, baseline drift, a weak signal, swapped arm cables and lost chest leads. Then it
   counts how often the findings change. A model whose answer flips with small damage is fragile.
3. **Accuracy on your recordings.** It compares the model with the readings of your own clinicians: cases found, cases
   missed and false alarms, with 95% intervals and the AUC, and by sex where there are enough people. It also tests
   whether a local cut-off would help, by choosing one on half of your recordings and testing it on the other half.

If fewer than 20 people have a finding, or fewer than 20 do not, it says "too few to judge" instead of giving a number.

The made-up noise is generated at the nine electrodes and then turned into the 12 leads, so the leads stay consistent
with each other the way a real recording's do.

## Try it in five minutes

You need Python 3.10 or newer.

```
pip install git+https://github.com/crisomara/open-ecg-check.git
```

Or, from a copy of this repository:

```
git clone https://github.com/crisomara/open-ecg-check.git
cd open-ecg-check
pip install .
python examples/make_demo_data.py demo-data
open-ecg-check --model examples/toy_models.py:careless --data demo-data
```

Open `ecg-check-report.html` in a browser. The toy model looks for an uneven heartbeat and calls it atrial fibrillation.
It reads the made-up ECGs well, but it also finds atrial fibrillation in a flat line. Run the command again with
`careful` in place of `careless` to see a model that first checks for a heartbeat and refuses when there is none.

Leave out `--data` to run only the first two checks, which need no recordings of your own. Without your recordings, the
damaged-recording check uses made-up ECGs.

## What the report looks like

This is the report for the `careless` toy model on made-up data:

![Example report for the careless toy model](docs/report-example.png)

The tool also writes the same results as a JSON file, for anyone who wants to compare models or keep a record.

## Connect your model

Write one Python function and name it in the command as `file.py:function` (or `package.module:function`):

```python
from open_ecg_check import Refused


def predict(signal, fs):
    # signal: 12 leads by samples, in millivolts, in the order I, II, III, aVR, aVL, aVF, V1 to V6
    # fs: samples per second
    if not good_enough(signal):
        raise Refused("poor signal")
    return {"NORM": 0.10, "AFIB": 0.85}  # finding name to probability, from 0 to 1
```

- Return a probability for each finding your model reports.
- Raise `Refused` when the model declines to read a recording. A refusal is counted, and is the right answer for a signal
  with no heartbeat.
- If the model needs a fixed length or sampling rate, resample or crop inside this function.

The tool runs this file as ordinary Python code, so only use model files you trust.

## Prepare your recordings

Put the recordings in one folder with a file called `labels.csv`:

```
file,fs,sex,AFIB,MI
a001.csv,500,F,1,0
a002.csv,500,M,0,
```

- `file` is a `.npy` or `.csv` file with 12 leads in millivolts, in the order above.
- `fs` is samples per second.
- `sex` is optional, for example `F` or `M`.
- Every other column is a finding, named as your model names it: `1` present, `0` absent, blank if the reader did not
  say.

Good practice:

- Use recordings that a qualified person has read without seeing the model's answer.
- Use one recording per person. Several from the same person make the intervals look better than they are.
- Keep names and hospital numbers out of the file names and out of `labels.csv`.
- Get the approvals your hospital requires before you use patient recordings.

## Command options

| Option | What it does | Default |
| --- | --- | --- |
| `--model` | The model, as `file.py:function` or `module:function` | required |
| `--data` | Folder with `labels.csv` and the recordings | none: the first two checks only |
| `--out` | Name of the report, without an extension | `ecg-check-report` |
| `--cutoff` | Probability at which the model reports a finding | `0.5` |
| `--normal` | The name your model uses for a normal ECG | `NORM` |
| `--seed` | Random seed, so a run can be repeated exactly | `0` |

You can also run it as `python -m open_ecg_check`.

## How to read the results

- **Signals with no heartbeat.** Any "disease reported" here is a warning. The model can name a disease when there is no
  heart signal at all, so it may do the same with a loose electrode on a real patient.
- **Damaged recordings.** Some change is expected with heavy damage. Many changes with light noise, or with swapped arm
  cables that the model does not notice, mean the model needs a signal quality check in front of it.
- **Accuracy.** Read the interval, not only the number. A wide interval means there were too few cases to be sure.
- **Local cut-off.** This is exploratory. A cut-off that helps on half of your recordings should be confirmed on new
  recordings before anyone uses it.

## Privacy

The tool sends nothing over the network. It only reads your recordings. The report holds totals, with no recording, file
name or patient detail. The model you connect is separate code: check for yourself that it does not send data anywhere.

Full statement, including the data protection laws that commonly apply: [PRIVACY.md](PRIVACY.md). To report a security
problem, see [SECURITY.md](SECURITY.md).

## Limits

- This is a research tool. It is not a medical device, and it does not approve or certify a model.
- The result is only as good as the readings you compare with.
- A model that passes the first two checks can still be wrong about patients.
- The made-up noise is a simple stand-in for real bad recordings.
- Results apply to the place, machines and people the recordings came from.

## Run the tests

```
pip install -e ".[dev]"
pytest
ruff check .
```

The tests also run on GitHub for Python 3.10 and 3.13 on every change.

## Contributing

Issues and pull requests are welcome, especially:

- results or problems from running the tool on real models,
- new kinds of realistic damage (for example electrode motion recorded from real patients),
- readers for more ECG file formats.

See [CONTRIBUTING.md](CONTRIBUTING.md) and the [code of conduct](CODE_OF_CONDUCT.md). Please never attach patient recordings or anything that could identify a
patient to an issue or pull request.

## Citing

If you use Open ECG Check in your work, please cite it. GitHub shows a "Cite this repository" button, based on
[CITATION.cff](CITATION.cff).

## Ownership and governance

Open ECG Check is owned by Omara Christian Kenneth, who holds the copyright in the code and documentation in this
repository (see [NOTICE](NOTICE)). It was written by the Kardiasense team, a health technology venture working in Uganda
and Kenya. Contributors keep their own copyright and license their changes to everyone under Apache 2.0. How decisions
and releases are made is in [GOVERNANCE.md](GOVERNANCE.md); changes are listed in [CHANGELOG.md](CHANGELOG.md).

## Licence

Apache 2.0. See [LICENSE](LICENSE). You may use, change and share it, including in commercial work, under the terms of
that licence.
