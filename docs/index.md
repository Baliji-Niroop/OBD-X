# OBD-X documentation

This index describes the code currently in the repository. Planned or
unverified capabilities are called out explicitly; the existence of an
interface does not imply a tested vehicle integration.

## Start here

- [Project overview and install/run guide](../README.md)
- [Project Overview](PROJECT_OVERVIEW.md) — what this is, tech stack, resume description
- [Installation and Setup](INSTALLATION_AND_SETUP.md) — quick start, dev mode, test commands
- [User guide](guides/USER_GUIDE.md)

## Diagnostic workflow

- [Diagnostic Workflow](DIAGNOSTIC_WORKFLOW.md) — step-by-step guide from connection to report export
- [Vehicle Connection Guide](VEHICLE_CONNECTION_GUIDE.md) — OBD-II adapter setup and troubleshooting

## Architecture and design

- [System Architecture](SYSTEM_ARCHITECTURE.md) — component map, data flow, module reference
- [Software Documentation](SOFTWARE_DOCUMENTATION.md) — technology stack, module reference, frontend architecture
- [Detailed architecture](architecture/ARCHITECTURE.md) — runtime paths and source switching
- [System design and data contracts](architecture/SYSTEM_DESIGN.md)
- [Development roadmap](project/DEVELOPMENT_ROADMAP.md)

## Data pipeline

- [Data Acquisition](DATA_ACQUISITION.md) — adapters, telemetry model, alert engine, database schema
- [Data Interpretation](DATA_INTERPRETATION.md) — signal-by-signal interpretation, health score guide
- [API Documentation](API_DOCUMENTATION.md) — REST endpoints, WebSocket protocol, error codes
- [Telemetry and signal capability matrix](architecture/PARAMETER_CAPABILITY_MATRIX.md)
- [Trip calculations and assumptions](guides/TRIP_METRICS.md)

## Hardware

- [Hardware Documentation](HARDWARE_DOCUMENTATION.md) — OBD-II standard, ELM327, CAN/EV status
- [Safety and hardware integration](hardware/HARDWARE_INTEGRATION.md)
- [OBD adapter readiness](hardware/OBD_ADAPTER_COMPATIBILITY.md)
- [Real-vehicle test: procedure and results](hardware/REAL_VEHICLE_TEST.md)
- [CAN receive/DBC boundary](hardware/CAN_INTEGRATION.md)
- [EV/BMS integration boundary](hardware/EV_BMS_INTEGRATION.md)

## Quality and audit

- [Testing and Validation](TESTING_AND_VALIDATION.md) — test commands, strategy, baseline results
- [Troubleshooting](TROUBLESHOOTING.md) — common issues and solutions
- [Limitations and Future Scope](LIMITATIONS_AND_FUTURE_SCOPE.md) — honest boundaries and roadmap
- [AI and predictive-maintenance limitations](architecture/AI_AND_PREDICTIVE_MAINTENANCE.md)
- [Frontend design system](design/DESIGN_SYSTEM.md)
- [Dashboard master brief](design/MASTER.md)
- [Consolidated audit: findings, status, inventory, debt and validation](audit/AUDIT.md)

## Diagrams

- [Current runtime and adapter boundaries](architecture/diagrams/OBD_X_ARCHITECTURE.md)
- [SQLite entity relationships](architecture/diagrams/OBD_X_DATABASE.md)

The diagrams are maintained as Mermaid source inside Markdown. They are
intentionally limited to implemented components and label adapter prototypes
that are not selectable in the application.
