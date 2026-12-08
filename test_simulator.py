from simulator import (
    get_seasons,
    get_races,
    get_drivers,
    get_race_data,
    clean_race_data,
    combine_race_data,
    filter_slow_laps,
    model_performance,
    fuel_sensitivity_analysis,
    predict_lap_times,
    calculate_model_accuracy,
    estimate_pit_loss,
    reconstruct_race_time,
    generate_strategies,
    simulate_strategies,
    rank_strategies,
    identify_optimal_strategy,
    compare_strategies,
    strategy_sensitivity_analysis,
    optimize_race_strategy,
    validate_model,
    calculate_validation_accuracy,
    compare_model_accuracy,
    run_simulation
)

#Selecting season
seasons = get_seasons()
print("Available Seasons:", seasons)

year = int(input("Enter Season: "))

if year not in seasons:
    raise ValueError("Invalid season.")

#Selecting race
races = get_races(year)

if not races:
    raise ValueError("No races available.")

print("\nAvailable Races:")

for i, race in enumerate(races, start=1):
    print(f"{i}. {race['country_name']} - {race['location']}")

race_selection = int(input("\nSelect Race by List Number: "))

if not 1 <= race_selection <= len(races):
    raise ValueError("Invalid race selection.")

selected_race = races[race_selection - 1]
session_key = selected_race['session_key']

#Selecting driver
drivers = get_drivers(session_key)

print("\nAvailable Drivers:")

for driver in drivers:
    print(driver['driver_number'], driver['full_name'])

driver_number = int(input("\nEnter Driver Number: "))

if driver_number not in [d['driver_number'] for d in drivers]:
    raise ValueError("Driver unavailable for selected race.")

#Retrieving historical race data
drive3, drive4, drive5 = get_race_data(
    session_key, driver_number
)

#Cleaning historical race data
drive3, drive4, drive5, clean_laps = clean_race_data(
    drive3, drive4, drive5
)

#Combining lap and stint data
combine_data = combine_race_data(clean_laps, drive4)

#Filtering unusually slow laps
readset, slow_lap_numbers = filter_slow_laps(combine_data)

#Displaying cleaning results
print("\nData Cleaning Results:")
print("Original Lap Records:", len(drive3))
print("Historical Stints:", len(drive4))
print("Pit Stop Records:", len(drive5))
print("Cleaned Lap Records:", len(clean_laps))
print("Combined Lap Records:", len(combine_data))
print("Unusually Slow Laps:", slow_lap_numbers)
print("Final Usable Laps:", len(readset))

print("\nUsable Laps per Stint:")
print(readset.groupby('stint_number').size())

print("\nCleaned Data Preview:")
print(readset[[
    'lap_number',
    'lap_duration',
    'stint_number',
    'stint_lap',
    'compound',
    'tyre_age_at_start'
]].head(10))

print("\nData cleaning test completed.")
#Testing performance modeling
fuel_effect = 0.05

readset, stint_data2 = model_performance(
    readset, drive4, fuel_effect
)

print("\nRegression Models:")

for stint_number, fit in stint_data2.items():
    print(
        f"Stint {stint_number}: "
        f"Slope = {fit[0]:.4f}, "
        f"Intercept = {fit[1]:.4f}"
    )

#Testing fuel sensitivity
fuel_table, sensitivity_models = fuel_sensitivity_analysis(
    readset, drive4
)

print("\nFuel Sensitivity Analysis:")
print(fuel_table)

#Testing lap-time predictions
readset = predict_lap_times(
    readset, stint_data2, fuel_effect
)

#Testing model accuracy
mae, rmse, stint_accuracy = calculate_model_accuracy(readset)

print("\nModel Accuracy:")
print(f"MAE: {mae:.4f} seconds")
print(f"RMSE: {rmse:.4f} seconds")

print("\nIndividual Stint Accuracy:")
print(stint_accuracy)

#Testing pit-stop loss estimation
pit_loss_results, average_pit_loss, affected_pit_out_laps = (
    estimate_pit_loss(drive3, drive4, slow_lap_numbers)
)

print("\nPit-Stop Loss Results:")
print(pit_loss_results)

print(f"Average Pit Loss: {average_pit_loss:.3f} seconds")
print("Affected Pit-Out Laps:", affected_pit_out_laps)

#Testing historical race-time reconstruction
baseline = reconstruct_race_time(
    drive3,
    drive4,
    stint_data2,
    average_pit_loss,
    slow_lap_numbers,
    affected_pit_out_laps,
    fuel_effect
)

print("\nHistorical Race-Time Reconstruction:")
print("Total Laps:", baseline['total_laps'])
print("Historical Pit Stops:", baseline['total_pit'])
print("Historical Stint Lengths:", baseline['stint_length'])
print("Tyre Compounds:", baseline['tyre_compound'])

print(f"First Lap Loss: {baseline['First_Lap_Loss']:.3f} seconds")
print(f"Slow Lap Loss: {baseline['total_slow_lap_loss']:.3f} seconds")
print(f"Additional Pit Delay: {baseline['total_pit_disruption_loss']:.3f} seconds")

print(f"Predicted Race Time: {baseline['predict_race_time']:.3f} seconds")
print(f"Actual Race Time: {baseline['actual_race_time']:.3f} seconds")
print(f"Race Time Error: {baseline['race_time_error']:.3f} seconds")
print(f"Percentage Error: {baseline['percentage_error']:.4f}%")

print("\nPerformance modeling test completed.")
#Testing strategy generation
alt_strat, alt_stint_length, total_candidates = (
    generate_strategies(baseline, pit_window=3)
)

print("\nStrategy Generation:")
print("Total Candidate Strategies:", total_candidates)
print("Feasible Strategies:", len(alt_strat))
print("Rejected Strategies:", total_candidates - len(alt_strat))

#Testing strategy simulation
predicted_race_times = simulate_strategies(
    alt_stint_length,
    baseline,
    stint_data2,
    fuel_effect
)

#Testing strategy rankings
strategy_rankings = rank_strategies(
    alt_strat,
    alt_stint_length,
    predicted_race_times
)

print("\nTop 10 Strategies:")
print(strategy_rankings.head(10).to_string(index=False))

#Testing optimal strategy identification
optimal_results = identify_optimal_strategy(
    strategy_rankings, baseline
)

print("\nOptimal Strategy:")
print("Historical Pit Stops:", baseline['total_pit'])
print("Optimal Pit Stops:", optimal_results['optimal_pit'])
print("Historical Stint Lengths:", baseline['stint_length'])
print("Optimal Stint Lengths:", optimal_results['optimal_stint_length'])
print("Historical Strategy Rank:", optimal_results['historical_rank'])

#Testing strategy comparison
comparison = compare_strategies(
    baseline, optimal_results
)

print("\nStrategy Comparison:")
print(comparison['strategy_comparison'].to_string(index=False))

print(f"\nPotential Time Savings: "
      f"{comparison['potential_time_savings']:.3f} seconds")

print(f"Percentage Improvement: "
      f"{comparison['percentage_improvement']:.4f}%")

print("Pit Stop Changes:", comparison['pit_stop_changes'])
print("Stint Length Changes:", comparison['stint_length_changes'])

#Testing strategy sensitivity
sensitivity_results = strategy_sensitivity_analysis(
    alt_strat,
    alt_stint_length,
    baseline,
    sensitivity_models
)

print("\nStrategy Sensitivity Analysis:")
print(sensitivity_results.to_string(index=False))

#Verifying strategy optimization
assert len(strategy_rankings) == len(alt_strat)

assert strategy_rankings[
    'Predicted Race Time'
].is_monotonic_increasing

assert comparison['potential_time_savings'] >= -0.000001

assert sum(
    optimal_results['optimal_stint_length']
) == baseline['total_laps']

print("\nAll strategy verification checks passed.")
print("Strategy optimization test completed.")
#Testing integrated race regulations
optimization = optimize_race_strategy(
    baseline,
    drive4,
    stint_data2,
    sensitivity_models,
    year,
    selected_race['country_name'],
    fuel_effect=fuel_effect,
    pit_window=3
)

print("\nRace Regulations:")

for key, value in optimization['race_rules'].items():
    print(f"{key}: {value}")

print("\nMaximum Stint Lengths:")
print(optimization['max_stint_lengths'])

print("\nRegulatory Warnings:")

for warning in optimization['regulation_warnings']:
    print(warning)

print("\nRegulated Strategy Results:")

print("Total Candidates:",
      optimization['total_candidates'])

print("Mathematically Rejected:",
      optimization['mathematical_rejected'])

print("Regulation Rejected:",
      optimization['regulation_rejected'])

print("Valid Strategies:",
      optimization['valid_strategies'])

print("\nTop 10 Eligible Strategies:")
print(optimization['strategy_rankings'].head(10).to_string(index=False))

print("\nOptimized Pit Stops:",
      optimization['optimal_results']['optimal_pit'])

print("Optimized Stint Lengths:",
      optimization['optimal_results']['optimal_stint_length'])

print("Potential Time Savings:",
      round(optimization['comparison']['potential_time_savings'], 3))

print("\nRegulated Strategy Sensitivity:")
print(optimization['sensitivity_results'].to_string(index=False))

#Verifying strategy counts
assert optimization['total_candidates'] == (
    optimization['mathematical_rejected']
    + optimization['regulation_rejected']
    + optimization['valid_strategies']
)

#Verifying every accepted strategy
limits = optimization['max_stint_lengths']

if limits is not None:

    for lengths in optimization['valid_stint_length']:

        assert len(lengths) == len(limits)

        assert all(
            length <= limit
            for length, limit in zip(lengths, limits)
        )

print("\nAll regulatory verification checks passed.")
print("Race regulations test completed.")
#Testing chronological model validation
validation_data, skipped_stints = validate_model(
    readset,
    fuel_effect=fuel_effect,
    train_fraction=0.80
)

#Calculating held-out accuracy
validation_accuracy = calculate_validation_accuracy(
    validation_data, skipped_stints
)

print("\nModel Validation Results:")

print("Validation Available:",
      validation_accuracy['validation_available'])

print("Validated Stints:",
      validation_accuracy['validated_stints'])

print("Total Testing Laps:",
      validation_accuracy['total_testing_laps'])

print("Skipped Stints:",
      validation_accuracy['skipped_stints'])

if validation_accuracy['validation_available']:

    print(f"Validation MAE: "
          f"{validation_accuracy['validation_mae']:.4f} seconds")

    print(f"Validation RMSE: "
          f"{validation_accuracy['validation_rmse']:.4f} seconds")

    print("\nIndividual Stint Validation:")
    print(
        validation_accuracy['validation_stint_accuracy']
        .to_string(index=False)
    )

    #Comparing in-sample and held-out accuracy
    accuracy_comparison = compare_model_accuracy(
        mae, rmse, validation_accuracy
    )

    print("\nModel Accuracy Comparison:")
    print(accuracy_comparison.to_string(index=False))

    #Verifying validation results
    assert validation_accuracy['validation_mae'] >= 0

    assert (
        validation_accuracy['validation_rmse'] + 1e-10
        >= validation_accuracy['validation_mae']
    )

    assert len(validation_data) == (
        validation_accuracy['total_testing_laps']
    )

    assert not validation_data['lap_number'].duplicated().any()

    print("\nAll model validation checks passed.")

else:

    print("Insufficient data for held-out model validation.")

print("Model validation test completed.")
#Testing API caching
from unittest.mock import patch

print("\nTesting API Caching:")

#Preventing new API requests during cache testing
with patch(
    "simulator.get_data",
    side_effect=AssertionError("Unexpected API request.")
) as api_mock:

    #Retrieving previously cached data
    cached_races = get_races(year)

    cached_drivers = get_drivers(session_key)

    cached_laps, cached_stints, cached_pits = get_race_data(
        session_key, driver_number
    )

    #Verifying cached data
    assert cached_races == races
    assert cached_drivers == drivers

    assert not cached_laps.empty
    assert not cached_stints.empty

    assert cached_laps['driver_number'].eq(driver_number).all()
    assert cached_laps['session_key'].eq(session_key).all()

        #Testing cached data independence
    original_lap_count = len(cached_laps)

    original_duration = cached_laps['lap_duration'].iloc[0]

    cached_laps.loc[
        cached_laps.index[0], 'lap_duration'
    ] = -999.0

    fresh_laps, fresh_stints, fresh_pits = get_race_data(
        session_key, driver_number
    )

    assert len(fresh_laps) == original_lap_count

    assert fresh_laps['lap_duration'].iloc[0] == original_duration

    #Verifying no additional API requests
    assert api_mock.call_count == 0

    print("Race Schedule Cache: Passed")
    print("Driver Data Cache: Passed")
    print("Historical Race Data Cache: Passed")
    print("Cached Data Independence: Passed")
    print("Additional API Requests:", api_mock.call_count)

print("\nAll caching verification checks passed.")
print("API caching test completed.")
#Testing the master simulation function
print("\nTesting Master Simulation Function:")

results = run_simulation(
    year,
    selected_race,
    driver_number,
    fuel_effect=fuel_effect,
    pit_window=3,
    train_fraction=0.80
)

#Retrieving simulation results
master_baseline = results['baseline']
master_optimization = results['optimization']
master_validation = results['validation_accuracy']
master_optimal = master_optimization['optimal_results']
master_comparison = master_optimization['comparison']

#Displaying simulation results
print("\nMaster Simulation Results:")
print("Season:", results['year'])
print("Race:", results['selected_race']['country_name'])
print("Driver Number:", results['driver_number'])
print("Total Laps:", master_baseline['total_laps'])
print("Historical Pit Stops:", master_baseline['total_pit'])
print("Optimal Pit Stops:", master_optimal['optimal_pit'])

print(f"Historical Race Time: "
      f"{master_baseline['predict_race_time']:.3f} seconds")

print(f"Optimized Race Time: "
      f"{master_optimal['optimal_race_time']:.3f} seconds")

print(f"Potential Time Savings: "
      f"{master_comparison['potential_time_savings']:.3f} seconds")

print("Valid Strategies:", master_optimization['valid_strategies'])

print("Regulatory Status:",
      master_optimization['race_rules']['status'])

print(f"In-Sample MAE: {results['mae']:.4f} seconds")
print(f"In-Sample RMSE: {results['rmse']:.4f} seconds")

if master_validation['validation_available']:

    print(f"Validation MAE: "
          f"{master_validation['validation_mae']:.4f} seconds")

    print(f"Validation RMSE: "
          f"{master_validation['validation_rmse']:.4f} seconds")

#Verifying consistency with individual function tests
assert results['session_key'] == session_key
assert results['driver_number'] == driver_number

assert master_baseline['total_laps'] == baseline['total_laps']

assert master_optimal['optimal_pit'] == (
    optimization['optimal_results']['optimal_pit']
)

assert abs(
    master_comparison['potential_time_savings']
    - optimization['comparison']['potential_time_savings']
) < 0.000001

assert master_optimization['valid_strategies'] == (
    optimization['valid_strategies']
)

assert abs(results['mae'] - mae) < 0.000001
assert abs(results['rmse'] - rmse) < 0.000001

assert master_validation['validation_available'] == (
    validation_accuracy['validation_available']
)

if master_validation['validation_available']:

    assert abs(
        master_validation['validation_mae']
        - validation_accuracy['validation_mae']
    ) < 0.000001

    assert abs(
        master_validation['validation_rmse']
        - validation_accuracy['validation_rmse']
    ) < 0.000001

print("\nAll master simulation verification checks passed.")
print("Master simulation test completed.")