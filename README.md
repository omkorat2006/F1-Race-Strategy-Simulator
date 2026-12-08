# Formula 1 Race Strategy & Pit Stop Optimization Simulator

![Python](https://img.shields.io/badge/Python-3.12-3776AB)
![Streamlit](https://img.shields.io/badge/Streamlit-Dashboard-FF4B4B)
![Plotly](https://img.shields.io/badge/Plotly-Interactive_Visualizations-3F4F75)
![OpenF1](https://img.shields.io/badge/Data-OpenF1-E10600)
![Status](https://img.shields.io/badge/Status-Live-brightgreen)

## Project Overview

An interactive motorsport analytics application that uses
historical Formula 1 race data, statistical modeling and
constrained optimization to evaluate alternative pit-stop
strategies.

The simulator analyzes tyre degradation, estimated fuel effects,
pit-stop time losses and historical racing performance to identify
potential improvements in race strategy.

Originally developed as a Python research project in Google Colab,
the simulator has been expanded into a complete interactive
Streamlit web application.

## Live Dashboard

[![Launch Dashboard](https://img.shields.io/badge/Launch-Interactive_Dashboard-E10600?style=for-the-badge&logo=streamlit&logoColor=white)](https://omkorat-f1-race-strategy-simulator.streamlit.app/)

**[Access the Live Formula 1 Race Strategy Simulator](https://omkorat-f1-race-strategy-simulator.streamlit.app/)**

Explore historical Formula 1 race strategies, configure simulation
parameters, compare optimized pit-stop timings and download
analytical results directly from your browser.

No installation or account is required.

## Key Features

- Dynamic season, Grand Prix and driver selection
- Historical race data retrieval through the OpenF1 API
- Automated data cleaning and outlier filtering
- Stint-specific linear regression models
- Fuel-adjusted tyre degradation analysis
- Historical race-time reconstruction
- Constrained pit-stop timing optimization
- One-stop, two-stop and multi-stop strategy support
- Race-specific regulatory filtering
- Configurable optimization parameters
- Fuel sensitivity analysis
- Chronological held-out model validation
- 13 interactive Plotly visualizations
- Interactive strategy rankings
- API caching and session state management
- Downloadable CSV datasets and complete ZIP reports
- Responsive motorsport-inspired dashboard

## Dashboard Sections

| Section | Functionality |
| --- | --- |
| Strategy Analysis | Tyre strategies, pit-stop recommendations, cumulative race time, strategy advantage, heatmaps and rankings |
| Performance Analysis | Actual and predicted lap times, tyre degradation and historical stint data |
| Sensitivity Analysis | Effects of alternative fuel assumptions on tyre degradation and strategy |
| Model Validation | Held-out predictions, MAE, RMSE and historical reconstruction accuracy |
| Regulations & Pit Stops | Regulatory coverage, strategy eligibility and estimated pit-stop losses |
| Downloads | Simulation summaries, individual datasets and complete ZIP reports |

## Project Architecture

```mermaid
flowchart TD
    A[OpenF1 API] --> B[Historical Race Data]
    B --> C[Data Cleaning and Filtering]
    C --> D[Tyre Degradation Modeling]
    D --> E[Pit-Stop Loss Estimation]
    E --> F[Historical Race-Time Reconstruction]
    F --> G[Strategy Optimization]
    R[Race Regulations Database] --> G
    D --> H[Model Validation]
    G --> I[Interactive Streamlit Dashboard]
    H --> I
    I --> J[CSV and ZIP Exports]
```

## Methodology

### 1. Data Collection

Historical lap times, tyre compounds, stint boundaries,
driver information and pit-stop records are retrieved
dynamically through the OpenF1 API.

Historical data availability depends on the selected
race and driver.

### 2. Data Cleaning

The simulator removes duplicate records, missing lap
durations, opening laps, pit-in laps and pit-out laps.

Unusually slow laps exceeding 115% of their respective
stint median are excluded from regression modeling.

### 3. Performance Modeling

Stint-specific linear regression models estimate the
relationship between tyre usage and fuel-adjusted lap times.

The fuel effect is configurable, allowing users to
evaluate alternative modeling assumptions.

### 4. Pit-Stop Loss Estimation

Representative pit-stop time losses are estimated using
historical lap times surrounding each pit stop.

Contaminated or invalid estimates are excluded from
the representative average.

### 5. Strategy Optimization

Alternative pit-stop combinations are generated within
a configurable window surrounding the historical stops.

Candidate strategies are evaluated according to:

- Total race distance
- Chronological pit-stop ordering
- Positive stint lengths
- Historical tyre compound sequence
- Historical number of pit stops
- Recorded race-specific restrictions

Eligible strategies are ranked according to their
predicted total race time.

### 6. Sensitivity Analysis

Alternative fuel-effect assumptions are evaluated to
determine how changes in the model affect estimated
tyre degradation and recommended pit-stop timing.

### 7. Model Validation

A configurable chronological training and testing split
is applied within eligible tyre stints.

Prediction accuracy is evaluated using:

- Mean Absolute Error (MAE)
- Root Mean Squared Error (RMSE)
- Individual stint prediction errors
- In-sample versus held-out accuracy
- Historical race-time reconstruction error

## Example Case Study

### Bahrain Grand Prix 2024 — Lando Norris

Default simulation parameters:

- Fuel effect: 0.05 seconds per lap
- Optimization window: ±3 laps
- Model training fraction: 80%

| Metric | Result |
| --- | ---: |
| Recorded laps | 57 |
| Usable racing laps | 52 |
| Historical pit stops | 13, 33 |
| Optimized pit stops | 13, 35 |
| Historical strategy rank | 14 |
| Strategies evaluated | 49 |
| Historical simulated time | 5553.467 s |
| Optimized race time | 5553.098 s |
| Potential time savings | 0.369 s |
| Average estimated pit loss | 24.144 s |
| Held-out MAE | 0.1901 s |
| Held-out RMSE | 0.2293 s |
| Historical reconstruction error | 0.161 s |

The model recommends delaying the second pit stop by
two laps under the selected assumptions.

### Additional Tested Race Configurations

| Season | Grand Prix | Driver | Modeled Time Savings |
| --- | --- | --- | ---: |
| 2023 | Italy | Carlos Sainz | 0.988 s |
| 2023 | Qatar | Max Verstappen | 3.333 s |
| 2024 | Bahrain | Lando Norris | 0.369 s |
| 2024 | Bahrain | Esteban Ocon | 1.167 s |
| 2025 | Monaco | Lando Norris | 13.359 s |
| 2025 | Qatar | Max Verstappen | 0.000 s |
| 2026 | Australia | Alexander Albon | 1.486 s |

The simulator can also handle unsupported race
configurations through informative warning messages.

Results represent modeled estimates rather than
guaranteed real-world performance improvements.

## Interactive Visualizations

The dashboard includes 13 interactive graphs:

1. Historical vs. optimized tyre strategy
2. Actual vs. predicted lap times
3. Fuel-adjusted tyre degradation
4. Cumulative race-time comparison
5. Cumulative strategy advantage
6. Pit-stop optimization heatmap
7. Tyre degradation sensitivity
8. Strategy sensitivity
9. Held-out lap-time predictions
10. In-sample vs. held-out model accuracy
11. Individual stint prediction accuracy
12. Estimated pit-stop time loss
13. Strategy eligibility breakdown

## Original Research Notebook

The original Jupyter Notebook contains the research,
exploratory analysis, mathematical modeling and
development of the simulation methodology.

[View Original Jupyter Notebook](F1_Race_Strategy_Simulator.ipynb)

![Original Lap-Time Analysis](lap_time_analysis.jpeg)

## Technologies Used

| Technology | Purpose |
| --- | --- |
| Python | Application development |
| pandas | Data processing and analysis |
| NumPy | Regression and numerical modeling |
| Plotly | Interactive data visualization |
| Matplotlib | Original research visualizations |
| Streamlit | Web application framework |
| OpenF1 API | Historical Formula 1 data |
| Git and GitHub | Version control and project documentation |
| Google Colab | Original research and development |
| Visual Studio Code | Application development |

## Repository Structure

```text
F1-Race-Strategy-Simulator/
│
├── .streamlit/
│   └── config.toml
├── app.py
├── simulator.py
├── visualizations.py
├── test_simulator.py
├── race_regulations.csv
├── requirements.txt
├── F1_Race_Strategy_Simulator.ipynb
├── lap_time_analysis.jpeg
├── .gitignore
└── README.md
```

| File | Description |
| --- | --- |
| app.py | Interactive Streamlit application |
| simulator.py | Data processing, modeling and optimization engine |
| visualizations.py | Interactive Plotly visualization functions |
| test_simulator.py | Interactive backend verification script |
| race_regulations.csv | Documented race-specific regulatory restrictions |
| requirements.txt | Python package dependencies |
| .streamlit/config.toml | Dashboard theme and application configuration |
| F1_Race_Strategy_Simulator.ipynb | Original research notebook |

## Running the Application Locally

Python 3.12 is recommended to match the tested
development environment.

### 1. Clone the repository

```bash
git clone https://github.com/omkorat2006/F1-Race-Strategy-Simulator.git
cd F1-Race-Strategy-Simulator
```

### 2. Create a Python environment

```bash
python3.12 -m venv .venv
```

Activate the environment on macOS or Linux:

```bash
source .venv/bin/activate
```

On Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

### 3. Install dependencies

```bash
python -m pip install -r requirements.txt
```

### 4. Launch the dashboard

```bash
python -m streamlit run app.py
```

Open the local URL displayed in the terminal.

An internet connection is required to retrieve
historical race data from OpenF1.

## Testing and Verification

The backend can be tested independently of the dashboard:

```bash
python test_simulator.py
```

The verification script checks data collection,
data cleaning, performance modeling, strategy optimization,
regulatory filtering, model validation, caching and
master simulation consistency.

The web application has also undergone manual testing
across multiple race and driver configurations,
advanced simulation settings, interactive visualizations,
download functionality and responsive layouts.

## Model Assumptions and Limitations

- Tyre degradation is modeled using linear regression.
- Fuel effects are estimated rather than measured directly.
- Pit-stop losses are estimated from historical lap times.
- Alternative strategies preserve the historical number
  of pit stops and tyre compound sequence.
- Optimization is limited to the selected pit-stop search window.
- Historical race disruptions remain fixed across
  alternative strategies.
- Traffic, overtaking, weather changes, safety car deployment
  and competitor responses are not explicitly simulated.
- Regulatory coverage is limited to documented restrictions.
- Full FIA regulatory compliance is not guaranteed.
- Historical reconstruction incorporates observed race-time
  adjustments and is not an independent race prediction.
- Held-out validation measures performance on later cleaned
  laps within eligible stints rather than unseen races.
- Some race and driver combinations may contain insufficient
  data for reliable modeling.

The simulator is intended as an educational retrospective
decision-support tool, not a live race strategy system.

## Potential Future Improvements

- Monte Carlo race strategy simulations
- Safety car and virtual safety car modeling
- Traffic and undercut analysis
- Alternative tyre compound sequences
- Optimization across different numbers of pit stops
- Expanded regulatory coverage
- Weather-dependent strategy modeling
- Multi-driver strategy comparisons
- Telemetry integration
- Live race strategy analysis

## Data Source

[OpenF1 API](https://openf1.org/)

[OpenF1 API Documentation](https://openf1.org/docs/)

## Author

**Om Korat**

Virginia Tech

Dual Degree in FinTech and Big Data Analytics
and Business Information Technology

Interests: Motorsport Performance Analytics,
Race Strategy, Data Analytics and Decision Support Systems.

[GitHub Profile](https://github.com/omkorat2006)

## Disclaimer

This is an independent motorsport analytics project developed
for educational and research purposes.

This project is not affiliated with, endorsed by or sponsored
by Formula 1, the FIA or any Formula 1 racing team.
