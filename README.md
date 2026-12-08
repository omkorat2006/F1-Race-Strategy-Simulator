# Formula 1 Race Strategy & Pit Stop Optimization Simulator

**Project Status: Core Simulation Engine Complete | Interactive Dashboard In Development**

## Project Overview

A Python-based Formula 1 race strategy simulator that uses historical racing data to analyze tire degradation, fuel effects, lap-time performance, pit-stop timing, and race-specific tire regulations.

The simulator generates, evaluates, and ranks alternative pit-stop strategies to identify the strategy that minimizes predicted total race time within defined constraints.

## Technologies Used

- Python
- Pandas
- NumPy
- Matplotlib
- Seaborn
- OpenF1 API
- Google Colab
- Jupyter Notebook
- Git & GitHub

## Current Features

### Data Collection & Processing

- Historical Formula 1 data collection through the OpenF1 API
- Dynamic race and driver selection
- Session-key-based data retrieval
- Multiple race session selection
- Automated data cleaning and preprocessing
- Identification and filtering of pit-related and unusually slow laps
- Missing data and insufficient stint data handling

### Tire Degradation & Performance Modeling

- Tire compound and stint performance analysis
- Linear regression modeling of tire degradation
- Fuel-adjusted lap-time predictions
- Fuel-consumption sensitivity analysis
- Residual analysis
- Pit-stop time-loss estimation
- Historical race disruption adjustments

### Race Strategy Optimization

- Automated generation of alternative pit-stop strategies
- Multi-stop strategy simulation
- Strategy constraint verification
- Predicted total race-time calculation
- Strategy ranking based on predicted performance
- Historical versus optimized strategy comparison
- Potential time savings and percentage improvement calculations
- Strategy sensitivity testing

### Race Regulations System

- Expandable race-specific regulations database
- Dynamic identification of regulations by season and race
- Estimated driver-specific remaining tire life calculations
- Maximum stint length enforcement
- Minimum tire-set and compound requirement checks
- Regulatory verification status reporting

### Model Validation & Testing

- Chronological training and testing data separation
- In-sample and held-out lap-time prediction evaluation
- Mean Absolute Error (MAE)
- Root Mean Squared Error (RMSE)
- Historical race-time reconstruction
- Cross-race and cross-driver functionality testing
- Edge-case testing for zero-stop strategies and insufficient stint data
- Cumulative race-time consistency verification

### Data Visualization

- Tire degradation and lap-time performance graphs
- Regression residual analysis
- Historical versus optimized tire strategy comparison
- Predicted lap-time comparison
- Cumulative race-time comparison
- Pit-stop strategy optimization heatmaps
- Motorsport-inspired visualization design

## Example Simulation Results

| Grand Prix | Driver | Historical Pit Stops | Optimized Pit Stops | Predicted Time Savings |
|---|---|---|---|---:|
| Qatar 2023 | Max Verstappen | 17, 34, 51 | 14, 31, 48 | 3.333 s |
| Qatar 2023 | Lando Norris | 13, 27, 44 | 10, 24, 42 | 3.921 s |
| Qatar 2023 | Oscar Piastri | 12, 25, 43 | 9, 22, 40 | 5.389 s |
| Monaco 2025 | Lando Norris | 18, 49 | 21, 52 | 13.359 s |
| Qatar 2025 | Max Verstappen | 7, 32 | 7, 32 | 0.000 s |

Time savings represent model-estimated improvements within the evaluated strategy combinations rather than guaranteed real-world performance gains. Pit-stop timing is represented using modeled tire-stint boundaries.

## Model Assumptions & Limitations

- Tire degradation is approximated using linear regression.
- Fuel-related lap-time improvements are modeled using simplified assumptions.
- Alternative strategies preserve the historical tire compound sequence and number of pit stops.
- Pit-stop timing is evaluated within a three-lap window around each historical stint boundary.
- Historical race disruptions are estimated and treated as fixed delays across alternative strategies.
- Race-specific regulatory coverage is limited to the implemented database entries.
- Individual tire-life allowances are estimated using available tire-age information.
- Traffic, weather changes, driver interactions, and dynamic safety-car effects are not fully modeled.
- Optimization requires sufficient usable lap data and at least one historical pit stop.
- Historical reconstruction and held-out lap validation do not independently establish counterfactual strategy accuracy.
- Results are dependent on the availability and quality of OpenF1 data.

## Current Development

The core Python simulation engine has been implemented and tested across multiple drivers, races, seasons, and pit-stop scenarios.

The next development stage focuses on building a publicly accessible, interactive race strategy dashboard.

Planned dashboard features include:

- Interactive season, Grand Prix, and driver selection
- On-demand race strategy simulation
- Key performance indicator dashboard
- Interactive Plotly visualizations
- Historical and optimized strategy comparisons
- Race regulations information panel
- Downloadable simulation results
- Professional, team-neutral Formula 1-inspired interface
- Public deployment using Streamlit

## Data Source

Historical Formula 1 data is collected through the OpenF1 API.

https://openf1.org/

## Project Purpose

This independent project combines my interests in motorsports, data analytics, statistical modeling, optimization, and race strategy while developing practical programming, analytical, and decision-support skills.

The project demonstrates how historical motorsport data can be transformed into actionable analytical insights through data engineering, predictive modeling, optimization, and visualization.

## Example Visualization

Lap-time analysis showing tire stint performance and degradation trends using historical Formula 1 data.

![Lap Time Analysis](lap_time_analysis.jpeg)

## Author

**Om Korat**

Virginia Tech | FinTech & Business Information Technology
