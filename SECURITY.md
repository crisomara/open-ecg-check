# Security

## Supported versions

Only the latest release is supported.

## Reporting a vulnerability

Please do not open a public issue for a security problem. Use GitHub's private vulnerability reporting on this
repository (the Security tab, then "Report a vulnerability"). We aim to reply within 14 days.

## What the tool does and does not do

- It never connects to a network.
- It reads the recordings you point it at and writes a report that holds totals only.
- It runs the model file you name as ordinary Python code. Only use model files you trust. A model file can do
  anything your user account can do, including sending data elsewhere. Check it before you run it.
