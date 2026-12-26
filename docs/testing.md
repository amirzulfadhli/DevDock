## Test Environment

- Operating system: Windows
- Python: 3.14.6
- GUI framework: PySide6
- Serial testing: Virtual loopback

## Automated Testing

Run the test suite using:

```
python -m unittest discover -s tests -v
```

| Module | Tests Passed |
|---|---:|
| Hardware compatibility | 11 |
| Simulator | 6 |
| Telemetry | 10 |
| Dashboard workspace | 8 |
| Total | 35 |

All 35 tests passed.

## Manual Regression Testing

| Category | Passed |
|---|---:|
| Simulation | 7/7 |
| Dashboard widgets | 6/6 |
| Dashboard layout | 7/7 |
| Data and serial monitor | 6/6 |
| Hardware tools | 6/6 |
| Serial communication | 5/5 |

All 37 manual regression checks passed.

## Testing Limitations

Serial communication was verified using virtual loopback. Physical hardware testing has not been verified during this testing session.