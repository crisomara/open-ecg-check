# Privacy

Open ECG Check is designed so that patient data never leaves the computer it runs on.

## What the tool does with data

- It runs offline and makes no network connections.
- It reads ECG recordings (`.npy` or `.csv`) and a `labels.csv` file from a folder you choose. The labels file holds the
  sampling rate, the reader's findings and, optionally, sex. It does not need names, dates of birth, hospital numbers
  or any other identifier, and you should not include them.
- It keeps these data in memory while it runs. It does not copy, store or send them.
- It writes one HTML report and one JSON report. They hold totals only: counts, rates, intervals and AUCs. They hold no
  recording, file name or patient detail. Where fewer than 20 people have a finding, or fewer than 20 do not, the report
  says "too few to judge" instead of giving a number.
- It does not collect anything about the person running it.

## Your responsibilities

The organisation that runs the tool on patient recordings is responsible for using them lawfully. Before using patient
recordings, get the approvals your institution and country require, such as ethics approval and a data sharing
agreement. Use de-identified recordings. Laws that commonly apply include:

- Uganda: Data Protection and Privacy Act, 2019
- Kenya: Data Protection Act, 2019
- European Union and United Kingdom: the General Data Protection Regulation (EU GDPR and UK GDPR)
- United States: HIPAA, where it applies

The model you connect is your own code. Check that it does not send data anywhere.

## Patient data posted by mistake

Never attach recordings or anything that could identify a patient to an issue, pull request or discussion. If it
happens, the maintainer will delete it, and ask GitHub to remove it from history where needed, within 2 working days of
noticing or being told. Report it as described in [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md) or with GitHub's
"Report content" option.

Statement made by Omara Christian Kenneth, maintainer, on 28 December 2026.
