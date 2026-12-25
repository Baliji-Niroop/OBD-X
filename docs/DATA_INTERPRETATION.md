# Data Interpretation

This document explains what each OBD-II signal means, what its values indicate, and how to interpret anomalies.

> **Important:** All interpretation in this document is based on generic automotive knowledge, not on measurements from a specific vehicle. OBD-II values depend on the ECU calibration, engine design, fuel type, altitude, and operating conditions. Never use these interpretations to make safety decisions without consulting a qualified technician.

---

## Signal Reference — ICE (Internal Combustion Engine)

### Vehicle Speed (`speed_kph`) — km/h

**Source:** OBD-II PID 0x0D. Derived from the ABS wheel-speed sensor in most modern vehicles.  
**Expected range:** 0 – depends on vehicle's top speed.  
**Interpretation:**

- Used by the trip engine to estimate distance (`distance_km = integral of speed_kph × time_delta`).
- A speed reading of 0 with engine running indicates idle or a sensor fault.
- Sudden jumps or implausible values (e.g., 255 km/h with no corresponding RPM) may indicate a faulty or missing sensor response.

---

### Engine Speed (`rpm`) — rpm

**Source:** OBD-II PID 0x0C. Crankshaft position sensor signal, processed by the ECU.  
**Expected range:** 500 – 7 000 (typical; actual redline is engine-specific).  
**Interpretation:**

- **Idle (550 – 900 rpm):** Normal for a warmed-up engine.
- **High idle (> 1 200 rpm):** Engine still warming up, cold-start enrichment active, or idle speed control fault.
- **Sustained high RPM (> 80 % of redline):** Normal for performance driving; not a fault.
- **Alert threshold (6 500 rpm):** Generic screening value. Consult your engine's redline — it may be lower (diesel: 4 500 rpm) or higher (sport engine: 8 000 rpm).
- **RPM without speed:** Engine is running but wheels are stationary (idle, neutral, or clutch disengaged).

---

### Coolant Temperature (`coolant_c`) — °C

**Source:** OBD-II PID 0x05. Engine coolant temperature sensor (NTC thermistor).  
**Expected range:** 80 – 100 °C (fully warmed up, normal operation).  
**Interpretation:**

| Reading | Interpretation |
|---|---|
| Below 70 °C | Engine still warming up. Fuel consumption higher than normal. |
| 80 – 100 °C | Normal operating range for most ICE engines. |
| 100 – 105 °C | Elevated. Monitor closely. Can be normal in hot weather with AC load. |
| Above 105 °C | Alert threshold crossed. Potential coolant loss, thermostat stuck closed, water pump failure, blocked radiator, or head gasket failure. |
| Below 60 °C with engine warmed up | Possible thermostat stuck open — engine never reaches full temperature. Increased emissions and fuel consumption. |

---

### Control-Module Voltage (`voltage_v`) — V

**Source:** OBD-II PID 0x42. 12 V bus voltage as measured by the ECU.  
**Expected range:** 13.5 – 14.8 V (engine running, alternator charging).  
**Interpretation:**

| Reading | Interpretation |
|---|---|
| 13.5 – 14.8 V | Normal charging voltage. Alternator healthy. |
| 12.0 – 13.4 V | Engine running but alternator not charging adequately. Possible alternator, belt, or connection issue. |
| Below 11.5 V | Alert threshold crossed. Battery may be depleted or alternator has failed. Vehicle may not restart. |
| 15.0 V+ | Overcharging. Voltage regulator or alternator fault. Can damage electronics. |
| At key-on before start | Should be ~12.3 – 12.7 V for a healthy battery at rest. |

---

### Short-Term Fuel Trim (`stft_pct`) — %

**Source:** OBD-II PID 0x06 (bank 1) / 0x08 (bank 2). ECU's immediate fuel mixture correction.  
**Expected range:** −5 % to +5 %.  
**Interpretation:**

Short-term fuel trim (STFT) is the ECU's real-time oxygen sensor feedback correction. Positive = ECU adding fuel (lean). Negative = ECU removing fuel (rich).

| Reading | Interpretation |
|---|---|
| −5 to +5 % | Normal closed-loop operation. |
| +10 to +25 % | ECU compensating for lean condition. Possible: vacuum leak, dirty or failing MAF, low fuel pressure, partially clogged injector. |
| Above +25 % | Alert threshold. Significant lean condition. Inspect vacuum lines and O₂ sensors. |
| −10 to −25 % | ECU compensating for rich condition. Possible: stuck injector, failing fuel pressure regulator, contaminated O₂ sensor. |
| ±25 %+ | Fuel system is significantly out of range. Cross-check with long-term fuel trim. |

---

### Long-Term Fuel Trim (`ltft_pct`) — %

**Source:** OBD-II PID 0x07 (bank 1) / 0x09 (bank 2). ECU's learned, persistent fuel correction.  
**Expected range:** −10 % to +10 %.  
**Interpretation:**

LTFT is a slow-adapting learned offset. It represents the ECU's accumulated correction to the base fuel map. Persistent deviations suggest a systematic issue that STFT alone cannot correct.

- **STFT high + LTFT high:** Persistent lean condition. Suspect air leak or fuel delivery problem.
- **STFT high + LTFT normal:** Transient lean event. STFT correcting in real time.
- **Both near zero:** Fuel system operating correctly.

---

### Engine Load (`load_pct`) — %

**Source:** OBD-II PID 0x04. Calculated engine load: ratio of current airflow to maximum possible airflow.  
**Expected range:** 15 – 100 %.  
**Interpretation:**

- **15 – 25 %:** Idle.
- **30 – 60 %:** Light cruising.
- **60 – 90 %:** Moderate to heavy acceleration.
- **90 – 100 %:** Wide-open throttle or maximum load. Normal for passing manoeuvres; not a fault.
- **Sustained 97 – 100 %:** Alert threshold. Normal for brief bursts; sustained high load increases heat and wear.

---

### Throttle Position (`throttle_pct`) — %

**Source:** OBD-II PID 0x11. Throttle position sensor (TPS).  
**Expected range:** 0 – 100 %.  
**Interpretation:**

- **~0 % with engine running:** Idle or coasting.
- **100 %:** Wide-open throttle (WOT).
- **Erratic readings:** Possible dirty or failing TPS, or carbon build-up on throttle body.
- **Non-zero at idle that slowly drifts:** May indicate sticky throttle or uncalibrated TPS.

---

### Intake Air Temperature (`intake_air_temp_c`) — °C

**Source:** OBD-II PID 0x0F. IAT sensor, usually in the intake duct.  
**Expected range:** Ambient temperature to ~60 °C (depends on engine bay heat soak).  
**Interpretation:**

- Very high IAT reduces engine efficiency (denser air = more power; hot air = less power).
- IAT significantly above ambient air temperature at startup may indicate heat soak from the engine bay.
- Used by the ECU to adjust ignition timing and fuel delivery.

---

### Intake Manifold Pressure (`intake_pressure_kpa`) — kPa

**Source:** OBD-II PID 0x0B. MAP (manifold absolute pressure) sensor.  
**Expected range (naturally aspirated):** 20 – 30 kPa at idle; near atmospheric (95 – 105 kPa) at WOT.  
**Expected range (turbocharged):** May exceed 150 kPa at full boost.  
**Interpretation:**

- High vacuum (low kPa) at idle is normal.
- Near atmospheric pressure at idle may indicate a large vacuum leak.
- MAP and MAF readings should be consistent with each other and with engine load %.

---

### Mass Air Flow (`maf_gps`) — g/s

**Source:** OBD-II PID 0x10. Hot-wire MAF sensor measuring actual air mass entering the engine.  
**Expected range:** 2 – 4 g/s at idle; proportional to RPM and load.  
**Interpretation:**

- Lower than expected for the RPM: dirty or failing MAF, intake restriction.
- Higher than expected: MAF measurement error or unusual engine condition.
- Compare with expected values for your engine displacement: a rough rule is 1 g/s per 100 cc at moderate load.

---

## Signal Reference — EV (Electric Vehicle)

### Battery State of Charge (`battery_soc_pct`) — %

**Source:** Varies by EV. OBD-II mode 01 may expose SOC via manufacturer-specific PIDs. Commonly accessed via CAN.  
**Expected range:** Practical range 20 – 80 % for daily use to preserve cell longevity.  
**Interpretation:**

- **Below 20 %:** Battery management system may have already curtailed performance.
- **Below 10 %:** Alert threshold. Range and performance significantly limited. Some EVs disable high-current draw.
- **80 – 100 %:** Acceptable if occasional. Persistent charging to 100 % can accelerate battery degradation on lithium-ion chemistries.

---

### Battery Temperature (`battery_temp_c`) — °C

**Source:** Battery management system (BMS). May not be exposed on standard OBD-II; often CAN-bus specific.  
**Expected range:** 15 – 40 °C for optimal operation.  
**Interpretation:**

| Reading | Interpretation |
|---|---|
| Below 10 °C | Reduced available power; some BMS systems restrict charging rate. |
| 15 – 40 °C | Optimal temperature for performance and longevity. |
| 40 – 45 °C | Elevated. Active thermal management should be engaged. |
| Above 45 °C | Alert threshold. Possible thermal management failure or extreme ambient conditions. |

---

### Signed Battery Power (`battery_power_kw`) — kW

**Source:** Computed from BMS voltage and current measurements.  
**Interpretation:**

- **Positive values:** Battery is discharging (driving under load).
- **Negative values:** Battery is charging (regenerative braking or plugged in).
- **Large positive spikes:** Aggressive acceleration.
- **Sustained high discharge:** Reduces range; may engage thermal management.

---

## Health Score Interpretation

The health report generates a score from 0 to 100 for each system. The overall score is the lowest system score, and a critical finding caps it at 64:

| Score range | Label | Meaning |
|---|---|---|
| 85 – 100 | GOOD | At most one warning in any system. |
| 65 – 84 | FAIR | Two warnings in one system. Worth checking. |
| Below 65 | POOR | A critical finding, or three or more warnings in one system. Seek professional diagnosis. |

**Important:** Health scores are computed from a short analysis window (default 10 minutes) of simulated or logged data. They are not predictive of failure. A score of 85 does not mean the vehicle is 85 % reliable.

---

## Anomaly Detection

The analysis pipeline uses scikit-learn's **Isolation Forest** to flag statistically unusual samples in the analysis window. An anomaly flag means a sample is statistically different from the rest of the window — it does not confirm a fault.

**Sources of anomaly flags:**
- Legitimate transient events (hard braking, cold start, altitude change)
- Sensor glitches in OBD data
- Genuine fault conditions

Always cross-reference anomaly flags with signal trends and known vehicle behaviour before drawing conclusions.
