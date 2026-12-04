# OBD-X parameter capability matrix

“Adapter code” means a software mapping exists; it does not mean a given
vehicle supplies the value or that a physical device has been verified.

| Parameter | CSV analysis/replay | OBD adapter map | Simulator | Live vehicle status |
|---|---|---|---|---|
| Engine RPM | Screening and replay | Standard command, if reported supported | ICE simulated | Not physically tested |
| Vehicle speed | Screening and replay | Standard command, if reported supported | ICE/EV simulated | Not physically tested |
| Coolant temperature | Screening and replay | Standard command, if reported supported | ICE simulated | Not physically tested |
| Module voltage | Screening and replay | Standard command, if reported supported | ICE simulated | Not physically tested |
| STFT / LTFT | Screening and replay | Standard commands, if reported supported | ICE simulated | Not physically tested |
| Engine load | Screening and replay | Standard command, if reported supported | ICE simulated | Not physically tested |
| Intake temperature | Not in replay map | Standard command, if reported supported | No | Not physically tested |
| Throttle position | Not in replay map | Standard command, if reported supported | No | Not physically tested |
| Intake pressure | Not in replay map | Standard command, if reported supported | No | Not physically tested |
| MAF | Not in replay map | Standard command, if reported supported | No | Not physically tested |
| DTC | No reader/decoder | Not read by the OBD-II source; helper validates code shape only | No | Not implemented |
| Freeze frame | No | No | No | Not implemented |
| EV state of charge | No | No standard universal mapping | EV simulated | Live BMS unsupported |
| EV battery temperature | No | No standard universal mapping | EV simulated | Live BMS unsupported |
| EV state of health | No | OEM-dependent | No | Not implemented |
| Pack voltage/current and cell data | No | OEM/BMS/CAN dependent | No | Not implemented |
| Fuel rate | No | Not in current OBD polling map | No | Trip metric requires an external normalized source |
| Signed battery power | No | No | EV simulated | No physical source; trip metric requires a normalized source |

The OBD-II source (selectable in the app) filters its mapping against the
commands reported supported by the driver. It serves combustion-engine readings
only. CSV analysis/replay recognizes only the currently implemented signal
set; it does not guess unsupported fields. The CAN adapter decodes only explicit
user-supplied DBC mappings and does not provide a built-in vehicle map.

For code and validation boundaries see [OBD adapter compatibility](../hardware/OBD_ADAPTER_COMPATIBILITY.md),
[CAN integration](../hardware/CAN_INTEGRATION.md), and [EV/BMS integration](../hardware/EV_BMS_INTEGRATION.md).
