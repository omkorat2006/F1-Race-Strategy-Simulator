#Formula 1 Race Strategy & Pit Stop Optimization Simulator
#Backend Simulation Engine
#Developed by Om Korat

#Importing required libraries
import pandas as pd
import numpy as np
import requests
import time
import json
import streamlit as st
from urllib.request import urlopen
from urllib.parse import urlencode
from urllib.error import HTTPError
from itertools import product
from pathlib import Path

#OpenF1 API configuration
BASE_URL = "https://api.openf1.org/v1"
#Retrieving data from OpenF1
def get_data(endpoint, parameters):
    url = f"{BASE_URL}/{endpoint}?{urlencode(parameters)}"

    for attempt in range(3):
        time.sleep(2)

        try:
            with urlopen(url, timeout=20) as response:
                return json.loads(response.read().decode("utf-8"))

        except HTTPError as error:

            if error.code == 401:
                raise ValueError(
                    "Race data is currently unavailable or requires authentication."
                ) from error

            elif error.code == 429 and attempt < 2:
                retry_after = error.headers.get("Retry-After", "")

                wait_time = 5 * (2 ** attempt)

                if retry_after.isdigit():
                    wait_time = max(wait_time, int(retry_after))

                if wait_time > 30:
                    raise

                time.sleep(wait_time)

            else:
                raise
#Retrieving available seasons
def get_seasons():
    current_year = pd.Timestamp.now(tz='UTC').year

    return list(range(2023, current_year + 1))
#Retrieving available races
@st.cache_data(ttl=3600, max_entries=32, show_spinner=False)
def get_races(year):
    sessions = get_data("sessions", {
        "year": year,
        "session_name": "Race"
    })

    current_time = pd.Timestamp.now(tz='UTC')

    races = [
        session for session in sessions
        if not session.get('is_cancelled', False)
        and pd.to_datetime(session['date_end'], utc=True) < current_time
    ]

    return sorted(races, key=lambda race: race['date_start'])
#Retrieving drivers from selected race
@st.cache_data(ttl=86400, max_entries=256, show_spinner=False)
def get_drivers(session_key):
    drivers = get_data("drivers", {
        "session_key": session_key
    })

    return sorted(drivers, key=lambda driver: driver['full_name'])
#Retrieving historical race data
@st.cache_data(ttl=86400, max_entries=128, show_spinner=False)
def get_race_data(session_key, driver_number):

    parameters = {
        "session_key": session_key,
        "driver_number": driver_number
    }

    #Retrieving lap and stint data
    laps = get_data("laps", parameters)
    stints = get_data("stints", parameters)

    #Retrieving pit-stop data
    try:
        pits = get_data("pit", parameters)

    except HTTPError as error:
        if error.code == 404:
            pits = []
        else:
            raise

    #Converting data into DataFrames
    drive3 = pd.DataFrame(laps)
    drive4 = pd.DataFrame(stints)
    drive5 = pd.DataFrame(pits)

    #Verifying data availability
    if drive3.empty:
        raise ValueError("No lap data available for the selected driver and race.")

    if drive4.empty:
        raise ValueError("No stint data available for the selected driver and race.")

    return drive3, drive4, drive5
#Cleaning historical race data
def clean_race_data(drive3, drive4, drive5):

    #Creating independent copies
    drive3 = drive3.copy()
    drive4 = drive4.copy()
    drive5 = drive5.copy()

    #Verifying required columns
    required_lap_columns = [
        'session_key', 'driver_number', 'lap_number',
        'lap_duration', 'is_pit_out_lap'
    ]

    required_stint_columns = [
        'session_key', 'driver_number', 'stint_number',
        'lap_start', 'lap_end', 'compound', 'tyre_age_at_start'
    ]

    if not all(col in drive3.columns for col in required_lap_columns):
        raise ValueError("Lap data is missing required columns.")

    if not all(col in drive4.columns for col in required_stint_columns):
        raise ValueError("Stint data is missing required columns.")

        #Removing duplicate records
    drive3 = drive3.drop_duplicates(
        subset=['session_key', 'driver_number', 'lap_number']
    )

    drive4 = drive4.drop_duplicates(
        subset=['session_key', 'driver_number', 'stint_number']
    )

    if not drive5.empty:
        drive5 = drive5.drop_duplicates()

    #Ordering the data
    drive3 = drive3.sort_values('lap_number').reset_index(drop=True)
    drive4 = drive4.sort_values('stint_number').reset_index(drop=True)

    if not drive5.empty:
        drive5 = drive5.sort_values('lap_number').reset_index(drop=True)

    #Identifying laps to exclude from regression
    first_lap = drive3['lap_number'] == 1
    pit_out = drive3['is_pit_out_lap'] == True

    pit_in_numbers = drive3.loc[pit_out, 'lap_number'] - 1
    pit_in = drive3['lap_number'].isin(pit_in_numbers)

    #Filtering laps
    clean_laps = drive3[~(first_lap | pit_out | pit_in)].copy()

    clean_laps = clean_laps.dropna(subset=['lap_duration'])

    if clean_laps.empty:
        raise ValueError("No usable lap data available.")

    clean_laps = clean_laps.reset_index(drop=True)

    return drive3, drive4, drive5, clean_laps
#Combining lap and stint data
def combine_race_data(clean_laps, drive4):

    #Merging lap and stint information
    combine_data = clean_laps.merge(
        drive4,
        on=['session_key', 'driver_number'],
        how='inner'
    )

    #Matching each lap to its correct stint
    combine_data = combine_data[
        (combine_data['lap_number'] >= combine_data['lap_start']) &
        (combine_data['lap_number'] <= combine_data['lap_end'])
    ].copy()

    #Calculating lap position within each stint
    combine_data['stint_lap'] = (
        combine_data['lap_number'] -
        combine_data['lap_start'] + 1
    )

    #Ordering the combined data
    combine_data = combine_data.sort_values(
        'lap_number'
    ).reset_index(drop=True)

    #Verifying combined data
    if combine_data.empty:
        raise ValueError("No matching lap and stint data available.")

    if combine_data['lap_number'].duplicated().any():
        raise ValueError("Overlapping stint boundaries detected.")

    if len(combine_data) != len(clean_laps):
        raise ValueError("Some usable laps could not be matched to a stint.")

    return combine_data
#Filtering unusually slow laps
def filter_slow_laps(combine_data):

    combine_data = combine_data.copy()

    #Calculating median lap time per stint
    stint_median = combine_data.groupby(
        'stint_number'
    )['lap_duration'].transform('median')

    #Identifying unusually slow laps
    slow_laps = combine_data['lap_duration'] > (stint_median * 1.15)

    #Recording removed laps
    slow_lap_numbers = combine_data.loc[
        slow_laps, 'lap_number'
    ].tolist()

    #Removing unusually slow laps
    readset = combine_data[~slow_laps].copy()

    readset = readset.reset_index(drop=True)

    if readset.empty:
        raise ValueError("No usable laps remaining after filtering.")

    return readset, slow_lap_numbers
#Modeling tyre degradation and fuel effects
def model_performance(readset, drive4, fuel_effect=0.05):

    readset = readset.copy()

    #Calculating tyre age
    readset['tyre_age'] = (
        readset['tyre_age_at_start'] +
        readset['stint_lap'] - 1
    )

    #Calculating fuel effects
    readset['fuel_laps_burned'] = readset['lap_number'] - 1

    readset['adjusted_lap_time'] = (
        readset['lap_duration'] +
        readset['fuel_laps_burned'] * fuel_effect
    )

    #Verifying sufficient regression data
    historical_stints = sorted(drive4['stint_number'].unique())

    usable_laps_per_stint = (
        readset.dropna(subset=['stint_lap', 'adjusted_lap_time'])
        .groupby('stint_number')['stint_lap']
        .nunique()
        .reindex(historical_stints, fill_value=0)
    )

    insufficient_stints = usable_laps_per_stint[
        usable_laps_per_stint < 2
    ]

    if not insufficient_stints.empty:
        raise ValueError(
            f"Insufficient usable lap data for stints "
            f"{insufficient_stints.index.tolist()}. "
            "Reliable strategy optimization is unavailable."
        )

    #Calculating regression coefficients
    stint_data2 = {}

    for stint_number, stints in readset.groupby('stint_number'):

        fit2 = np.polyfit(
            stints['stint_lap'],
            stints['adjusted_lap_time'],
            1
        )

        stint_data2[stint_number] = fit2

    return readset, stint_data2
#Fuel sensitivity analysis
def fuel_sensitivity_analysis(readset, drive4,
                              fuel_scenarios=(0.03, 0.05, 0.07)):

    stint_data3 = []
    sensitivity_models = {}

    for fuel in fuel_scenarios:

        _, fuel_models = model_performance(
            readset, drive4, fuel_effect=fuel
        )

        sensitivity_models[fuel] = fuel_models

        for stint_number, fit in fuel_models.items():

            compound = drive4.loc[
                drive4['stint_number'] == stint_number,
                'compound'
            ].iloc[0]

            stint_data3.append({
                'Stint': f"{stint_number} - {compound.title()}",
                'Fuel Effect': fuel,
                'Slope': fit[0]
            })

    scenario = pd.DataFrame(stint_data3)

    table = scenario.pivot(
        index='Stint',
        columns='Fuel Effect',
        values='Slope'
    ).reset_index()

    return table, sensitivity_models
#Predicting lap times
def predict_lap_times(readset, stint_data2, fuel_effect=0.05):

    readset = readset.copy()

    #Creating predicted lap time column
    readset['predicted_lap_time'] = np.nan

    #Predicting lap times for each stint
    for stint_number, stints in readset.groupby('stint_number'):

        if stint_number not in stint_data2:
            raise ValueError(
                f"Missing regression model for stint {stint_number}."
            )

        slope, intercept = stint_data2[stint_number]

        predicted_laps = (
            slope * stints['stint_lap']
            + intercept
            - fuel_effect * (stints['lap_number'] - 1)
        )

        readset.loc[
            stints.index, 'predicted_lap_time'
        ] = predicted_laps

    #Verifying predicted lap times
    if not np.isfinite(readset['predicted_lap_time']).all():
        raise ValueError("Invalid predicted lap times.")

    #Calculating prediction errors
    readset['error'] = (
        readset['lap_duration'] -
        readset['predicted_lap_time']
    )

    return readset
#Calculating model accuracy
def calculate_model_accuracy(readset):

    errors = readset['error']

    #Verifying prediction errors
    if errors.empty or not np.isfinite(errors).all():
        raise ValueError("Invalid prediction errors.")

    #Calculating overall accuracy
    mae = np.mean(np.abs(errors))
    rmse = np.sqrt(np.mean(errors ** 2))

    #Calculating accuracy per stint
    stint_accuracy = []

    for stint_number, stints in readset.groupby('stint_number'):

        stint_errors = stints['error']

        stint_accuracy.append({
            'Stint': stint_number,
            'Compound': stints['compound'].iloc[0],
            'Usable Laps': len(stints),
            'MAE': np.mean(np.abs(stint_errors)),
            'RMSE': np.sqrt(np.mean(stint_errors ** 2))
        })

    stint_accuracy = pd.DataFrame(stint_accuracy)

    return mae, rmse, stint_accuracy
#Estimating pit-stop time losses
def estimate_pit_loss(drive3, drive4, slow_lap_numbers):

    #Identifying pit-out laps
    pit_out_laps = drive3.loc[
        drive3['is_pit_out_lap'] == True, 'lap_number'
    ].astype(int).tolist()

    lap_times = drive3.set_index('lap_number')['lap_duration']

    pit_loss_data = []
    affected_pit_out_laps = []

    #Calculating time loss for each pit stop
    for pit_lap in pit_out_laps:

        reference_laps = [
            pit_lap - 2,
            pit_lap - 1,
            pit_lap,
            pit_lap + 1
        ]

        #Identifying contaminated estimates
        affected = any(
            lap in slow_lap_numbers for lap in reference_laps
        )

        if affected:
            affected_pit_out_laps.append(pit_lap)

        #Retrieving the four required lap times
        times = pd.to_numeric(
            lap_times.reindex(reference_laps),
            errors='coerce'
        )

        if not np.isfinite(times).all():
            pit_loss = np.nan

        else:
            pit_loss = (
                times.iloc[1] + times.iloc[2]
                - times.iloc[0] - times.iloc[3]
            )

        pit_loss_data.append({
            'lap_number': pit_lap,
            'pit_loss': pit_loss
        })

    pit_loss_results = pd.DataFrame(
        pit_loss_data,
        columns=['lap_number', 'pit_loss']
    )

    #Filtering contaminated pit-loss estimates
    clean_pit_losses = pit_loss_results[
        ~pit_loss_results['lap_number'].isin(
            affected_pit_out_laps
        )
    ].copy()

    clean_pit_losses['pit_loss'] = pd.to_numeric(
        clean_pit_losses['pit_loss'], errors='coerce'
    )

    clean_pit_losses = clean_pit_losses[
        np.isfinite(clean_pit_losses['pit_loss'])
        & (clean_pit_losses['pit_loss'] > 0)
    ]

    #Verifying pit-stop availability
    if not pit_out_laps and len(drive4) == 1:
        average_pit_loss = 0.0

    elif clean_pit_losses.empty:
        raise ValueError(
            "No reliable pit-stop loss estimates available."
        )

    else:
        average_pit_loss = clean_pit_losses['pit_loss'].mean()

    return pit_loss_results, average_pit_loss, affected_pit_out_laps
#Reconstructing historical race time
def reconstruct_race_time(drive3, drive4, stint_data2,
                          average_pit_loss, slow_lap_numbers,
                          affected_pit_out_laps, fuel_effect=0.05):

    #Identifying historical strategy
    ordered_stints = drive4.sort_values('stint_number')

    total_laps = int(ordered_stints['lap_end'].max())

    total_pit = ordered_stints['lap_end'].iloc[:-1].astype(int).tolist()

    total_num_pit = len(total_pit)

    tyre_compound = ordered_stints['compound'].tolist()

    stint_length = (
        ordered_stints['lap_end'] -
        ordered_stints['lap_start'] + 1
    ).astype(int).tolist()

    #Verifying historical strategy
    if total_num_pit == 0:
        raise ValueError(
            "No pit stops detected. Pit-stop timing optimization "
            "is unavailable for this driver and race."
        )

    if any(length <= 0 for length in stint_length):
        raise ValueError("Invalid historical stint lengths.")

    if sum(stint_length) != total_laps:
        raise ValueError("Historical stint lengths are inconsistent.")

    recorded_pit_outs = drive3.loc[
        drive3['is_pit_out_lap'] == True, 'lap_number'
    ]

    if len(recorded_pit_outs) != total_num_pit:
        raise ValueError("Pit-stop and stint records are inconsistent.")

    #Preparing complete historical lap data
    baseline_laps = drive3[
        drive3['lap_number'] <= total_laps
    ].copy()

    baseline_laps = baseline_laps.sort_values('lap_number')

    if baseline_laps['lap_number'].tolist() != list(
        range(1, total_laps + 1)
    ):
        raise ValueError("Historical lap records are incomplete.")

    if not np.isfinite(baseline_laps['lap_duration']).all():
        raise ValueError("Missing or invalid historical lap durations.")

    #Predicting historical lap times
    combine_data2 = combine_race_data(baseline_laps, drive4)

    combine_data2 = predict_lap_times(
        combine_data2, stint_data2, fuel_effect
    )

    #Calculating first lap loss
    First_Lap_Loss = combine_data2['error'].iloc[0]

    #Calculating unusually slow lap losses
    slow_lap_data = combine_data2[
        combine_data2['lap_number'].isin(slow_lap_numbers)
    ].copy()

    slow_lap_data['time_loss'] = slow_lap_data['error']

    total_slow_lap_loss = slow_lap_data['time_loss'].sum()

    #Calculating additional pit-related disruptions
    pit_disruption_losses = {}

    accounted_laps = {1, *slow_lap_numbers}

    for pit_lap in affected_pit_out_laps:

        pit_pair = combine_data2[
            combine_data2['lap_number'].isin(
                [pit_lap - 1, pit_lap]
            )
        ].copy()

        if (len(pit_pair) != 2
            or pit_pair['lap_number'].isin(accounted_laps).any()):

            raise ValueError(
                "Unable to isolate additional pit-related delays."
            )

        observed_loss = pit_pair['error'].sum()

        additional_loss = max(
            0, observed_loss - average_pit_loss
        )

        pit_disruption_losses[int(pit_lap)] = additional_loss

        accounted_laps.update(pit_pair['lap_number'])

    total_pit_disruption_loss = sum(
        pit_disruption_losses.values()
    )

    #Calculating historical race completion times
    predict_race_time = (
        combine_data2['predicted_lap_time'].sum()
        + (total_num_pit * average_pit_loss)
        + First_Lap_Loss
        + total_slow_lap_loss
        + total_pit_disruption_loss
    )

    actual_race_time = combine_data2['lap_duration'].sum()

    race_time_error = abs(actual_race_time - predict_race_time)

    percentage_error = (
        race_time_error / actual_race_time
    ) * 100

    #Returning historical race results
    return {
        'total_laps': total_laps,
        'total_pit': total_pit,
        'total_num_pit': total_num_pit,
        'tyre_compound': tyre_compound,
        'stint_length': stint_length,
        'combine_data2': combine_data2,
        'average_pit_loss': average_pit_loss,
        'First_Lap_Loss': First_Lap_Loss,
        'slow_lap_data': slow_lap_data,
        'total_slow_lap_loss': total_slow_lap_loss,
        'pit_disruption_losses': pit_disruption_losses,
        'total_pit_disruption_loss': total_pit_disruption_loss,
        'predict_race_time': predict_race_time,
        'actual_race_time': actual_race_time,
        'race_time_error': race_time_error,
        'percentage_error': percentage_error
    }
#Generating alternative pit-stop strategies
def generate_strategies(baseline, pit_window=3):

    total_pit = baseline['total_pit']
    total_laps = baseline['total_laps']

    #Verifying optimization availability
    if not total_pit:
        raise ValueError("No pit stops available for optimization.")

    if not isinstance(pit_window, int) or pit_window < 0:
        raise ValueError("Invalid pit-stop optimization window.")

    #Creating alternative pit-stop ranges
    pit_ranges = []

    for pit in total_pit:
        pit_ranges.append(
            range(pit - pit_window, pit + pit_window + 1)
        )

    #Calculating total possible combinations
    total_candidates = (2 * pit_window + 1) ** len(total_pit)

    if total_candidates > 100000:
        raise ValueError(
            "Too many strategy combinations. "
            "Reduce the pit-stop optimization window."
        )

    #Generating alternative strategies
    alt_strat = []
    alt_stint_length = []

    for strategy in product(*pit_ranges):

        strategy = list(strategy)

        #Verifying pit-stop boundaries
        if not all(0 < pit < total_laps for pit in strategy):
            continue

        if not all(
            strategy[i] < strategy[i + 1]
            for i in range(len(strategy) - 1)
        ):
            continue

        #Calculating alternative stint lengths
        lap_boundaries = [0] + strategy + [total_laps]

        stint_lengths = [
            lap_boundaries[i + 1] - lap_boundaries[i]
            for i in range(len(lap_boundaries) - 1)
        ]

        if all(length > 0 for length in stint_lengths):
            alt_strat.append(strategy)
            alt_stint_length.append(stint_lengths)

    if not alt_strat:
        raise ValueError("No feasible alternative strategies available.")

    return alt_strat, alt_stint_length, total_candidates
#Simulating alternative race completion times
def simulate_strategies(alt_stint_length, baseline,
                        stint_data2, fuel_effect=0.05):

    predicted_race_times = []

    historical_stints = sorted(
        baseline['combine_data2']['stint_number'].unique()
    )

    #Calculating shared historical time losses
    fixed_time_loss = (
        baseline['total_num_pit'] * baseline['average_pit_loss']
        + baseline['First_Lap_Loss']
        + baseline['total_slow_lap_loss']
        + baseline['total_pit_disruption_loss']
    )

    #Simulating each alternative strategy
    for strategy_lengths in alt_stint_length:

        if len(strategy_lengths) != len(historical_stints):
            raise ValueError("Incorrect number of stints.")

        if any(length <= 0 for length in strategy_lengths):
            raise ValueError("Invalid strategy stint lengths.")

        if sum(strategy_lengths) != baseline['total_laps']:
            raise ValueError("Incorrect strategy race distance.")

        predicted_time = 0.0
        race_lap = 1

        #Simulating each tyre stint
        for stint_number, length in zip(
            historical_stints, strategy_lengths
        ):

            slope, intercept = stint_data2[stint_number]

            stint_laps = np.arange(1, length + 1)

            race_laps = np.arange(
                race_lap, race_lap + length
            )

            #Predicting individual lap times
            predicted_laps = (
                slope * stint_laps
                + intercept
                - fuel_effect * (race_laps - 1)
            )

            if (not np.isfinite(predicted_laps).all()
                or (predicted_laps <= 0).any()):

                raise ValueError("Invalid simulated lap times.")

            predicted_time += predicted_laps.sum()

            race_lap += length

        #Including pit stops and historical disruptions
        predicted_time += fixed_time_loss

        predicted_race_times.append(float(predicted_time))

    return predicted_race_times
#Ranking alternative strategies
def rank_strategies(alt_strat, alt_stint_length,
                    predicted_race_times):

    #Verifying strategy data
    if not (
        len(alt_strat) == len(alt_stint_length)
        == len(predicted_race_times)
    ):
        raise ValueError("Strategy data lengths are inconsistent.")

    if not predicted_race_times:
        raise ValueError("No strategies available for ranking.")

    if not np.isfinite(predicted_race_times).all():
        raise ValueError("Invalid predicted race times.")

    #Creating strategy comparison table
    strategy_rankings = pd.DataFrame({
        'Pit Stop Laps': alt_strat,
        'Stint Lengths': alt_stint_length,
        'Predicted Race Time': predicted_race_times
    })

    #Ranking strategies from fastest to slowest
    strategy_rankings = strategy_rankings.sort_values(
        'Predicted Race Time', kind='stable'
    ).reset_index(drop=True)

    #Calculating time behind optimal strategy
    fastest_time = strategy_rankings[
        'Predicted Race Time'
    ].iloc[0]

    strategy_rankings['Time Behind Optimal (s)'] = (
        strategy_rankings['Predicted Race Time']
        - fastest_time
    )

    #Assigning strategy ranks
    strategy_rankings.insert(
        0, 'Rank', range(1, len(strategy_rankings) + 1)
    )

    return strategy_rankings
#Identifying the optimal strategy
def identify_optimal_strategy(strategy_rankings, baseline):

    if strategy_rankings.empty:
        raise ValueError("No ranked strategies available.")

    #Identifying the fastest strategy
    optimal_strategy = strategy_rankings.iloc[0]

    optimal_pit = optimal_strategy['Pit Stop Laps']

    optimal_stint_length = optimal_strategy['Stint Lengths']

    optimal_race_time = float(
        optimal_strategy['Predicted Race Time']
    )

    #Identifying the historical strategy
    historical_strategy = strategy_rankings[
        strategy_rankings['Pit Stop Laps'].apply(
            lambda pits: list(pits) == baseline['total_pit']
        )
    ]

    if historical_strategy.empty:
        raise ValueError(
            "Historical strategy is missing from strategy rankings."
        )

    historical_strategy = historical_strategy.iloc[0]

    baseline_simulated_time = float(
        historical_strategy['Predicted Race Time']
    )

    historical_rank = int(historical_strategy['Rank'])

    #Verifying historical reconstruction consistency
    if not np.isclose(
        baseline_simulated_time,
        baseline['predict_race_time'],
        atol=0.001,
        rtol=0
    ):
        raise ValueError(
            "Historical simulation does not match reconstructed race time."
        )

    return {
        'optimal_pit': optimal_pit,
        'optimal_stint_length': optimal_stint_length,
        'optimal_race_time': optimal_race_time,
        'baseline_simulated_time': baseline_simulated_time,
        'historical_rank': historical_rank
    }
#Comparing historical and optimized strategies
def compare_strategies(baseline, optimal_results):

    baseline_time = optimal_results['baseline_simulated_time']
    optimal_time = optimal_results['optimal_race_time']

    #Calculating potential time savings
    potential_time_savings = baseline_time - optimal_time

    #Calculating percentage improvement
    percentage_improvement = (
        potential_time_savings / baseline_time
    ) * 100

    #Calculating changes in pit-stop timing
    pit_stop_changes = [
        optimal - historical
        for historical, optimal in zip(
            baseline['total_pit'],
            optimal_results['optimal_pit']
        )
    ]

    #Calculating changes in stint lengths
    stint_length_changes = [
        optimal - historical
        for historical, optimal in zip(
            baseline['stint_length'],
            optimal_results['optimal_stint_length']
        )
    ]

    #Creating strategy comparison table
    strategy_comparison = pd.DataFrame({
        'Strategy': ['Historical', 'Optimized'],
        'Pit Stop Laps': [
            baseline['total_pit'],
            optimal_results['optimal_pit']
        ],
        'Stint Lengths': [
            baseline['stint_length'],
            optimal_results['optimal_stint_length']
        ],
        'Tyre Compounds': [
            baseline['tyre_compound'],
            baseline['tyre_compound']
        ],
        'Predicted Race Time': [
            baseline_time,
            optimal_time
        ],
        'Time Behind Optimal (s)': [
            potential_time_savings,
            0.0
        ]
    })

    return {
        'potential_time_savings': potential_time_savings,
        'percentage_improvement': percentage_improvement,
        'pit_stop_changes': pit_stop_changes,
        'stint_length_changes': stint_length_changes,
        'strategy_comparison': strategy_comparison
    }
#Testing strategy sensitivity to fuel assumptions
def strategy_sensitivity_analysis(alt_strat, alt_stint_length,
                                  baseline, sensitivity_models):

    sensitivity_results = []

    #Testing each fuel scenario
    for fuel, fuel_models in sensitivity_models.items():

        #Simulating strategies under each fuel assumption
        predicted_times = simulate_strategies(
            alt_stint_length,
            baseline,
            fuel_models,
            fuel_effect=fuel
        )

        #Ranking strategies
        rankings = rank_strategies(
            alt_strat,
            alt_stint_length,
            predicted_times
        )

        #Identifying optimal strategy
        optimal = rankings.iloc[0]

        #Identifying historical strategy
        historical = rankings[
            rankings['Pit Stop Laps'].apply(
                lambda pits: list(pits) == baseline['total_pit']
            )
        ]

        if historical.empty:
            raise ValueError(
                "Historical strategy missing from sensitivity analysis."
            )

        historical_time = historical[
            'Predicted Race Time'
        ].iloc[0]

        optimal_time = optimal['Predicted Race Time']

        #Recording sensitivity results
        sensitivity_results.append({
            'Fuel Effect': fuel,
            'Optimal Pit Stops': optimal['Pit Stop Laps'],
            'Optimal Stint Lengths': optimal['Stint Lengths'],
            'Historical Race Time': historical_time,
            'Optimized Race Time': optimal_time,
            'Potential Time Savings': historical_time - optimal_time
        })

    sensitivity_results = pd.DataFrame(sensitivity_results)

    if sensitivity_results.empty:
        raise ValueError("No fuel sensitivity scenarios available.")

    return sensitivity_results.sort_values(
        'Fuel Effect'
    ).reset_index(drop=True)
#Loading race-specific regulations
def load_race_regulations(year, country_name):

    #Locating the regulations database
    regulations_path = (
        Path(__file__).resolve().parent / 'race_regulations.csv'
    )

    if not regulations_path.exists():
        raise FileNotFoundError("Race regulations database not found.")

    #Loading regulations
    regulations = pd.read_csv(regulations_path)

    #Matching the selected season and race
    matching_regulations = regulations[
        (regulations['year'] == int(year)) &
        (
            regulations['country_name'].str.strip().str.casefold()
            == country_name.strip().casefold()
        )
    ]

    #Handling races without recorded regulations
    if matching_regulations.empty:
        return {
            'year': year,
            'country_name': country_name,
            'race_name': None,
            'max_tyre_life': None,
            'tyre_age_credit': 0,
            'min_tyre_sets': None,
            'min_dry_compounds': None,
            'notes': 'No race-specific regulations recorded.',
            'source': None,
            'status': 'Unverified'
        }

    #Checking for duplicate records
    if len(matching_regulations) > 1:
        raise ValueError("Duplicate race regulations detected.")

    #Retrieving the matching regulations
    race_rules = matching_regulations.iloc[0].to_dict()

    #Converting missing values to None
    race_rules = {
        key: None if pd.isna(value) else value
        for key, value in race_rules.items()
    }

    #Assigning regulatory coverage status
    if (race_rules['tyre_age_credit'] or 0) > 0:
        race_rules['status'] = 'Estimated'
    else:
        race_rules['status'] = 'Partially Verified'

    return race_rules
#Calculating driver-specific tyre restrictions
def calculate_tyre_restrictions(drive4, race_rules):

    ordered_stints = drive4.sort_values(
        'stint_number'
    ).reset_index(drop=True)

    max_tyre_life = race_rules['max_tyre_life']

    tyre_age_credit = race_rules['tyre_age_credit'] or 0

    #Handling races without recorded tyre life restrictions
    if max_tyre_life is None:
        return None

    #Retrieving starting tyre ages
    starting_tyre_ages = pd.to_numeric(
        ordered_stints['tyre_age_at_start'],
        errors='coerce'
    )

    #Verifying tyre age data
    if (
        not np.isfinite(starting_tyre_ages).all()
        or (starting_tyre_ages < 0).any()
    ):
        raise ValueError("Missing or invalid starting tyre ages.")

    #Calculating counted previous tyre usage
    counted_tyre_usage = (
        starting_tyre_ages - tyre_age_credit
    ).clip(lower=0)

    #Calculating remaining permitted tyre life
    max_stint_lengths = (
        max_tyre_life - counted_tyre_usage
    ).astype(int).tolist()

    #Verifying remaining tyre life
    if any(length <= 0 for length in max_stint_lengths):
        raise ValueError(
            "Invalid remaining tyre life under recorded regulations."
        )

    return max_stint_lengths
#Verifying historical strategy against recorded regulations
def verify_historical_regulations(baseline, race_rules,
                                  max_stint_lengths):

    warnings = []

    stint_lengths = baseline['stint_length']
    tyre_compounds = baseline['tyre_compound']

    #Checking maximum permitted tyre life
    if max_stint_lengths is not None:

        if len(stint_lengths) != len(max_stint_lengths):
            raise ValueError("Tyre restriction data is inconsistent.")

        for i, (length, limit) in enumerate(
            zip(stint_lengths, max_stint_lengths), start=1
        ):

            if length > limit:
                raise ValueError(
                    f"Historical stint {i} exceeds the "
                    f"recorded tyre life restriction."
                )

    #Checking minimum number of tyre sets
    min_tyre_sets = race_rules['min_tyre_sets']

    if min_tyre_sets is not None:

        if len(stint_lengths) < min_tyre_sets:
            warnings.append(
                "Historical strategy has fewer stints "
                "than the recorded minimum tyre sets."
            )

    #Checking minimum number of dry tyre compounds
    min_dry_compounds = race_rules['min_dry_compounds']

    dry_compounds = {'SOFT', 'MEDIUM', 'HARD'}

    used_compounds = set(tyre_compounds)

    wet_tyres_used = bool(
        used_compounds.intersection({'INTERMEDIATE', 'WET'})
    )

    if min_dry_compounds is not None:

        if not wet_tyres_used:

            used_dry_compounds = used_compounds.intersection(
                dry_compounds
            )

            if len(used_dry_compounds) < min_dry_compounds:
                warnings.append(
                    "Historical strategy does not meet the "
                    "recorded minimum dry compound requirement."
                )

        else:
            warnings.append(
                "Wet tyres detected. Dry compound "
                "requirement not evaluated."
            )

    #Checking regulatory coverage
    if race_rules['status'] == 'Unverified':
        warnings.append(
            "No race-specific regulatory restrictions recorded."
        )

    elif race_rules['status'] == 'Estimated':
        warnings.append(
            "Regulatory restrictions include estimated assumptions."
        )

    return warnings
#Filtering strategies against recorded regulations
def filter_regulated_strategies(alt_strat, alt_stint_length,
                                max_stint_lengths):

    #Verifying strategy data
    if len(alt_strat) != len(alt_stint_length):
        raise ValueError("Strategy data lengths are inconsistent.")

    valid_strat = []
    valid_stint_length = []

    #Checking each alternative strategy
    for strategy, stint_lengths in zip(
        alt_strat, alt_stint_length
    ):

        #Applying maximum tyre life restrictions
        if max_stint_lengths is not None:

            if len(stint_lengths) != len(max_stint_lengths):
                raise ValueError(
                    "Strategy and tyre restriction data are inconsistent."
                )

            if any(
                length > limit
                for length, limit in zip(
                    stint_lengths, max_stint_lengths
                )
            ):
                continue

        #Recording accepted strategies
        valid_strat.append(strategy)
        valid_stint_length.append(stint_lengths)

    #Calculating rejected strategies
    regulation_rejected = len(alt_strat) - len(valid_strat)

    if not valid_strat:
        raise ValueError(
            "No strategies satisfy the recorded tyre restrictions."
        )

    return valid_strat, valid_stint_length, regulation_rejected
#Integrating regulations into strategy optimization
def optimize_race_strategy(baseline, drive4, stint_data2,
                           sensitivity_models, year, country_name,
                           fuel_effect=0.05, pit_window=3):

    #Loading race-specific regulations
    race_rules = load_race_regulations(year, country_name)

    #Calculating tyre restrictions
    max_stint_lengths = calculate_tyre_restrictions(
        drive4, race_rules
    )

    #Verifying historical strategy
    regulation_warnings = verify_historical_regulations(
        baseline, race_rules, max_stint_lengths
    )

    #Generating alternative strategies
    alt_strat, alt_stint_length, total_candidates = (
        generate_strategies(baseline, pit_window)
    )

    #Filtering strategies against regulations
    valid_strat, valid_stint_length, regulation_rejected = (
        filter_regulated_strategies(
            alt_strat,
            alt_stint_length,
            max_stint_lengths
        )
    )

    #Simulating eligible strategies
    predicted_race_times = simulate_strategies(
        valid_stint_length,
        baseline,
        stint_data2,
        fuel_effect
    )

    #Ranking eligible strategies
    strategy_rankings = rank_strategies(
        valid_strat,
        valid_stint_length,
        predicted_race_times
    )

    #Identifying optimal strategy
    optimal_results = identify_optimal_strategy(
        strategy_rankings, baseline
    )

    #Comparing historical and optimized strategies
    comparison = compare_strategies(
        baseline, optimal_results
    )

    #Performing strategy sensitivity analysis
    sensitivity_results = strategy_sensitivity_analysis(
        valid_strat,
        valid_stint_length,
        baseline,
        sensitivity_models
    )

    #Returning optimization results
    return {
        'race_rules': race_rules,
        'max_stint_lengths': max_stint_lengths,
        'regulation_warnings': regulation_warnings,
        'total_candidates': total_candidates,
        'mathematical_rejected': total_candidates - len(alt_strat),
        'regulation_rejected': regulation_rejected,
        'valid_strategies': len(valid_strat),
        'valid_strat': valid_strat,
        'valid_stint_length': valid_stint_length,
        'predicted_race_times': predicted_race_times,
        'strategy_rankings': strategy_rankings,
        'optimal_results': optimal_results,
        'comparison': comparison,
        'sensitivity_results': sensitivity_results
    }
#Validating performance models using held-out laps
def validate_model(readset, fuel_effect=0.05,
                   train_fraction=0.80):

    validation_results = []
    skipped_stints = []

    if not 0 < train_fraction < 1:
        raise ValueError("Invalid training fraction.")

    #Validating each historical stint
    for stint_number, stints in readset.groupby('stint_number'):

        stints = stints.sort_values('lap_number').copy()

        #Calculating training and testing sizes
        train_size = int(len(stints) * train_fraction)

        #Checking sufficient training and testing data
        if train_size < 2 or train_size >= len(stints):
            skipped_stints.append(stint_number)
            continue

        #Splitting the data chronologically
        train_data = stints.iloc[:train_size].copy()
        test_data = stints.iloc[train_size:].copy()

        #Calculating fuel-adjusted training lap times
        train_data['adjusted_lap_time'] = (
            train_data['lap_duration']
            + fuel_effect * (train_data['lap_number'] - 1)
        )

        #Fitting regression using training data only
        fit = np.polyfit(
            train_data['stint_lap'],
            train_data['adjusted_lap_time'],
            1
        )

        #Predicting unseen testing laps
        test_data = predict_lap_times(
            test_data,
            {stint_number: fit},
            fuel_effect
        )

        test_data['training_laps'] = len(train_data)
        test_data['testing_laps'] = len(test_data)

        validation_results.append(test_data)

    #Combining validation results
    if validation_results:
        validation_data = pd.concat(
            validation_results,
            ignore_index=True
        )
    else:
        validation_data = pd.DataFrame()

    return validation_data, skipped_stints
#Calculating held-out model accuracy
def calculate_validation_accuracy(validation_data, skipped_stints):

    #Handling unavailable validation data
    if validation_data.empty:
        return {
            'validation_mae': None,
            'validation_rmse': None,
            'validation_stint_accuracy': pd.DataFrame(),
            'validated_stints': 0,
            'total_testing_laps': 0,
            'skipped_stints': skipped_stints,
            'validation_available': False
        }

    #Calculating held-out prediction accuracy
    validation_mae, validation_rmse, validation_stint_accuracy = (
        calculate_model_accuracy(validation_data)
    )

    #Recording training and testing sample sizes
    sample_sizes = (
        validation_data.groupby('stint_number')
        .agg(
            Training_Laps=('training_laps', 'first'),
            Testing_Laps=('testing_laps', 'first')
        )
        .reset_index()
        .rename(columns={
            'stint_number': 'Stint',
            'Training_Laps': 'Training Laps',
            'Testing_Laps': 'Testing Laps'
        })
    )

    #Combining accuracy and sample sizes
    validation_stint_accuracy = validation_stint_accuracy.merge(
        sample_sizes, on='Stint'
    )

    validation_stint_accuracy = validation_stint_accuracy.drop(
        columns=['Usable Laps']
    )

    return {
        'validation_mae': validation_mae,
        'validation_rmse': validation_rmse,
        'validation_stint_accuracy': validation_stint_accuracy,
        'validated_stints': validation_data['stint_number'].nunique(),
        'total_testing_laps': len(validation_data),
        'skipped_stints': skipped_stints,
        'validation_available': True
    }
#Comparing in-sample and held-out model accuracy
def compare_model_accuracy(mae, rmse, validation_accuracy):

    #Retrieving held-out accuracy metrics
    validation_mae = validation_accuracy['validation_mae']
    validation_rmse = validation_accuracy['validation_rmse']

    #Creating accuracy comparison table
    accuracy_comparison = pd.DataFrame({
        'Metric': ['MAE', 'RMSE'],
        'In-Sample': [mae, rmse],
        'Held-Out': [validation_mae, validation_rmse]
    })

    #Calculating changes in prediction error
    accuracy_comparison['Error Difference'] = (
        accuracy_comparison['Held-Out']
        - accuracy_comparison['In-Sample']
    )

    #Calculating percentage changes in prediction error
    accuracy_comparison['Percentage Change'] = (
        accuracy_comparison['Error Difference']
        / accuracy_comparison['In-Sample'].replace(0, np.nan)
    ) * 100

    return accuracy_comparison
#Running the complete race strategy simulation
def run_simulation(year, selected_race, driver_number,
                   fuel_effect=0.05, pit_window=3,
                   train_fraction=0.80):

    #Identifying selected race
    session_key = selected_race['session_key']
    country_name = selected_race['country_name']

    #Retrieving historical race data
    drive3, drive4, drive5 = get_race_data(
        session_key, driver_number
    )

    #Cleaning historical data
    drive3, drive4, drive5, clean_laps = clean_race_data(
        drive3, drive4, drive5
    )

    combine_data = combine_race_data(clean_laps, drive4)

    readset, slow_lap_numbers = filter_slow_laps(
        combine_data
    )

    #Modeling tyre degradation and fuel effects
    readset, stint_data2 = model_performance(
        readset, drive4, fuel_effect
    )

    fuel_scenarios = tuple(sorted({
        0.03, 0.05, 0.07, fuel_effect
    }))

    fuel_table, sensitivity_models = fuel_sensitivity_analysis(
        readset, drive4, fuel_scenarios
    )

    #Predicting lap times and calculating accuracy
    readset = predict_lap_times(
        readset, stint_data2, fuel_effect
    )

    mae, rmse, stint_accuracy = calculate_model_accuracy(
        readset
    )

    #Estimating pit-stop losses
    pit_loss_results, average_pit_loss, affected_pit_out_laps = (
        estimate_pit_loss(drive3, drive4, slow_lap_numbers)
    )

    #Reconstructing historical race time
    baseline = reconstruct_race_time(
        drive3, drive4, stint_data2,
        average_pit_loss, slow_lap_numbers,
        affected_pit_out_laps, fuel_effect
    )

    #Optimizing strategy with recorded regulations
    optimization = optimize_race_strategy(
        baseline, drive4, stint_data2,
        sensitivity_models, year, country_name,
        fuel_effect, pit_window
    )

    #Validating model performance
    validation_data, skipped_stints = validate_model(
        readset, fuel_effect, train_fraction
    )

    validation_accuracy = calculate_validation_accuracy(
        validation_data, skipped_stints
    )

    if validation_accuracy['validation_available']:
        accuracy_comparison = compare_model_accuracy(
            mae, rmse, validation_accuracy
        )
    else:
        accuracy_comparison = pd.DataFrame()

    #Returning complete simulation results
    return {
        'year': year,
        'selected_race': selected_race,
        'session_key': session_key,
        'driver_number': driver_number,
        'fuel_effect': fuel_effect,
        'pit_window': pit_window,
        'train_fraction': train_fraction,
        'drive3': drive3,
        'drive4': drive4,
        'drive5': drive5,
        'readset': readset,
        'slow_lap_numbers': slow_lap_numbers,
        'stint_data2': stint_data2,
        'fuel_table': fuel_table,
        'sensitivity_models': sensitivity_models,
        'mae': mae,
        'rmse': rmse,
        'stint_accuracy': stint_accuracy,
        'pit_loss_results': pit_loss_results,
        'average_pit_loss': average_pit_loss,
        'affected_pit_out_laps': affected_pit_out_laps,
        'baseline': baseline,
        'optimization': optimization,
        'validation_data': validation_data,
        'validation_accuracy': validation_accuracy,
        'accuracy_comparison': accuracy_comparison
    }
