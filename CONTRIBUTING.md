# Contributing

Bug reports, test results from real vehicles and small fixes are all welcome.

- **Tried it?** Open an [issue](https://github.com/Baliji-Niroop/OBD-X/issues/new/choose),
  even if it only says what confused you.
- **Have an ELM327 adapter?** Follow the [real-vehicle test](docs/hardware/REAL_VEHICLE_TEST.md).
- **Want to change code?** Open an issue first so we can agree on the approach.

Set up the project with the [quick start](README.md#quick-start-windows). Before
you open a pull request, run:

```powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe scripts/validate_docs.py
Set-Location frontend
npm.cmd run lint
npm.cmd run build
```

Two rules matter most here:

1. OBD-X only reads from a vehicle. Changes that write to one, clear fault codes
   or send arbitrary commands will not be accepted.
2. Never present simulated data as real, and never include a VIN, number plate
   or location in a file.
