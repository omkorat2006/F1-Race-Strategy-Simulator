import streamlit as st
import pandas as pd
import logging
from io import BytesIO
from zipfile import ZipFile, ZIP_DEFLATED

from simulator import (
    get_seasons,
    get_races,
    get_drivers,
    run_simulation
)

from visualizations import (
    plot_tyre_strategy,
    plot_lap_times,
    plot_tyre_degradation,
    build_race_time_comparison,
    plot_cumulative_race_time,
    plot_strategy_advantage,
    plot_strategy_heatmap,
    plot_fuel_sensitivity,
    plot_strategy_sensitivity,
    plot_validation,
    plot_accuracy_comparison,
    plot_stint_accuracy,
    plot_pit_losses,
    plot_regulation_breakdown
)


# ============================================================
# DASHBOARD CONFIGURATION
# ============================================================

st.set_page_config(
    page_title="F1 Race Strategy Simulator",
    page_icon="🏎️",
    layout="wide"
)
# ============================================================
# CUSTOM MOTORSPORT DASHBOARD STYLING
# ============================================================

st.markdown("""
<style>

/* Dashboard layout */
.block-container {
    max-width: 1600px;
    padding-top: 3rem;
    padding-bottom: 2rem;
}

/* Headings */
h1, h2, h3 {
    font-weight: 700 !important;
    letter-spacing: 0.5px;
}

/* Dashboard header */
.dashboard-header {
    border-left: 6px solid #E10600;
    padding: 12px 24px;
    margin-bottom: 20px;
}

.dashboard-label {
    color: #E10600;
    font-size: 14px;
    font-weight: 700;
    letter-spacing: 3px;
}

.dashboard-title {
    color: #F3F4F6;
    font-size: clamp(28px, 4vw, 48px);
    font-weight: 700;
    line-height: 1.2;
    margin-top: 8px;
}

.dashboard-subtitle {
    color: #9CA3AF;
    font-size: 16px;
    letter-spacing: 1px;
    margin-top: 10px;
}

/* KPI cards */
[data-testid="stMetric"] {
    background-color: #191C22;
    border: 1px solid #30343B;
    border-left: 3px solid #E10600;
    border-radius: 6px;
    padding: 18px;
    min-height: 115px;
}

/* KPI labels */
[data-testid="stMetricLabel"] {
    color: #9CA3AF;
    text-transform: uppercase;
    letter-spacing: 0.7px;
}

/* KPI values */
[data-testid="stMetricValue"] {
    color: #F3F4F6;
    font-weight: 700;
    font-variant-numeric: tabular-nums;
}

/* Navigation tabs */
.stTabs [data-baseweb="tab-list"] {
    gap: 8px;
    border-bottom: 1px solid #30343B;
    overflow-x: auto;
}

.stTabs [data-baseweb="tab"] {
    background-color: #191C22;
    border-radius: 5px 5px 0 0;
    padding: 12px 20px;
    font-weight: 600;
}

.stTabs [aria-selected="true"] {
    background-color: #292D33;
    color: #F3F4F6 !important;
    border-bottom: 3px solid #E10600;
}

/* Primary simulation button */
[data-testid="stBaseButton-primary"] {
    font-size: 17px;
    font-weight: 700;
    letter-spacing: 1px;
    min-height: 46px;
}

/* Interactive charts */
[data-testid="stPlotlyChart"] {
    border: 1px solid #30343B;
    border-radius: 6px;
    overflow: hidden;
}

/* Data tables */
[data-testid="stDataFrame"] {
    border: 1px solid #30343B;
    border-radius: 6px;
    overflow: hidden;
}

/* Expandable settings */
[data-testid="stExpander"] {
    background-color: #191C22;
    border-radius: 6px;
}

/* Section dividers */
hr {
    border-color: #30343B !important;
}

/* Captions */
[data-testid="stCaptionContainer"] {
    color: #9CA3AF;
}

/* Footer */
.dashboard-footer {
    text-align: center;
    color: #9CA3AF;
    font-size: 14px;
    padding: 24px 0;
    letter-spacing: 0.5px;
}

</style>
""", unsafe_allow_html=True)

# ============================================================
# HELPER FUNCTIONS
# ============================================================

#Formatting list values for tables and CSV exports
def format_table(data):

    data = data.copy()

    #Standardizing column names
    data.columns = data.columns.map(str)

    #Formatting list and tuple values
    for column in data.columns:

        data[column] = data[column].map(
            lambda value: ", ".join(map(str, value))
            if isinstance(value, (list, tuple))
            else value
        )

    return data


#Displaying formatted data tables
def display_table(data):

    st.dataframe(
        format_table(data).round(4),
        hide_index=True,
        width="stretch"
    )


#Displaying Plotly figures
def display_chart(fig, key):

    st.plotly_chart(
        fig,
        theme=None,
        width="stretch",
        key=key
    )


#Creating simulation summary
def create_summary(results, driver_name):

    baseline = results['baseline']
    optimization = results['optimization']
    optimal = optimization['optimal_results']
    comparison = optimization['comparison']
    validation = results['validation_accuracy']

    return pd.DataFrame([{
        'Season': results['year'],
        'Race': results['selected_race']['country_name'],
        'Session Key': results['session_key'],
        'Driver': driver_name,
        'Driver Number': results['driver_number'],
        'Total Laps': baseline['total_laps'],
        'Fuel Effect': results['fuel_effect'],
        'Optimization Window': results['pit_window'],
        'Training Fraction': results['train_fraction'],
        'Historical Pit Stops': baseline['total_pit'],
        'Optimized Pit Stops': optimal['optimal_pit'],
        'Historical Stint Lengths': baseline['stint_length'],
        'Optimized Stint Lengths': optimal['optimal_stint_length'],
        'Tyre Compounds': baseline['tyre_compound'],
        'Actual Race Time': baseline['actual_race_time'],
        'Historical Simulated Time': optimal['baseline_simulated_time'],
        'Optimized Race Time': optimal['optimal_race_time'],
        'Potential Time Savings': comparison['potential_time_savings'],
        'Percentage Improvement': comparison['percentage_improvement'],
        'Average Pit Loss': results['average_pit_loss'],
        'Total Candidates': optimization['total_candidates'],
        'Valid Strategies': optimization['valid_strategies'],
        'Mathematically Rejected': optimization['mathematical_rejected'],
        'Regulation Rejected': optimization['regulation_rejected'],
        'In-Sample MAE': results['mae'],
        'In-Sample RMSE': results['rmse'],
        'Validation MAE': validation['validation_mae'],
        'Validation RMSE': validation['validation_rmse'],
        'Regulatory Status': optimization['race_rules']['status']
    }])


#Creating downloadable simulation package
def create_download_package(results, driver_name):

    optimization = results['optimization']
    validation = results['validation_accuracy']

    files = {
        'simulation_summary.csv':
            create_summary(results, driver_name),

        'strategy_rankings.csv':
            optimization['strategy_rankings'],

        'strategy_comparison.csv':
            optimization['comparison']['strategy_comparison'],

        'cleaned_lap_data.csv':
            results['readset'],

        'historical_lap_data.csv':
            results['drive3'],

        'historical_stint_data.csv':
            results['drive4'],

        'historical_pit_data.csv':
            results['drive5'],

        'race_time_comparison.csv':
            build_race_time_comparison(results),

        'fuel_sensitivity.csv':
            results['fuel_table'],

        'strategy_sensitivity.csv':
            optimization['sensitivity_results'],

        'in_sample_accuracy.csv':
            results['stint_accuracy'],

        'validation_data.csv':
            results['validation_data'],

        'validation_accuracy.csv':
            validation['validation_stint_accuracy'],

        'accuracy_comparison.csv':
            results['accuracy_comparison'],

        'pit_loss_estimates.csv':
            results['pit_loss_results'],

        'race_regulations.csv':
            pd.DataFrame([optimization['race_rules']]),

        'regulatory_warnings.csv':
            pd.DataFrame({
                'Warning': optimization['regulation_warnings']
            })
    }

    buffer = BytesIO()

    with ZipFile(buffer, 'w', ZIP_DEFLATED) as archive:

        for filename, data in files.items():

            archive.writestr(
                filename,
                format_table(data).to_csv(index=False)
            )

    return buffer.getvalue()


# ============================================================
# DASHBOARD HEADER
# ============================================================

st.html("""
<div class="dashboard-header">
    <div class="dashboard-label">
        MOTORSPORT PERFORMANCE ANALYTICS
    </div>
    <div class="dashboard-title">
        FORMULA 1 RACE STRATEGY SIMULATOR
    </div>
    <div class="dashboard-subtitle">
        RACE STRATEGY / TYRE PERFORMANCE / PIT STOP OPTIMIZATION
    </div>
</div>
""")
st.divider()


# ============================================================
# DYNAMIC RACE CONFIGURATION
# ============================================================

st.header("Race Configuration")

col1, col2, col3 = st.columns(3)


#Selecting season
with col1:

    year = st.selectbox(
        "Season",
        options=get_seasons()[::-1]
    )


#Retrieving races
try:

    races = get_races(year)

except Exception:

    logging.exception("Race retrieval failed.")

    st.error(
        "Unable to retrieve races. "
        "Please try again later."
    )

    st.stop()


#Checking race availability
if not races:

    st.warning(
        "No completed races available for this season."
    )

    st.stop()


#Creating race options
race_options = {
    race['session_key']: race
    for race in races
}


#Selecting Grand Prix
with col2:

    session_key = st.selectbox(
        "Grand Prix",
        options=list(race_options),

        format_func=lambda key: (
            f"{race_options[key]['country_name']} - "
            f"{race_options[key]['location']}"
        ),

        key=f"race_{year}"
    )


selected_race = race_options[session_key]


#Retrieving available drivers
try:

    drivers = get_drivers(session_key)

except Exception:

    logging.exception("Driver retrieval failed.")

    st.error(
        "Unable to retrieve drivers. "
        "Please try again later."
    )

    st.stop()


#Checking driver availability
if not drivers:

    st.warning("No drivers available for this race.")

    st.stop()


#Creating driver options
driver_options = {
    driver['driver_number']: driver['full_name']
    for driver in drivers
}


#Selecting driver
with col3:

    driver_number = st.selectbox(
        "Driver",
        options=list(driver_options),

        format_func=lambda number: (
            f"{number} - {driver_options[number]}"
        ),

        key=f"driver_{session_key}"
    )


driver_name = driver_options[driver_number]


# ============================================================
# ADVANCED SIMULATION SETTINGS
# ============================================================

with st.expander("Advanced Simulation Settings"):

    settings1, settings2, settings3 = st.columns(3)

    with settings1:

        fuel_effect = st.slider(
            "Fuel Effect (s/lap)",
            min_value=0.03,
            max_value=0.07,
            value=0.05,
            step=0.01,
            format="%.2f",
            help=(
                "Estimated lap-time improvement per race lap "
                "from decreasing fuel weight."
            )
        )

    with settings2:

        pit_window = st.slider(
            "Pit Stop Optimization Window",
            min_value=1,
            max_value=5,
            value=3,
            step=1,
            help=(
                "Number of laps before and after "
                "each historical pit stop."
            )
        )

    with settings3:

        training_percentage = st.slider(
            "Model Training Percentage",
            min_value=60,
            max_value=90,
            value=80,
            step=5,
            format="%d%%",
            help=(
                "Percentage of usable stint laps used "
                "to train the validation model."
            )
        )

    st.caption(
        "Fuel effects are modeling assumptions rather than "
        "measured fuel consumption. Optimization preserves "
        "the historical number of stops and tyre sequence."
    )


fuel_effect = round(fuel_effect, 2)

train_fraction = training_percentage / 100


#Identifying current simulation configuration
configuration = (
    year,
    session_key,
    driver_number,
    fuel_effect,
    pit_window,
    train_fraction
)


#Removing outdated simulation results
if (
    st.session_state.get('simulation_configuration')
    != configuration
):

    st.session_state.pop('simulation_results', None)

    st.session_state.pop('simulation_configuration', None)


st.divider()


# ============================================================
# RUNNING THE SIMULATION ENGINE
# ============================================================

run_requested = st.button(
    "Run Strategy Simulation",
    type="primary",
    width="stretch"
)


if run_requested:

    st.session_state.pop('simulation_results', None)

    st.session_state.pop('simulation_configuration', None)

    try:

        with st.spinner(
            "Retrieving race data and optimizing strategy..."
        ):

            results = run_simulation(
                year,
                selected_race,
                driver_number,
                fuel_effect=fuel_effect,
                pit_window=pit_window,
                train_fraction=train_fraction
            )

        st.session_state['simulation_results'] = results

        st.session_state['simulation_configuration'] = configuration

    except ValueError as error:

        st.warning(
            f"Simulation unavailable: {error}"
        )

    except Exception:

        logging.exception("Simulation failed.")

        st.error(
            "The simulation could not be completed. "
            "Please try again later."
        )


# ============================================================
# DISPLAYING SIMULATION RESULTS
# ============================================================

if (
    'simulation_results' in st.session_state
    and st.session_state.get('simulation_configuration')
    == configuration
):

    results = st.session_state['simulation_results']

    baseline = results['baseline']

    optimization = results['optimization']

    optimal = optimization['optimal_results']

    comparison = optimization['comparison']

    validation = results['validation_accuracy']

    race_rules = optimization['race_rules']


    st.success("Simulation completed successfully.")


    # ========================================================
    # KEY PERFORMANCE INDICATORS
    # ========================================================

    st.header("Race Strategy Overview")

    st.caption(
        f"{year} | "
        f"{selected_race['country_name']} Grand Prix | "
        f"{driver_name}"
    )


    #Primary performance metrics
    kpi1, kpi2, kpi3, kpi4 = st.columns(4)

    kpi1.metric(
        "Potential Time Savings",
        f"{comparison['potential_time_savings']:.3f} s"
    )

    kpi2.metric(
        "Percentage Improvement",
        f"{comparison['percentage_improvement']:.4f}%"
    )

    kpi3.metric(
        "Historical Simulated Time",
        f"{optimal['baseline_simulated_time']:.3f} s"
    )

    kpi4.metric(
        "Optimized Race Time",
        f"{optimal['optimal_race_time']:.3f} s"
    )


    #Secondary performance metrics
    kpi5, kpi6, kpi7, kpi8 = st.columns(4)

    kpi5.metric(
        "Strategies Evaluated",
        f"{optimization['valid_strategies']:,}"
    )

    kpi6.metric(
        "Average Pit Loss",
        f"{results['average_pit_loss']:.3f} s"
    )

    if validation['validation_available']:

        kpi7.metric(
            "Validation MAE",
            f"{validation['validation_mae']:.4f} s"
        )

        kpi8.metric(
            "Validation RMSE",
            f"{validation['validation_rmse']:.4f} s"
        )

    else:

        kpi7.metric("Validation MAE", "N/A")

        kpi8.metric("Validation RMSE", "N/A")


    st.caption(
        f"Regulatory coverage: {race_rules['status']}"
    )

    st.caption(
        "Time savings represent modeled estimates, "
        "not guaranteed real-world improvements."
    )


    st.divider()


    # ========================================================
    # DASHBOARD NAVIGATION
    # ========================================================

    (
        strategy_tab,
        performance_tab,
        sensitivity_tab,
        validation_tab,
        regulations_tab,
        download_tab
    ) = st.tabs([
        "Strategy Analysis",
        "Performance Analysis",
        "Sensitivity Analysis",
        "Model Validation",
        "Regulations & Pit Stops",
        "Downloads"
    ])


    # ========================================================
    # TAB 1 — STRATEGY ANALYSIS
    # ========================================================

    with strategy_tab:

        st.header("Strategy Analysis")


        #Historical vs optimized tyre strategies
        st.subheader("Tyre Strategy Comparison")

        display_chart(
            plot_tyre_strategy(baseline, optimal),
            "tyre_strategy"
        )


        #Strategy comparison table
        display_table(
            comparison['strategy_comparison']
        )


        #Recommended pit-stop adjustments
        st.subheader("Pit-Stop Timing Adjustments")

        pit_stop_data = []

        for i, (historical, optimized) in enumerate(
            zip(
                baseline['total_pit'],
                optimal['optimal_pit']
            ),
            start=1
        ):

            change = optimized - historical

            if change < 0:

                recommendation = f"{abs(change)} lap(s) earlier"

            elif change > 0:

                recommendation = f"{change} lap(s) later"

            else:

                recommendation = "Unchanged"

            pit_stop_data.append({
                'Pit Stop': i,
                'Historical Lap': historical,
                'Optimized Lap': optimized,
                'Lap Change': change,
                'Recommendation': recommendation
            })


        display_table(
            pd.DataFrame(pit_stop_data)
        )


        #Historical strategy ranking
        rank_col1, rank_col2, rank_col3 = st.columns(3)

        rank_col1.metric(
            "Historical Strategy Rank",
            f"#{optimal['historical_rank']}"
        )

        rank_col2.metric(
            "Optimized Strategy Rank",
            "#1"
        )

        rank_col3.metric(
            "Historical Pit Stops",
            baseline['total_num_pit']
        )


        st.divider()


        #Cumulative race time
        st.subheader("Race-Time Comparison")

        display_chart(
            plot_cumulative_race_time(results),
            "cumulative_race_time"
        )

        st.caption(
            "Both strategies include modeled pit-stop losses "
            "and shared historical race disruptions."
        )


        #Strategy advantage graph
        display_chart(
            plot_strategy_advantage(results),
            "strategy_advantage"
        )

        st.caption(
            "Positive values indicate the optimized strategy "
            "is ahead. Negative values indicate it is behind."
        )


        st.divider()


        #Pit-stop optimization heatmap
        st.subheader("Pit-Stop Optimization Heatmap")

        display_chart(
            plot_strategy_heatmap(optimization),
            "strategy_heatmap"
        )

        st.caption(
            "Lower values indicate faster simulated strategies. "
            "Blank cells represent unavailable or rejected "
            "combinations. For strategies with more than two "
            "stops, additional stops are fixed at their "
            "optimized positions."
        )


        st.divider()


        #Interactive strategy leaderboard
        st.subheader("Strategy Leaderboard")

        rankings = optimization['strategy_rankings']

        leaderboard_count = st.selectbox(
            "Number of strategies to display",
            options=[10, 25, 50, 100],
            index=0,
            key="leaderboard_count"
        )

        display_table(
            rankings.head(leaderboard_count)
        )

        st.caption(
            f"Displaying {min(leaderboard_count, len(rankings))} "
            f"of {len(rankings):,} evaluated strategies."
        )

        st.download_button(
            "Download Complete Strategy Rankings",
            data=format_table(rankings).to_csv(index=False),
            file_name="strategy_rankings.csv",
            mime="text/csv",
            key="download_rankings"
        )


    # ========================================================
    # TAB 2 — PERFORMANCE ANALYSIS
    # ========================================================

    with performance_tab:

        st.header("Performance Analysis")


        #Lap-time performance
        st.subheader("Actual vs. Predicted Lap Times")

        display_chart(
            plot_lap_times(results['readset']),
            "lap_times"
        )

        st.caption(
            "In-sample predictions are based on cleaned "
            "historical racing laps. First laps, pit-in laps, "
            "pit-out laps and unusually slow laps are excluded."
        )


        #Historical lap data summary
        performance1, performance2, performance3 = st.columns(3)

        performance1.metric(
            "Recorded Lap Records",
            len(results['drive3'])
        )

        performance2.metric(
            "Usable Racing Laps",
            len(results['readset'])
        )

        performance3.metric(
            "Unusually Slow Laps",
            len(results['slow_lap_numbers'])
        )


        st.divider()


        #Tyre degradation graph
        st.subheader("Tyre Degradation Analysis")

        display_chart(
            plot_tyre_degradation(results['readset']),
            "tyre_degradation"
        )

        st.caption(
            "Lap times are adjusted using the selected fuel-effect "
            "assumption to estimate tyre degradation."
        )


        #Degradation rate metrics
        st.markdown("**Estimated Degradation Rates**")

        degradation_models = results['stint_data2']

        degradation_columns = st.columns(
            min(len(degradation_models), 4)
        )

        degradation_data = []

        for i, (stint_number, fit) in enumerate(
            degradation_models.items()
        ):

            compound = results['readset'].loc[
                results['readset']['stint_number'] == stint_number,
                'compound'
            ].iloc[0]

            degradation_columns[
                i % len(degradation_columns)
            ].metric(
                f"Stint {stint_number} - {compound.title()}",
                f"{fit[0]:+.4f} s/lap"
            )

            degradation_data.append({
                'Stint': stint_number,
                'Compound': compound,
                'Degradation Rate (s/lap)': fit[0],
                'Regression Intercept': fit[1]
            })


        display_table(
            pd.DataFrame(degradation_data)
        )

        st.caption(
            "Positive slopes represent increasing adjusted lap "
            "times. Negative slopes may reflect improving pace "
            "or other factors affecting the regression model."
        )


        st.divider()


        #Historical stint information
        st.subheader("Historical Stint Data")

        display_table(
            results['drive4'][[
                'stint_number',
                'compound',
                'lap_start',
                'lap_end',
                'tyre_age_at_start'
            ]]
        )


        #Cleaned lap data
        with st.expander("View Cleaned Lap Data"):

            display_table(
                results['readset'][[
                    'lap_number',
                    'lap_duration',
                    'stint_number',
                    'compound',
                    'stint_lap',
                    'tyre_age',
                    'adjusted_lap_time',
                    'predicted_lap_time',
                    'error'
                ]]
            )


        #Removed lap information
        with st.expander("View Unusually Slow Laps"):

            if baseline['slow_lap_data'].empty:

                st.info("No unusually slow laps detected.")

            else:

                display_table(
                    baseline['slow_lap_data'][[
                        'lap_number',
                        'compound',
                        'lap_duration',
                        'predicted_lap_time',
                        'time_loss'
                    ]]
                )


    # ========================================================
    # TAB 3 — SENSITIVITY ANALYSIS
    # ========================================================

    with sensitivity_tab:

        st.header("Fuel Sensitivity Analysis")

        st.caption(
            f"Selected fuel-effect assumption: "
            f"{results['fuel_effect']:.2f} s/lap"
        )


        #Fuel degradation sensitivity
        st.subheader("Tyre Degradation Sensitivity")

        display_chart(
            plot_fuel_sensitivity(results),
            "fuel_sensitivity"
        )

        display_table(
            results['fuel_table']
        )


        st.divider()


        #Strategy sensitivity
        st.subheader("Strategy Sensitivity")

        display_chart(
            plot_strategy_sensitivity(results),
            "strategy_sensitivity"
        )

        sensitivity = optimization['sensitivity_results']

        display_table(sensitivity)


        #Evaluating strategy robustness
        unique_strategies = {
            tuple(pits)
            for pits in sensitivity['Optimal Pit Stops']
        }


        sensitivity1, sensitivity2, sensitivity3 = st.columns(3)

        sensitivity1.metric(
            "Fuel Scenarios Tested",
            len(sensitivity)
        )

        sensitivity2.metric(
            "Unique Optimal Strategies",
            len(unique_strategies)
        )

        sensitivity3.metric(
            "Maximum Modeled Savings",
            f"{sensitivity['Potential Time Savings'].max():.3f} s"
        )


        if len(unique_strategies) == 1:

            st.success(
                "The recommended pit-stop timing remains "
                "consistent across all tested fuel assumptions."
            )

        else:

            st.warning(
                "The recommended pit-stop timing changes "
                "under different fuel assumptions."
            )


        st.caption(
            "This analysis measures sensitivity to the tested "
            "fuel-effect assumptions only. Historical disruption "
            "losses are held constant across scenarios."
        )


    # ========================================================
    # TAB 4 — MODEL VALIDATION
    # ========================================================

    with validation_tab:

        st.header("Model Validation")

        st.caption(
            "Chronological training and testing split "
            "within each eligible tyre stint."
        )


        validation1, validation2, validation3, validation4 = (
            st.columns(4)
        )

        validation1.metric(
            "Training Fraction",
            f"{results['train_fraction'] * 100:.0f}%"
        )

        validation2.metric(
            "Testing Fraction",
            f"{(1 - results['train_fraction']) * 100:.0f}%"
        )

        validation3.metric(
            "Validated Stints",
            validation['validated_stints']
        )

        validation4.metric(
            "Testing Laps",
            validation['total_testing_laps']
        )


        if validation['validation_available']:

            validation5, validation6 = st.columns(2)

            validation5.metric(
                "Held-Out MAE",
                f"{validation['validation_mae']:.4f} s"
            )

            validation6.metric(
                "Held-Out RMSE",
                f"{validation['validation_rmse']:.4f} s"
            )


            #Held-out predictions
            st.subheader("Held-Out Lap-Time Predictions")

            display_chart(
                plot_validation(results),
                "validation_predictions"
            )


            st.divider()


            #Accuracy comparison
            st.subheader("Model Accuracy Comparison")

            display_chart(
                plot_accuracy_comparison(results),
                "accuracy_comparison"
            )

            display_table(
                results['accuracy_comparison']
            )


            st.divider()


            #Individual stint validation
            st.subheader("Individual Stint Accuracy")

            display_chart(
                plot_stint_accuracy(results),
                "stint_accuracy"
            )

            display_table(
                validation['validation_stint_accuracy']
            )

        else:

            st.warning(
                "Insufficient data for held-out model validation."
            )


        #Skipped stints
        if validation['skipped_stints']:

            st.warning(
                "Stints skipped because of insufficient data: "
                + ", ".join(
                    map(str, validation['skipped_stints'])
                )
            )


        st.divider()


        #Historical race reconstruction accuracy
        st.subheader("Historical Race-Time Reconstruction")

        reconstruction1, reconstruction2 = st.columns(2)

        reconstruction1.metric(
            "In-Sample MAE",
            f"{results['mae']:.4f} s"
        )

        reconstruction2.metric(
            "In-Sample RMSE",
            f"{results['rmse']:.4f} s"
        )


        reconstruction3, reconstruction4 = st.columns(2)

        reconstruction3.metric(
            "Actual Recorded Race Time",
            f"{baseline['actual_race_time']:.3f} s"
        )

        reconstruction4.metric(
            "Reconstructed Race Time",
            f"{baseline['predict_race_time']:.3f} s"
        )


        reconstruction5, reconstruction6 = st.columns(2)

        reconstruction5.metric(
            "Reconstruction Error",
            f"{baseline['race_time_error']:.3f} s"
        )

        reconstruction6.metric(
            "Reconstruction Percentage Error",
            f"{baseline['percentage_error']:.4f}%"
        )


        with st.expander("View In-Sample Stint Accuracy"):

            display_table(
                results['stint_accuracy']
            )


        st.caption(
            "Held-out validation evaluates later cleaned laps "
            "within each stint. Historical reconstruction includes "
            "observed race-time corrections and is not an "
            "independent prediction of race completion time."
        )


    # ========================================================
    # TAB 5 — RACE REGULATIONS AND PIT STOPS
    # ========================================================

    with regulations_tab:

        st.header("Race Regulations & Pit-Stop Analysis")


        #Regulatory coverage
        st.subheader("Regulatory Coverage")

        st.metric(
            "Regulatory Status",
            race_rules['status']
        )

        st.write(
            race_rules['notes']
            or "No additional regulatory notes available."
        )

        if race_rules['source']:

            st.caption(
                f"Recorded source: {race_rules['source']}"
            )


        #Regulation warning messages
        for warning in optimization['regulation_warnings']:

            st.warning(warning)


        st.caption(
            "The regulations database contains selected historical "
            "restrictions and does not certify full FIA compliance."
        )


        #Displaying recorded regulations
        regulation_table = pd.DataFrame({
            'Restriction': [
                'Maximum Tyre Life',
                'Previous Usage Credit',
                'Minimum Tyre Sets',
                'Minimum Dry Compounds'
            ],

            'Recorded Value': [
                race_rules['max_tyre_life'],
                race_rules['tyre_age_credit'],
                race_rules['min_tyre_sets'],
                race_rules['min_dry_compounds']
            ]
        })

        regulation_table['Recorded Value'] = (
            regulation_table['Recorded Value'].apply(
                lambda value: "Not recorded"
                if pd.isna(value)
                else str(value)
            )
        )

        display_table(regulation_table)


        st.divider()


        #Strategy eligibility breakdown
        st.subheader("Strategy Eligibility")

        regulation1, regulation2, regulation3, regulation4 = (
            st.columns(4)
        )

        regulation1.metric(
            "Total Candidates",
            f"{optimization['total_candidates']:,}"
        )

        regulation2.metric(
            "Accepted Strategies",
            f"{optimization['valid_strategies']:,}"
        )

        regulation3.metric(
            "Mathematically Rejected",
            f"{optimization['mathematical_rejected']:,}"
        )

        regulation4.metric(
            "Regulation Rejected",
            f"{optimization['regulation_rejected']:,}"
        )


        display_chart(
            plot_regulation_breakdown(optimization),
            "regulation_breakdown"
        )


        #Driver-specific maximum tyre life
        limits = optimization['max_stint_lengths']

        if limits is not None:

            st.subheader("Driver-Specific Tyre Restrictions")

            restriction_data = pd.DataFrame({
                'Stint': range(1, len(limits) + 1),

                'Compound': baseline['tyre_compound'],

                'Historical Length': baseline['stint_length'],

                'Optimized Length': optimal['optimal_stint_length'],

                'Maximum Permitted Length': limits
            })

            restriction_data['Remaining Optimized Laps'] = (
                restriction_data['Maximum Permitted Length']
                - restriction_data['Optimized Length']
            )

            display_table(restriction_data)

        else:

            st.info(
                "No maximum tyre-life restriction is recorded "
                "for the selected race."
            )


        st.divider()


        #Pit-stop loss analysis
        st.subheader("Pit-Stop Time Loss Analysis")

        display_chart(
            plot_pit_losses(results),
            "pit_losses"
        )


        #Pit-stop estimation table
        pit_loss_table = results['pit_loss_results'].copy()

        pit_loss_table['Included in Average'] = [
            (
                pd.notna(loss)
                and loss > 0
                and lap not in results['affected_pit_out_laps']
            )
            for lap, loss in zip(
                pit_loss_table['lap_number'],
                pit_loss_table['pit_loss']
            )
        ]

        display_table(pit_loss_table)


        st.caption(
            "Pit-stop losses are estimated using surrounding "
            "historical lap times. Contaminated or invalid "
            "estimates are excluded from the representative average."
        )


        st.divider()


        #Historical race disruption analysis
        st.subheader("Historical Race-Time Adjustments")

        adjustment1, adjustment2, adjustment3 = st.columns(3)

        adjustment1.metric(
            "First Lap Loss",
            f"{baseline['First_Lap_Loss']:.3f} s"
        )

        adjustment2.metric(
            "Unusually Slow Lap Loss",
            f"{baseline['total_slow_lap_loss']:.3f} s"
        )

        adjustment3.metric(
            "Additional Pit Delay",
            f"{baseline['total_pit_disruption_loss']:.3f} s"
        )


        if results['affected_pit_out_laps']:

            st.write(
                "Affected pit-out laps: "
                + ", ".join(
                    map(str, results['affected_pit_out_laps'])
                )
            )


        if baseline['pit_disruption_losses']:

            disruption_table = pd.DataFrame([
                {
                    'Pit-Out Lap': lap,
                    'Additional Time Loss': loss
                }

                for lap, loss in
                baseline['pit_disruption_losses'].items()
            ])

            display_table(disruption_table)


    # ========================================================
    # TAB 6 — DOWNLOADABLE RESULTS
    # ========================================================

    with download_tab:

        st.header("Download Simulation Results")

        st.write(
            "Export the selected simulation results for "
            "additional analysis, reporting or documentation."
        )


        #Creating unique download filename
        filename_prefix = (
            f"F1_{year}_{session_key}_{driver_number}"
        )


        #Simulation summary download
        summary = create_summary(results, driver_name)

        st.subheader("Simulation Summary")

        st.caption(
            "Key performance indicators, selected parameters, "
            "historical strategy and optimized strategy."
        )

        st.download_button(
            "Download Simulation Summary",
            data=format_table(summary).to_csv(index=False),
            file_name=f"{filename_prefix}_summary.csv",
            mime="text/csv",
            key="download_summary"
        )


        st.divider()


        #Individual dataset downloads
        st.subheader("Individual Datasets")

        download_options = {
            'Strategy Rankings':
                optimization['strategy_rankings'],

            'Strategy Comparison':
                comparison['strategy_comparison'],

            'Cleaned Lap Data':
                results['readset'],

            'Fuel Sensitivity':
                results['fuel_table'],

            'Strategy Sensitivity':
                optimization['sensitivity_results'],

            'Validation Data':
                results['validation_data'],

            'Validation Accuracy':
                validation['validation_stint_accuracy'],

            'Pit-Stop Losses':
                results['pit_loss_results'],

            'Historical Stint Data':
                results['drive4']
        }


        selected_download = st.selectbox(
            "Select dataset",
            options=list(download_options)
        )

        download_data = download_options[selected_download]

        if download_data.empty:

            st.info(
                "No data is available for this dataset."
            )

        else:

            display_table(
                download_data.head(10)
            )

            st.download_button(
                f"Download {selected_download}",
                data=format_table(download_data).to_csv(index=False),
                file_name=(
                    f"{filename_prefix}_"
                    f"{selected_download.lower().replace(' ', '_')}.csv"
                ),
                mime="text/csv",
                key="download_selected_dataset"
            )


        st.divider()


        #Complete downloadable package
        st.subheader("Complete Simulation Package")

        st.write(
            "Download the complete simulation report, "
            "including historical data, strategy rankings, "
            "lap-time comparisons, model validation, "
            "fuel sensitivity and regulatory information."
        )

        if st.button(
            "Prepare Complete Download Package",
            key="prepare_package"
        ):

            with st.spinner("Preparing simulation files..."):

                package = create_download_package(
                    results,
                    driver_name
                )

            st.session_state['download_package'] = package

            st.session_state['download_configuration'] = configuration


        if (
            st.session_state.get('download_configuration')
            == configuration
        ):

            st.download_button(
                "Download Complete Simulation Package (.zip)",
                data=st.session_state['download_package'],
                file_name=f"{filename_prefix}_complete.zip",
                mime="application/zip",
                key="download_complete_package"
            )


# ============================================================
# HANDLING UNAVAILABLE SIMULATION RESULTS
# ============================================================

elif not run_requested:

    st.info(
        "Select a season, race and driver to begin "
        "strategy optimization."
    )


# ============================================================
# DASHBOARD FOOTER
# ============================================================

st.divider()

st.markdown("""
<div class="dashboard-footer">
    <strong>DEVELOPED BY OM KORAT</strong><br>
    Powered by OpenF1 | Python | Streamlit | Plotly
    <br><br>
    Independent motorsport analytics project for educational
    and research purposes. Not affiliated with Formula 1 or the FIA.
</div>
""", unsafe_allow_html=True)