# Contributing to Open ECG Check

Thank you for helping. This project is small, so short and focused changes are easiest to review.

Everyone taking part follows the [code of conduct](CODE_OF_CONDUCT.md). Security problems go through
[SECURITY.md](SECURITY.md), not public issues.

## Never share patient data

Do not attach ECG recordings, labels, screenshots of patient records, or anything else that could identify a patient to an
issue or pull request. Describe the problem with made-up data instead. `examples/make_demo_data.py` can make some.

## Reporting a problem

Open an issue with:

- what you ran (the command, your Python and NumPy versions, your operating system),
- what you expected and what happened,
- the error message, if there was one.

## Suggesting a change

1. Open an issue first for anything bigger than a small fix, so we can agree on the approach.
2. Fork the repository and make a branch.
3. Install the development tools and run the checks:

   ```
   pip install -e ".[dev]"
   pytest
   ruff check .
   ruff format --check .
   ```

4. Add a test for any new behaviour.
5. Open a pull request that says what changed and why.

## Style

- Keep the only runtime dependency NumPy.
- Write messages and reports in plain words a clinician can read.
- New checks should say when there is too little data to judge, rather than give a number.

By contributing, you agree that your contribution is licensed under the Apache 2.0 licence of this project.
